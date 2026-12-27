"""Comparison of the line shapes with measured spectra of dense, hot gas, for docs/Validation/line_opacities.md.

Run: python -m pytest spectraltools/tests/test_validation.py -m reference_pinned [--validation-plots]
"""
import csv
import hashlib
import io
import re
import zipfile
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pytest
from scipy.constants import atm, k, physical_constants

import src.lines as lines
import src.utils as utils
import src.wings as wings

DATA = Path(__file__).parent / "data"
LOSCHMIDT = physical_constants["Loschmidt constant (273.15 K, 101.325 kPa)"][0] * 1e-6  # [cm-3], density of 1 amagat

pytestmark = pytest.mark.reference_pinned


def table_of_today(distance, pressure, temperature):
    """Line of the Proudspire files: half width of 0.07 cm-1/bar for each gas, cut at 40 cm-1."""
    return np.where(distance <= 40, wings.lorentz(distance, 0.07 * pressure * (296 / temperature) ** 0.5), 0)


def transmission(name, strength, pressure, temperature, column, shapes=None):
    """Wavenumber [cm-1] and transmission of a column [cm-2] of a gas, from the strengths of its lines in each bin."""
    gas, grid = wings.GASES[name], wings.Grid(len(strength), 3000.0)
    if shapes is None:
        shapes = wings.line_shapes(name, gas, pressure, temperature, 1.0, grid)
    else:
        shapes = [shapes(grid.distance, pressure, temperature)] * (3 if gas.wing == "co2" else 1)
    transformed = wings.transform(wings.doppler(strength.astype(float), temperature, gas.molar_mass), gas.wing, grid)
    return grid.nu, np.exp(-wings.widen(transformed, shapes, grid) / lines.BIN * column)


def smooth(values, width):
    """Mean over a width [cm-1]."""
    n = round(width / lines.BIN)
    return np.convolve(values, np.ones(n) / n, "same")


def test_band_edges_of_dense_co(tmp_path, validation_plot):
    """The edges of the CO band at 70 bar lie where Brodbeck et al. (1994, fig. 6) measured them.

    The blue edge at 297 K counts up to a transmission of 0.5: above it, the authors had to take off the absorption of CO2.
    """
    temperatures = {"a": 297.0, "b": 691.0}
    amagat, path_length, tolerance = {"a": 63.7, "b": 26.4}, 7.1, 8.0
    with np.load(lines.sum_list(lines.LISTS["CO"], temperatures.values(), tmp_path / "co.npz")) as sums:
        strength = sums["strength"][:round(6000 / lines.BIN)]
    with open(DATA / "brodbeck1994_fig6.csv") as f:
        measured = list(csv.DictReader(line for line in f if not line.startswith("#")))
    curves, errors = {}, {"new": [], "today": []}
    for j, (panel, t) in enumerate(temperatures.items()):
        for law, shapes in (("new", None), ("today", table_of_today)):
            nu, tau = transmission("CO", strength[:, j], 70.0, t, amagat[panel] * LOSCHMIDT * path_length, shapes)
            curves[panel, law] = tau = smooth(tau, 5)
            for point in (p for p in measured if p["panel"] == panel):
                level = float(point["transmission"])
                side = (nu > 1850) & (nu < 2100) if point["flank"] == "red" else (nu > 2180) & (nu < 2500)
                clear = nu[side & (tau > level)]
                edge = clear.max() if point["flank"] == "red" else clear.min()
                if (panel, point["flank"]) != ("a", "blue") or level <= 0.5:
                    errors[law].append(edge - float(point["wavenumber"]))

    def figure():
        fig, axes = plt.subplots(1, 2, figsize=(8, 3.6), sharey=True, layout="constrained")
        for ax, (panel, t) in zip(axes, temperatures.items()):
            show = slice(round(1880 / lines.BIN), round(2420 / lines.BIN), 80)
            ax.plot(nu[show], curves[panel, "new"][show], label="new law")
            ax.plot(nu[show], curves[panel, "today"][show], "--", label="cut at 40 cm$^{-1}$, width of 0.07")
            points = [p for p in measured if p["panel"] == panel]
            ax.errorbar([float(p["wavenumber"]) for p in points], [float(p["transmission"]) for p in points],
                        xerr=[float(p["error"]) for p in points], fmt="o", ms=4, label="measured")
            ax.set(title=f"{t:.0f} K, 70 bar", xlabel="wavenumber [cm$^{-1}$]")
        axes[0].set_ylabel("transmission of 7.1 cm of CO")
        fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=3)
        return fig

    validation_plot(figure, "co_band_edges")
    assert len(errors["new"]) == 18
    assert np.max(np.abs(errors["new"])) < tolerance
    assert np.max(np.abs(errors["today"])) > tolerance


