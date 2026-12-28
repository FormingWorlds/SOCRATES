"""Heat loss of columns of one gas and of air: a spectral file with SOCRATES against the same column line by line.

Run: python -m pytest spectraltools/tests/test_columns.py -m reference_pinned [--validation-plots]
"""
import functools
import json
import re
import shutil
import subprocess
from pathlib import Path

import matplotlib.pyplot as plt
import netCDF4
import numpy as np
import pytest
from scipy.constants import R, sigma

import src.lines as lines
import src.spectral as spectral
import src.utils as utils
import src.water_continuum as water_continuum
import src.wings as wings
from test_validation import DATA, cross_section, strength_at

GRAVITY = 9.81  # [m s-2]
DIFFUSIVITY = 1.66  # mean slant of the thermal radiation, the value of the two-stream equations of SOCRATES
# pressure [bar] and temperature [K] of the ground, heat capacity [J kg-1 K-1], name of the gas in the files of SOCRATES
COLUMNS = {"CO": (10, 1200, 1300, "co"), "SO2": (10, 1200, 850, "so2"), "CO2": (10, 1200, 1250, "co2")}
OVERLAPS = {"8 0": "random overlap with resorting", "5": "equivalent extinction"}  # how SOCRATES mixes the gases of a file
COLUMN_LIMIT, LIMIT_BANDS = 0.05, 2048  # largest difference of the heat loss, for files with this number of bands or more
AIR = {"H2O": "q", "CO2": "co2", "O3": "o3", "CH4": "ch4"}  # absorbers of the column of air, and their names in the files of SOCRATES
AIR_LIMIT = 0.01  # largest difference of a flux of the column of air
# Error of the file of these programs with 32 bands in the column of air: heat out at the top, heat from the air to the ground
FILE_OF_AIR_ERROR = 32, 14  # its bands and gases
AIR_ERROR_32_BANDS = {"8 0": (-0.0161, 0.0094), "5": (-0.0218, 0.0090)}
FILE_OF_PLOTS = 64, 14  # bands and gases of the spectral file that the committed plots show
STEAM_LIMIT = (282, 291)  # [W m-2] of Goldblatt et al. (2013, doi:10.1038/ngeo1892) and Kopparapu et al. (2013)

pytestmark = pytest.mark.reference_pinned


def adiabat(name, levels=80):
    """Pressure [bar] and temperature [K] at the levels of a dry adiabat above the ground, 200 K at least."""
    ground, hot, capacity, _ = COLUMNS[name]
    pressure = np.geomspace(1e-6, ground, levels)
    exponent = R / (wings.GASES[name].molar_mass * 1e-3) / capacity
    return pressure, np.maximum(hot * (pressure / ground) ** exponent, 200)


def saturated_steam(ground, levels=60):
    """Pressure [bar] and temperature [K] of steam on its saturation curve above water at `ground` [K], 200 K at least.

    The curve is that of IAPWS: Wagner and Pruss (1993) over water, Wagner et al. (1994) over ice.
    """
    t = np.linspace(180, 640, 4601)
    x, y = 1 - t / 647.096, t / 273.16
    water = 220.64 * np.exp(647.096 / t * (-7.85951783 * x + 1.84408259 * x**1.5 - 11.7866497 * x**3 + 22.6807411 * x**3.5
                                           - 15.9618719 * x**4 + 1.80122502 * x**7.5))
    ice = 6.11657e-3 * np.exp(-13.928169 * (1 - y**-1.5) + 34.7078238 * (1 - y**-1.25))
    curve = np.log(np.where(t < 273.16, ice, water))
    pressure = np.geomspace(1e-6, np.exp(np.interp(ground, t, curve)), levels)
    return pressure, np.maximum(np.interp(np.log(pressure), curve, t), 200)


def planck(nu, temperature):
    """Thermal flux of a black surface in each bin [W m-2]."""
    return np.pi * 1.191042972e-8 * nu**3 / np.expm1(np.minimum(lines.C2 * nu / temperature, 700)) * lines.BIN


