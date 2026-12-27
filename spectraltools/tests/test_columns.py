"""Heat loss of hot columns of one gas: a spectral file with SOCRATES against the same column line by line.

Run: python -m pytest spectraltools/tests/test_columns.py -m reference_pinned [--validation-plots]
"""
import re
import shutil
import subprocess
from pathlib import Path

import matplotlib.pyplot as plt
import netCDF4
import numpy as np
import pytest
from scipy.constants import R

import src.lines as lines
import src.spectral as spectral
import src.utils as utils
import src.wings as wings
from test_validation import cross_section, strength_at

GRAVITY = 9.81  # [m s-2]
DIFFUSIVITY = 1.66  # mean slant of the thermal radiation, the value of the two-stream equations of SOCRATES
# pressure [bar] and temperature [K] of the ground, heat capacity [J kg-1 K-1], name of the gas in the files of SOCRATES
COLUMNS = {"CO": (10, 1200, 1300, "co"), "SO2": (10, 1200, 850, "so2"), "CO2": (10, 1200, 1250, "co2")}

pytestmark = pytest.mark.reference_pinned


def adiabat(name, levels=80):
    """Pressure [bar] and temperature [K] at the levels of a dry adiabat above the ground, 200 K at least."""
    ground, hot, capacity, _ = COLUMNS[name]
    pressure = np.geomspace(1e-6, ground, levels)
    exponent = R / (wings.GASES[name].molar_mass * 1e-3) / capacity
    return pressure, np.maximum(hot * (pressure / ground) ** exponent, 200)


def planck(nu, temperature):
    """Thermal flux of a black surface in each bin [W m-2]."""
    return np.pi * 1.191042972e-8 * nu**3 / np.expm1(np.minimum(lines.C2 * nu / temperature, 700)) * lines.BIN


def line_by_line(name, sums, numax=20000):
    """Flux at the top of the column in each bin [W m-2], with a source that is linear in the optical depth of a layer."""
    pressure, temperature = adiabat(name)
    flux, through = 0, 1
    kg = 0.1 * wings.phys.N_av / wings.GASES[name].molar_mass  # cm2 per molecule -> m2 per kg
    for i in range(len(pressure) - 1):
        middle, mean = np.sqrt(pressure[i] * pressure[i + 1]), (temperature[i] + temperature[i + 1]) / 2
        nu, absorption = cross_section(name, strength_at(sums, mean, numax), middle, mean)
        depth = np.maximum(DIFFUSIVITY * absorption * kg * (pressure[i + 1] - pressure[i]) * 1e5 / GRAVITY, 1e-12)
        upper, lower, passed = planck(nu, temperature[i]), planck(nu, temperature[i + 1]), np.exp(-depth)
        slope = np.where(depth < 1e-4, depth / 2, (1 - passed) / depth - passed)
        flux = flux + through * (upper * (1 - passed) + (lower - upper) * slope)
        through = through * passed
    return flux + through * planck(nu, temperature[-1])


def with_spectral_file(name, file, folder):
    """Flux at the top of the column in each band of a spectral file [W m-2], from the program Cl_run_cdf of SOCRATES."""
    import nctools

    for suffix in ("", "_k"):
        shutil.copyfile(f"{file}{suffix}", folder / f"t.sf{suffix}")
    planck_block = "\n".join(["t.sf", "a", "6", "n", "T", "100 4000", "1000", "-1", "EOF", ""])
    subprocess.run(["prep_spec"], input=planck_block, text=True, cwd=folder, capture_output=True, check=True)
    bands = len(spectral.read_band_edges(folder / "t.sf")) - 1
    ground, hot, capacity, short = COLUMNS[name]
    pressure, temperature = adiabat(name)
    pressure = pressure * 1e5  # Pa
    middle, mean = np.sqrt(pressure[1:] * pressure[:-1]), (temperature[1:] + temperature[:-1]) / 2
    c = str(folder / "c.")
    nctools.ncout3d(c + "t", 0, 0, middle, mean, "t", units="K")
    nctools.ncout3d(c + "tl", 0, 0, pressure, temperature, "tl", units="K")
    nctools.ncout3d(c + "p", 0, 0, middle, middle, "p", units="PA")
    nctools.ncout3d(c + short, 0, 0, middle, np.ones(len(middle)), short, units="kg/kg")
    nctools.ncout2d(c + "tstar", 0, 0, hot, "tstar", units="K")
    nctools.ncout2d(c + "pstar", 0, 0, pressure[-1], "pstar", units="PA")
    nctools.ncout_surf(c + "surf", 0, 0, 1, 0.0)
    mass = wings.GASES[name].molar_mass * 1e-3
    (folder / "c.nml").write_text(f"&socrates_constants\n planet_radius=6.371e6, mol_weight_air={mass}, grav_acc={GRAVITY}, "
                                  f"r_gas_dry={R / mass}, cp_air_dry={capacity}\n/\n")
    command = f"Cl_run_cdf -B c -s t.sf -R 1 {bands} -ch {bands} -I -g 8 0 -C 5 -N c.nml"  # without -u: no pairs
    subprocess.run(command.split(), cwd=folder, capture_output=True, check=True, timeout=600)
    with netCDF4.Dataset(folder / "c.uflx") as f:
        f.set_auto_mask(False)
        return f["uflx"][:].reshape(bands, -1)[:, 0]