@pytest.fixture(scope="session")
def dammann(tmp_path_factory):
    """Measured spectra of CO2 (Dammann et al. 2024, doi:10.1016/j.jqsrt.2024.109121), from the supplement of the paper."""
    url = "https://ars.els-cdn.com/content/image/1-s2.0-S0022407324002280-mmc1.zip"
    with lines.open_url(url) as f:
        content = f.read()
    assert hashlib.sha256(content).hexdigest() == "5c665e3489ed139e68c2f9830cc290ccbf245292ff2101d06ffbef355132d132"
    spectra = {}
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        for name in archive.namelist():
            if number := re.search(r"spectrum_(\d+)\.txt$", name):
                text = archive.read(name).decode()
                pressure, temperature = re.search(r"at ([\d.]+) bar and ([\d.]+) K", text.splitlines()[0]).groups()
                spectra[int(number[1])] = float(pressure), float(temperature), np.loadtxt(io.StringIO(text))
    return spectra


def strength_at(sums, temperature):
    """Strengths below 9,000 cm-1 at a temperature between those of the sums: ln S is linear in 1/T."""
    t, n = sums["temperatures"], round(9000 / lines.BIN)
    j = np.searchsorted(t, temperature) - 1
    weight = (1 / temperature - 1 / t[j + 1]) / (1 / t[j] - 1 / t[j + 1])
    low, high = sums["strength"][:n, j].astype(float), sums["strength"][:n, j + 1].astype(float)
    return low ** weight * high ** (1 - weight)


def test_spectra_of_hot_dense_co2(dammann, validation_plot):
    """The transmission of CO2 at 5 to 40 bar and 771 to 1281 K agrees with 8 measured spectra.

    The supplement gives a path of 30.28 cm; the area of the measured bands needs a tenth of it.
    """
    path = Path(utils.dirs["output"], "CO2_sums.npz")
    if not path.exists():
        pytest.skip("needs output/CO2_sums.npz: python Tsum_lines.py CO2 output/CO2_sums.npz")
    path_length, tolerance, rms, curves = 3.028, 0.025, {}, {}
    with np.load(path) as f:
        sums = {"temperatures": f["temperatures"], "strength": f["strength"]}
    for number in (15, 16, 17, 18, 20, 21, 22, 23):
        pressure, t, spectrum = dammann[number]
        column = pressure * 1e5 / (k * t) * 1e-6 * path_length
        for law, shapes in (("new", None), ("today", table_of_today)):
            nu, tau = transmission("CO2", strength_at(sums, t), pressure, t, column, shapes)
            curves[number, law] = np.interp(spectrum[:, 0], nu, smooth(tau, 1))
            rms[number, law] = np.sqrt(np.mean((curves[number, law] - spectrum[:, 1]) ** 2))

    def figure():
        fig, axes = plt.subplots(2, 1, figsize=(8, 5), sharex=True, sharey=True, layout="constrained")
        for ax, number in zip(axes, (18, 23)):
            pressure, t, spectrum = dammann[number]
            for values, style, label in ((spectrum[:, 1], "-", "measured"), (curves[number, "new"], "-", "new law"),
                                         (curves[number, "today"], "--", "cut at 40 cm$^{-1}$, width of 0.07")):
                n = len(values) // 25 * 25
                ax.plot(spectrum[:n, 0].reshape(-1, 25).mean(1), values[:n].reshape(-1, 25).mean(1), style, lw=1, label=label)
            ax.set(title=f"{t:.0f} K, {pressure:.0f} bar", ylabel="transmission of 3 cm")
        axes[1].set_xlabel("wavenumber [cm$^{-1}$]")
        fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=3)
        return fig

    validation_plot(figure, "co2_dense_spectra")
    print(rms)
    assert max(rms[n, "new"] for n, law in rms if law == "new") < tolerance
    assert max(rms[n, "today"] for n, law in rms if law == "today") > tolerance