def flux_out(depths, temperature):
    """Thermal flux in each bin [W m-2] that leaves a column, with a source that is linear in the optical depth of a layer.

    `depths` gives the vertical optical depth of each layer and `temperature` that of the levels, both from the side where the
    heat leaves. The ground is not part of the column.
    """
    flux, through = 0, 1
    for i, depth in enumerate(depths):
        nu, depth = (np.arange(len(depth)) + 0.5) * lines.BIN, np.maximum(DIFFUSIVITY * depth, 1e-12)
        near, far, passed = planck(nu, temperature[i]), planck(nu, temperature[i + 1]), np.exp(-depth)
        slope = np.where(depth < 1e-4, depth / 2, (1 - passed) / depth - passed)
        flux = flux + through * (near * (1 - passed) + (far - near) * slope)
        through = through * passed
    return flux, through


def line_by_line(name, sums, pressure, temperature, numax=20000):
    """Flux at the top of the column in each bin [W m-2]. Steam has its self continuum; the other gases have lines only."""
    kg = 0.1 * wings.phys.N_av / wings.GASES[name].molar_mass  # cm2 per molecule -> m2 per kg

    def depths():
        for i in range(len(pressure) - 1):
            middle, mean = np.sqrt(pressure[i] * pressure[i + 1]), (temperature[i] + temperature[i + 1]) / 2
            nu, absorption = cross_section(name, strength_at(sums, mean, numax), middle, mean)
            absorption = absorption * kg
            if name == "H2O":
                density = middle * 1e5 * wings.GASES[name].molar_mass * 1e-3 / (R * mean)
                absorption = absorption + water_continuum.continuum(nu, mean) * density
            yield absorption * (pressure[i + 1] - pressure[i]) * 1e5 / GRAVITY

    flux, through = flux_out(depths(), temperature)
    return flux + through * planck((np.arange(len(flux)) + 0.5) * lines.BIN, temperature[-1])


def with_socrates(file, folder, levels, layers, gases, molar_mass, options="-g 8 0 -u", gravity=GRAVITY):
    """Upward and downward flux in each band of a spectral file at the levels [W m-2], from the program Cl_run_cdf of SOCRATES.

    `levels` and `layers` are pressures [Pa] and temperatures [K], `gases` mass mixing ratios by the name that SOCRATES has for a
    gas, `molar_mass` that of the gas without steam [g mol-1]. The ground is black and has the temperature of the last level.
    """
    import nctools

    if not (folder / "t.sf").exists():
        for suffix in ("", "_k"):
            shutil.copyfile(f"{file}{suffix}", folder / f"t.sf{suffix}")
        planck_block = "\n".join(["t.sf", "a", "6", "n", "T", "100 4000", "1000", "-1", "EOF", ""])
        subprocess.run(["prep_spec"], input=planck_block, text=True, cwd=folder, capture_output=True, check=True)
    for old in folder.glob("c.*"):
        old.unlink()
    bands, c = len(spectral.read_band_edges(folder / "t.sf")) - 1, str(folder / "c.")
    nctools.ncout3d(c + "t", 0, 0, *layers, "t", units="K")
    nctools.ncout3d(c + "tl", 0, 0, *levels, "tl", units="K")
    nctools.ncout3d(c + "p", 0, 0, layers[0], layers[0], "p", units="PA")
    for short, ratio in gases.items():
        nctools.ncout3d(c + short, 0, 0, layers[0], ratio, short, units="kg/kg")
    nctools.ncout2d(c + "tstar", 0, 0, levels[1][-1], "tstar", units="K")
    nctools.ncout2d(c + "pstar", 0, 0, levels[0][-1], "pstar", units="PA")
    nctools.ncout_surf(c + "surf", 0, 0, 1, 0.0)
    mass = molar_mass * 1e-3
    (folder / "c.nml").write_text(f"&socrates_constants\n planet_radius=6.371e6, mol_weight_air={mass}, grav_acc={gravity}, "
                                  f"r_gas_dry={R / mass}, cp_air_dry=1000\n/\n")
    command = f"Cl_run_cdf -B c -s t.sf -R 1 {bands} -ch {bands} -I {options} -C 5 -N c.nml"
    subprocess.run(command.split(), cwd=folder, capture_output=True, check=True, timeout=600)
    fluxes = []
    for name in ("uflx", "dflx"):
        with netCDF4.Dataset(f"{c}{name}") as f:
            f.set_auto_mask(False)
            fluxes.append(f[name][:].reshape(bands, -1))
    return fluxes