def gases_in(file):
    """Formulas of the gases of a spectral file, from the list in block 0."""
    text = file.read_text()
    absorbers = text[text.index("List of indexing numbers"):re.search(r"Listing of continuum|\*END", text).start()]
    numbers = re.findall(r"^ +\d+ +(\d+) ", absorbers, re.M)
    return [name for name in COLUMNS if utils.absorber_id[name] in numbers]


def test_heat_loss_of_columns(short_path, monkeypatch, validation_plot):
    """The heat loss through 10 bar of a pure gas above ground at 1200 K agrees with the sum over all lines, band by band.

    The sizes of the differences in all bands add up to less than 5 % of the heat loss, so opposite errors do not cancel.
    """
    output = Path(utils.dirs["output"])
    file = output / "Test.sf"
    if shutil.which("prep_spec") is None or not file.exists():
        pytest.skip("needs a compiled SOCRATES and output/Test.sf: see docs/Tutorials/line_opacities.md")
    monkeypatch.syspath_prepend(str(Path(utils.dirs["socrates"], "python")))
    tolerance, flux = 0.05, {}
    for name in (n for n in gases_in(file) if (output / f"{n}_sums.npz").exists()):
        folder = short_path / name
        folder.mkdir()
        with np.load(output / f"{name}_sums.npz") as f:
            sums = {"temperatures": f["temperatures"], "strength": f["strength"]}
        table = with_spectral_file(name, file, folder)
        nu = 0.01 / np.array(spectral.read_band_edges(file))  # falls from band to band
        exact = np.concatenate([[0], np.cumsum(line_by_line(name, sums))])
        bands = -np.diff(np.interp(nu, np.arange(len(exact)) * lines.BIN, exact))
        flux[name] = nu, table, bands, np.sum(np.abs(table - bands)) / np.sum(bands)
        print(f"{name}: {np.sum(table):.0f} W/m2 with the file, {np.sum(bands):.0f} line by line, differences {flux[name][3]:.4f}")
    assert flux, "no gas of the file has its line sums in output/"

    def figure():
        nu, table, bands, _ = flux["CO"]
        width, fine = -np.diff(nu), np.linspace(1, 6000, 500)
        fig, ax = plt.subplots(figsize=(7, 3.8), layout="constrained")
        ax.stairs((bands / width)[::-1], nu[::-1], baseline=None, label="line by line", lw=1.8)
        ax.stairs((table / width)[::-1], nu[::-1], baseline=None, label="spectral file", ls="--", lw=1.8)
        ax.plot(fine, planck(fine, COLUMNS["CO"][1]) / lines.BIN, ":", label="black ground, 1200 K")
        ax.set(xlim=(0, 6000), ylim=(0, None), xlabel="wavenumber [cm$^{-1}$]", ylabel="heat loss [W m$^{-2}$ / cm$^{-1}$]",
               title="10 bar of CO above ground at 1200 K")
        fig.legend(loc="outside lower center", ncols=3)
        return fig

    if "CO" in flux:
        validation_plot(figure, "heat_loss_of_columns")
    differences = {name: f[3] for name, f in flux.items()}
    assert max(differences.values()) < tolerance, differences