def with_spectral_file(name, file, folder, pressure, temperature, overlap="8 0"):
    """Flux at the top of a column of one gas in each band of a spectral file [W m-2]; `overlap` is one of OVERLAPS.

    Steam has its self continuum; the other gases have lines only.
    """
    pressure = pressure * 1e5  # Pa
    middle, mean = np.sqrt(pressure[1:] * pressure[:-1]), (temperature[1:] + temperature[:-1]) / 2
    short, options = ("q", f"-g {overlap} -u") if name == "H2O" else (COLUMNS[name][3], f"-g {overlap}")
    return with_socrates(file, folder, (pressure, temperature), (middle, mean), {short: np.ones(len(middle))},
                         wings.GASES[name].molar_mass, options)[0][:, 0]


def in_bands(flux, nu):
    """Sum of the flux of each bin between the band edges `nu` [cm-1], which fall."""
    total = np.concatenate([[0], np.cumsum(flux)])
    return -np.diff(np.interp(nu, np.arange(len(total)) * lines.BIN, total))


def absorber_numbers(file):
    """Identifier in SOCRATES of each gas in a spectral file."""
    text = file.read_text()
    absorbers = text[text.index("List of indexing numbers"):re.search(r"Listing of continuum|\*END", text).start()]
    return re.findall(r"^ +\d+ +(\d+) ", absorbers, re.M)


@pytest.fixture
def spectral_file(monkeypatch):
    """Path of output/Test.sf, its band edges [cm-1] and the line sums of those of its gases that have them in output/."""
    output = Path(utils.dirs["output"])
    file = output / "Test.sf"
    if shutil.which("prep_spec") is None or not file.exists():
        pytest.skip("needs a compiled SOCRATES and output/Test.sf: see docs/Tutorials/line_opacities.md")
    monkeypatch.syspath_prepend(str(Path(utils.dirs["socrates"], "python")))
    numbers = absorber_numbers(file)
    sums = {name: output / f"{name}_sums.npz" for name in {**COLUMNS, **AIR} if utils.absorber_id[name] in numbers}
    return file, 0.01 / np.array(spectral.read_band_edges(file)), {name: path for name, path in sums.items() if path.exists()}


def size(file, nu):
    """Number of bands and of gases of a spectral file."""
    return len(nu) - 1, len(absorber_numbers(file))


def read_sums(path):
    """Temperatures and strengths of a file of line sums, in memory."""
    with np.load(path) as f:
        return {"temperatures": f["temperatures"], "strength": f["strength"]}


@pytest.fixture
def plot_with_file(request, spectral_file):
    """The fixture validation_plot for a file like that of the committed plots, else a function that makes no plot.

    It asks for validation_plot only then, because validation_plot fails a test that makes no plot.
    """
    file, nu, _ = spectral_file
    if size(file, nu) != FILE_OF_PLOTS:
        return lambda figure, name: None
    return request.getfixturevalue("validation_plot")


def test_heat_loss_of_columns(short_path, spectral_file, plot_with_file):
    """The heat loss through 10 bar of a pure gas above ground at 1200 K agrees with the sum over all lines, band by band.

    The sizes of the differences in all bands add up, so opposite errors do not cancel. The limit holds for a file of 2048
    bands and random overlap with resorting; for fewer bands the test reports the differences.
    """
    file, nu, sums = spectral_file
    flux, report = {}, []
    for name in (n for n in COLUMNS if n in sums):
        folder = short_path / name
        folder.mkdir()
        pressure, temperature = adiabat(name)
        bands = in_bands(line_by_line(name, read_sums(sums[name]), pressure, temperature), nu)
        for overlap, title in OVERLAPS.items():
            table = with_spectral_file(name, file, folder, pressure, temperature, overlap)
            flux[name, overlap] = table, bands, np.sum(np.abs(table - bands)) / np.sum(bands)
            report.append(f"{name}, {title}: {np.sum(table):.0f} W/m2, {np.sum(bands):.0f} line by line, differences {flux[name, overlap][2]:.4f}")
            print(report[-1])
    if not flux:
        pytest.skip("needs output/<gas>_sums.npz of CO, SO2 or CO2")

    def figure():
        table, bands, _ = flux["CO", "8 0"]
        width, fine = -np.diff(nu), np.linspace(1, 6000, 500)
        fig, ax = plt.subplots(figsize=(7, 3.8), layout="constrained")
        ax.stairs((bands / width)[::-1], nu[::-1], baseline=None, label="line by line", lw=1.8)
        ax.stairs((table / width)[::-1], nu[::-1], baseline=None, label="spectral file", ls="--", lw=1.8)
        ax.plot(fine, planck(fine, COLUMNS["CO"][1]) / lines.BIN, ":", label="black ground, 1200 K")
        ax.set(xlim=(0, 6000), ylim=(0, None), xlabel="wavenumber [cm$^{-1}$]", ylabel="heat loss [W m$^{-2}$ / cm$^{-1}$]",
               title="10 bar of CO above ground at 1200 K")
        fig.legend(loc="outside lower center", ncols=3)
        return fig

    if ("CO", "8 0") in flux:
        plot_with_file(figure, "heat_loss_of_columns")
    if len(nu) - 1 < LIMIT_BANDS:
        pytest.skip(f"the limit is for {LIMIT_BANDS} bands, this file has {len(nu) - 1}: " + "; ".join(report))
    differences = {name: f[2] for (name, overlap), f in flux.items() if overlap == "8 0"}
    assert max(differences.values()) < COLUMN_LIMIT, differences


def test_limit_of_steam(short_path, spectral_file, plot_with_file):
    """The heat loss of saturated steam above water at 400 K, line by line, lies in the published range of 282 to 291 W/m2.

    The spectral file gives the same heat loss within 2 %, for water from 260 to 600 K.
    """
    file, _, sums = spectral_file
    if "H2O" not in sums:
        pytest.skip("needs a spectral file with H2O and output/H2O_sums.npz")
    strength, tolerance = read_sums(sums["H2O"]), 0.02
    exact = {ground: np.sum(line_by_line("H2O", strength, *saturated_steam(ground), numax=4000)) for ground in (*range(260, 321, 10), 400, 600)}
    table = {ground: np.sum(with_spectral_file("H2O", file, short_path, *saturated_steam(ground))) for ground in (260, 280, 320, 400, 600)}
    print({ground: f"{flux:.1f} W/m2 with the file, {exact[ground]:.1f} line by line" for ground, flux in table.items()})

    def figure():
        fig, ax = plt.subplots(figsize=(7, 3.8), layout="constrained")
        ax.axhspan(*STEAM_LIMIT, alpha=0.25, label="published limits")
        ax.plot(list(exact), list(exact.values()), label="line by line")
        ax.plot(list(table), list(table.values()), "o", label="spectral file")
        ax.plot(list(exact), sigma * np.array(list(exact)) ** 4.0, ":", label="no steam")
        ax.set(xlim=(250, 610), ylim=(200, 400), xlabel="temperature of the ground [K]", ylabel="heat loss [W m$^{-2}$]",
               title="Saturated steam above water")
        fig.legend(loc="outside lower center", ncols=4)
        return fig

    plot_with_file(figure, "limit_of_steam")
    assert STEAM_LIMIT[0] < exact[400] < STEAM_LIMIT[1], exact
    assert all(abs(flux / exact[ground] - 1) < tolerance for ground, flux in table.items()), (table, exact)


def thin_air(column, sums):
    """Vertical optical depth of each layer of a column of air in each bin up to 3260 cm-1, in 2 parts.

    The first part has the lines of the gases in AIR and the self continuum of steam. The second is the continuum of steam in
    air of MT_CKD 4.3, which the spectral files do not have.
    """
    steam_mass, avogadro = wings.GASES["H2O"].molar_mass, wings.phys.N_av
    mass = 28.97 * (1 - column["H2O"]) + steam_mass * column["H2O"]  # [g mol-1]
    molecules = np.diff(column["pressure_levels"]) / 9.80665 / mass * avogadro * 0.1  # [cm-2]
    with netCDF4.Dataset(water_continuum.MT_CKD) as table:
        air_table = table["wavenumbers"][:].data, table["for_absco_ref"][:].data
    for i, (p, t, steam) in enumerate(zip(column["pressure"], column["temperature"], column["H2O"], strict=True)):
        depth = 0
        for name in AIR:
            nu, absorption = cross_section(name, strength_at(sums[name], t, 4500), p / 1e5, t, fraction=column[name][i])
            depth = depth + absorption * column[name][i]
        density = steam * p * steam_mass * 1e-3 / (R * t)  # of steam [kg m-3]
        depth = depth + water_continuum.continuum(nu, t) * density * steam_mass / (0.1 * avogadro) * steam
        in_air = np.interp(nu, *air_table) * nu * np.tanh(lines.C2 * nu / (2 * t)) * p / water_continuum.P_REF * wings.T_REF / t
        n = round(3260 / lines.BIN)
        yield depth[:n] * molecules[i], in_air[:n] * (1 - steam) * steam * molecules[i]


def air_column():
    """Column 25 of CKDMIP: its state, and its published fluxes in bands."""
    column = json.loads((DATA / "ckdmip_thin_air.json").read_text())
    return {key: value if isinstance(value, str) else np.array(value) for key, value in column.items()}


@functools.cache
def air_line_by_line(*paths):
    """Heat out at the top and heat from the air to the ground in each bin [W m-2], from the files of line sums of AIR.

    Returns this pair of fluxes with the continuum of steam in air, and without it.
    """
    column = air_column()
    layers = list(thin_air(column, dict(zip(AIR, map(read_sums, paths), strict=True))))
    level_t = column["temperature_levels"]
    ground = planck((np.arange(len(layers[0][0])) + 0.5) * lines.BIN, level_t[-1])

    def fluxes(depths):
        up, through = flux_out(depths, level_t)
        return up + through * ground, flux_out(depths[::-1], level_t[::-1])[0]

    return fluxes([a + b for a, b in layers]), fluxes([a for a, _ in layers])


@pytest.fixture
def air_sums(spectral_file):
    """Files of line sums of the gases in AIR, in this order."""
    sums = spectral_file[2]
    if not AIR.keys() <= sums.keys():
        pytest.skip("needs a spectral file with H2O, CO2, O3 and CH4, and output/<gas>_sums.npz of these gases")
    return [sums[name] for name in AIR]


@pytest.fixture
def air_errors(short_path, spectral_file, air_sums):
    """Relative error of the two fluxes of a spectral file for each of OVERLAPS, against the lines of the same gases."""
    file, nu, _ = spectral_file
    column = air_column()
    inside = nu[:-1] <= column["band_edges"][-1]
    _, without_continuum = air_line_by_line(*air_sums)
    exact = [np.sum(in_bands(flux, nu)[inside]) for flux in without_continuum]
    mass = 28.97 * (1 - column["H2O"]) + wings.GASES["H2O"].molar_mass * column["H2O"]
    gases = {short: column[name] * wings.GASES[name].molar_mass / mass for name, short in AIR.items()}
    levels, layers = (column["pressure_levels"], column["temperature_levels"]), (column["pressure"], column["temperature"])
    errors = {}
    for overlap, title in OVERLAPS.items():
        up, down = with_socrates(file, short_path, levels, layers, gases, 28.97, f"-g {overlap} -u", gravity=9.80665)
        table = np.sum(up[inside, 0]), np.sum(down[inside, -1])
        errors[overlap] = [float(a / b - 1) for a, b in zip(table, exact, strict=True)]
        print(f"{title}: {table[0]:.2f} and {table[1]:.2f} W/m2, {exact[0]:.2f} and {exact[1]:.2f} line by line, "
              f"errors {errors[overlap][0]:+.4f} and {errors[overlap][1]:+.4f}")
    assert np.all(np.isfinite(list(errors.values()))), errors
    return errors


def test_fluxes_of_thin_air(air_sums, validation_plot):
    """The thermal fluxes of a column of tropical air, line by line, agree with CKDMIP (Hogan and Matricardi 2020) within 1 %."""
    column = air_column()
    level_t, edges = column["temperature_levels"], column["band_edges"]
    published = column["up_at_top"], column["down_at_ground"]
    n2o = column["n2o_up_at_top"], column["n2o_down_at_ground"]
    with_continuum, _ = air_line_by_line(*air_sums)
    exact = [in_bands(f, edges[::-1])[::-1] + part for f, part in zip(with_continuum, n2o, strict=True)]

    def figure():
        fig, axes = plt.subplots(1, 2, figsize=(7, 3.8), layout="constrained", sharey=True)
        for ax, reference, ours, title in zip(axes, published, exact, ("out at the top", "from the air to the ground"), strict=True):
            ax.stairs(reference / np.diff(edges), edges, baseline=None, label="CKDMIP", lw=1.8)
            ax.stairs(ours / np.diff(edges), edges, baseline=None, label="line by line", ls="--", lw=1.8)
            ax.plot(np.arange(10, 2500, 10), planck(np.arange(10, 2500, 10), level_t[-1]) / lines.BIN, ":", label="black ground, 300 K")
            ax.set(xlim=(0, 2500), ylim=(0, None), xlabel="wavenumber [cm$^{-1}$]", title=title)
        axes[0].set_ylabel("heat flux [W m$^{-2}$ / cm$^{-1}$]")
        fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=3)
        return fig

    validation_plot(figure, "fluxes_of_thin_air")
    result = {"CKDMIP": [np.sum(f) for f in published], "line by line": [np.sum(f) for f in exact]}
    print({name: [f"{x:.2f}" for x in pair] for name, pair in result.items()})
    assert np.allclose(result["line by line"], result["CKDMIP"], rtol=AIR_LIMIT, atol=0), result


def test_thin_air_with_the_spectral_file(request, spectral_file, air_errors):
    """The fluxes with the spectral file agree within 1 % with those of the lines, for both of OVERLAPS.

    Both lack N2O and the continuum of steam in air, which no file has. A file of 32 bands must miss the limit.
    """
    if len(spectral_file[1]) - 1 == 32:
        reason = "32 bands are too wide for thin air: see the page Validation/line_opacities"
        request.node.add_marker(pytest.mark.xfail(strict=True, raises=AssertionError, reason=reason))
    assert np.abs(list(air_errors.values())).max() <= AIR_LIMIT, air_errors


def test_error_of_32_bands_in_thin_air(request, spectral_file):
    """The error of the file with 32 bands of these programs has the sign and size that the validation page states."""
    file, nu, _ = spectral_file
    if size(file, nu) != FILE_OF_AIR_ERROR:
        pytest.skip("for a file with 32 bands and 14 gases")
    air_errors = request.getfixturevalue("air_errors")
    for overlap, expected in AIR_ERROR_32_BANDS.items():
        assert air_errors[overlap] == pytest.approx(expected, abs=2e-4), air_errors
