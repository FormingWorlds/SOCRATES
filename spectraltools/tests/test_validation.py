"""Comparison of the line shapes with measured spectra of dense, hot gas, for docs/Validation/line_opacities.md.

Run: python -m pytest spectraltools/tests/test_validation.py -m reference_pinned [--validation-plots]
"""
import csv
import hashlib
import io
import re
import zipfile
from functools import partial
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pytest
from scipy.constants import k, physical_constants

import src.lines as lines
import src.utils as utils
import src.wings as wings

DATA = Path(__file__).parent / "data"
LOSCHMIDT = physical_constants["Loschmidt constant (273.15 K, 101.325 kPa)"][0] * 1e-6  # [cm-3], density of 1 amagat

pytestmark = pytest.mark.reference_pinned


def table_of_today(distance, pressure, temperature, end=40):
    """Line of the Proudspire files: half width of 0.07 cm-1/bar for each gas, cut at 40 cm-1 (H2O: 25 cm-1)."""
    return np.where(distance <= end, wings.lorentz(distance, 0.07 * pressure * (296 / temperature) ** 0.5), 0)


def cross_section(name, strength, pressure, temperature, shapes=None, fraction=1.0):
    """Wavenumber [cm-1] and cross-section of a gas [cm2 per molecule], from the strengths of its lines in each bin.

    `fraction` is the mole fraction of the gas, 1 for a pure gas.
    """
    gas, grid = wings.GASES[name], wings.Grid(len(strength), 3000.0)
    if shapes is None:
        shapes = wings.line_shapes(name, gas, pressure, temperature, fraction, grid)
    else:
        shapes = [shapes(grid.distance, pressure, temperature)] * (3 if gas.wing == "co2" else 1)
    transformed = wings.transform(strength.astype(float), gas, temperature, grid)
    return grid.nu, wings.widen(transformed, shapes, grid) / lines.BIN


def transmission(name, strength, pressure, temperature, column, shapes=None):
    """Wavenumber [cm-1] and transmission of a column [cm-2] of a pure gas."""
    nu, absorption = cross_section(name, strength, pressure, temperature, shapes)
    return nu, np.exp(-absorption * column)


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


def strength_in_table(name, strength, pressures, temperature, shapes=None):
    """Strength of a table and its largest change in 1 of 64 bands, as parts of the summed strength of the lines."""
    gas, grid = wings.GASES[name], wings.Grid(len(strength))
    edges = np.round(np.geomspace(10, 50000, 65) / lines.BIN).astype(int)
    transformed, total, result = wings.transform(strength, gas, temperature, grid), strength.sum(), []
    for p in pressures:
        shape = [shapes(grid.distance, p, temperature)] if shapes else wings.line_shapes(name, gas, p, temperature, 1.0, grid)
        widened = wings.widen(transformed, shape, grid)
        change = np.add.reduceat(widened - strength, edges)[:-1]
        result.append((widened.sum() / total, np.max(np.abs(change)) / total))
    return np.transpose(result)


def part_of_a_cut_line(pressure, temperature, end=40):
    """Part of the strength of a Lorentz line inside a distance [cm-1], for the half width of the Proudspire files."""
    return 2 / np.pi * np.arctan(end / (0.07 * pressure * (296 / temperature) ** 0.5))


def test_table_keeps_the_strength_of_the_lines(validation_plot):
    """The cross-sections of each gas hold the summed strength of its lines from 1e-5 to 10,000 bar.

    Steam at 300 K counts up to 0.01 bar, as it condenses at 0.035 bar. O3 counts up to 1 bar, as its lines end at 40 cm-1.
    """
    files = {name: Path(utils.dirs["output"], f"{name}_sums.npz") for name in wings.GASES}
    if not files["CO"].exists():
        pytest.skip("needs output/CO_sums.npz: python Tsum_lines.py CO output/CO_sums.npz; other gases in the same way")
    pressures, temperatures, tolerance = np.logspace(-5, 4, 10), (300.0, 1000.0, 2000.0, 3000.0), 0.01
    cut, spread = {}, []
    for name, path in ((n, p) for n, p in files.items() if p.exists()):
        with np.load(path) as sums:
            strength = sums["strength"][:, np.searchsorted(sums["temperatures"], temperatures)].T.astype(float)
        for t, s in zip(temperatures, strength):
            valid = pressures < (0.03 if (name, t) == ("H2O", 300.0) else 3 if name == "O3" else np.inf)
            if s.any():  # no level of N2 is populated in cold gas
                kept, change = strength_in_table(name, s, pressures[valid], t)
                assert np.max(np.abs(kept - 1)) < tolerance, f"{name} at {t:.0f} K"
                assert np.max(change[pressures[valid] < 3]) < tolerance, f"{name} at {t:.0f} K"
                spread.append(np.pad(kept, (0, np.sum(~valid)), constant_values=np.nan))
            if name == "CO":
                cut[t] = strength_in_table(name, s, pressures, t, table_of_today)[0]
                assert cut[t] == pytest.approx(part_of_a_cut_line(pressures, t), abs=1e-3)

    def figure():
        fig, ax = plt.subplots(figsize=(7, 3.8), layout="constrained")
        ax.plot(pressures, np.nanmin(spread, axis=0), label="new law, all gases")
        fine = np.logspace(-1, 4, 100)
        for t, style in ((300.0, "--"), (3000.0, ":")):
            line, = ax.plot(fine, part_of_a_cut_line(fine, t), style, label=f"cut line, {t:.0f} K")
            ax.plot(pressures[4:], cut[t][4:], "o", ms=5, color=line.get_color())
        ax.set(xscale="log", xlim=(0.07, 1.4e4), ylim=(0, 1.08), xlabel="pressure [bar]", ylabel="part of the line strength")
        fig.legend(loc="outside lower center", ncols=3)
        return fig

    validation_plot(figure, "strength_of_lines")


def test_tables_of_another_program(validation_plot):
    """The mean cross-sections of 8 gases at 1 bar agree with those of ExoMolOP (Chubb et al. 2021), made with ExoCross.

    Both use the same line lists. The points of ExoMolOP are 1/15,000 of the wavenumber apart, so at 1000 K they hit some
    narrow lines and miss others; a gas counts there with a tolerance of 4 %, at 2000 and 3000 K with 2 %.
    """
    path = DATA / "exomolop_band_means.csv"
    table = np.loadtxt(path, delimiter=",", skiprows=3, dtype=str)
    edges, tolerance = np.geomspace(200, 33000, 41), {1000.0: 0.04, 2000.0: 0.02, 3000.0: 0.02}
    cells, widths, means = np.round(edges / lines.BIN).astype(int), np.diff(edges), {}
    for name, t, *other in table:
        lists = "_MM" if name == "CH4" else ""  # ExoMolOP uses this list alone
        sums_path, t = Path(utils.dirs["output"], f"{name}_sums{lists}.npz"), float(t)
        if not sums_path.exists():
            continue
        with np.load(sums_path) as sums:
            strength = sums["strength"][:, np.searchsorted(sums["temperatures"], t)].astype(float)
        nu, absorption = cross_section(name, strength, 1.0, t)
        means[name, t] = ours, other = np.add.reduceat(absorption, cells)[:-1] * lines.BIN / widths, np.array(other, float)
        assert (ours @ widths) / (other @ widths) == pytest.approx(1, abs=tolerance[t]), f"{name} at {t:.0f} K"
        strong = other * widths > 1e-3 * (other @ widths)
        assert np.median(ours[strong] / other[strong]) == pytest.approx(1, abs=0.01), f"{name} at {t:.0f} K"
    if not {("SO2", 2000.0), ("OCS", 2000.0)} <= set(means):
        pytest.skip("needs output/<gas>_sums.npz of SO2 and OCS: python Tsum_lines.py SO2 output/SO2_sums.npz")

    def figure():
        fig, axes = plt.subplots(1, 2, figsize=(8, 3.6), sharey=True, layout="constrained")
        for ax, name, title in zip(axes, ("SO2", "OCS"), ("SO$_2$, 2000 K, 1 bar", "OCS, 2000 K, 1 bar")):
            ours, other = means[name, 2000.0]
            ax.plot(np.sqrt(edges[1:] * edges[:-1]), ours, label="these programs")
            ax.plot(np.sqrt(edges[1:] * edges[:-1]), other, "o", ms=4, label="ExoMolOP")
            ax.set(xscale="log", yscale="log", xlim=(180, 1.2e4), ylim=(1e-26, 1e-18), title=title, xlabel="wavenumber [cm$^{-1}$]")
            ax.minorticks_off()
        axes[0].set_ylabel("mean cross-section [cm$^2$]")
        fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=2)
        return fig

    validation_plot(figure, "exomolop_band_means")


def test_two_lists_of_methane(validation_plot):
    """HITEMP2020 has the strength that its authors publish, and MM agrees with it at 1000 K but not in hotter gas."""
    paths = {name: Path(utils.dirs["output"], f"CH4_sums_{name}.npz") for name in ("MM", "HITEMP2020")}
    if not all(path.exists() for path in paths.values()):
        pytest.skip("needs both lists of CH4: python Tsum_lines.py CH4 output/CH4_sums.npz --hitran 06_HITEMP2020.par.bz2 12C-1H4__MM.pf")
    strength = {}
    for name, path in paths.items():
        with np.load(path) as sums:
            strength[name], temperatures = sums["strength"], sums["temperatures"]
    column = {t: j for j, t in enumerate(temperatures)}
    for t, limit, published in np.loadtxt(DATA / "hargreaves2020_table2.csv", delimiter=",", skiprows=3):
        if t in column:
            total = strength["HITEMP2020"][:round(limit / lines.BIN), column[t]].sum(dtype=float)
            assert total * 1e17 == pytest.approx(published, rel=0.05), f"{t:.0f} K"

    edges, shown = np.arange(400, 12001, 200), (1000, 1300, 2000)
    cells = np.round(edges / lines.BIN).astype(int)
    at_shown = {name: values[:cells[-1] + 1, [column[t] for t in shown]].astype(float) for name, values in strength.items()}
    in_ranges = {name: np.add.reduceat(values, cells)[:-1] for name, values in at_shown.items()}
    ratio = in_ranges["HITEMP2020"] / in_ranges["MM"]
    main, red = in_ranges["MM"][:, 0] > 1e-3 * in_ranges["MM"][:, 0].sum(), edges[:-1] < lines.HITEMP_RED[0]
    assert np.all(np.abs(ratio[main, 0] - 1) < 0.1)  # the lists agree in cooler gas
    assert np.median(ratio[red, 2]) > 1.3 and np.median(ratio[~red, 2]) < 0.9  # hot gas: each list where it has more lines

    def figure():
        fig, (top, bottom) = plt.subplots(2, 1, figsize=(7, 5.4), layout="constrained")
        window = slice(round(4500 / lines.BIN), round(5300 / lines.BIN), round(20 / lines.BIN))
        for name, style in (("HITEMP2020", "-"), ("MM", "--")):
            mean = smooth(at_shown[name][:, 1], 20) / lines.BIN
            top.plot(np.arange(len(mean))[window] * lines.BIN, mean[window], style, label=name)
        top.set(yscale="log", ylabel="strength per cm$^{-1}$\n[cm$^2$], 1300 K")
        for j, style in enumerate((":", "--", "-")):
            bottom.stairs(ratio[:, j], edges, ls=style, lw=1.5, baseline=None, color=f"C{j + 2}", label=f"{shown[j]} K")
        bottom.set(yscale="log", yticks=(0.5, 1, 2, 5), yticklabels=("0.5", "1", "2", "5"), ylabel="HITEMP2020 / MM", xlabel="wavenumber [cm$^{-1}$]")
        for ax in (top, bottom):
            ax.minorticks_off()
            ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5))
        return fig

    validation_plot(figure, "ch4_line_lists")


def measured_spectra():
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


def strength_at(sums, temperature, numax=9000):
    """Strengths below a wavenumber [cm-1] at a temperature between those of the sums: ln S is linear in 1/T."""
    t, n = sums["temperatures"], round(numax / lines.BIN)
    j = np.searchsorted(t, temperature) - 1
    weight = (1 / temperature - 1 / t[j + 1]) / (1 / t[j] - 1 / t[j + 1])
    low, high = sums["strength"][:n, j].astype(float), sums["strength"][:n, j + 1].astype(float)
    return low ** weight * high ** (1 - weight)


def test_spectra_of_hot_dense_co2(validation_plot):
    """The transmission of CO2 at 5 to 40 bar and 771 to 1281 K agrees with 8 measured spectra.

    The paper gives a path of 30.28 cm. The test uses a tenth of it: the area of the weak band at 2.0 um depends on the
    path and on the strength of its lines only, and gives 3.0 to 3.2 cm in all spectra.
    """
    path = Path(utils.dirs["output"], "CO2_sums.npz")
    if not path.exists():
        pytest.skip("needs output/CO2_sums.npz: python Tsum_lines.py CO2 output/CO2_sums.npz")
    measured, path_length, tolerance, rms, curves = measured_spectra(), 3.028, 0.025, {"new": [], "today": []}, {}
    with np.load(path) as f:
        sums = {"temperatures": f["temperatures"], "strength": f["strength"]}
    for number in (15, 16, 17, 18, 20, 21, 22, 23):
        pressure, t, spectrum = measured[number]
        density, strength = pressure * 1e5 / (k * t) * 1e-6, strength_at(sums, t)  # cm-3, cm per molecule
        weak = slice(round(4600 / lines.BIN), round(5300 / lines.BIN))
        band = (spectrum[:, 0] > 4600) & (spectrum[:, 0] < 5300)
        area = np.trapezoid(-np.log(spectrum[band, 1]), spectrum[band, 0])
        assert area / (density * strength[weak].sum()) == pytest.approx(path_length, rel=0.1)
        for law, shapes in (("new", None), ("today", table_of_today)):
            nu, tau = transmission("CO2", strength, pressure, t, density * path_length, shapes)
            curves[number, law] = np.interp(spectrum[:, 0], nu, smooth(tau, 1))
            rms[law].append(np.sqrt(np.mean((curves[number, law] - spectrum[:, 1]) ** 2)))

    def figure():
        fig, ax = plt.subplots(figsize=(7, 3.6), layout="constrained")
        pressure, t, spectrum = measured[18]
        for values, style, label in ((spectrum[:, 1], "-", "measured"), (curves[18, "new"], "-", "new law"),
                                     (curves[18, "today"], "--", "cut at 40 cm$^{-1}$, width of 0.07")):
            show = slice(np.searchsorted(spectrum[:, 0], 2350), np.searchsorted(spectrum[:, 0], 2650), 4)
            ax.plot(spectrum[show, 0], values[show], style, label=label)
        ax.set(xlabel="wavenumber [cm$^{-1}$]", ylabel="transmission of 3 cm of CO$_2$", title=f"{t:.0f} K, {pressure:.0f} bar")
        fig.legend(loc="outside lower center", ncols=3)
        return fig

    validation_plot(figure, "co2_dense_spectra")
    assert np.max(rms["new"]) < tolerance
    assert np.max(rms["today"]) > tolerance


def test_far_wings_of_hot_steam(validation_plot):
    """The absorption between the bands of steam at 575 to 875 K has the size that Hartmann et al. (1993, tables 1 to 3) measured.

    As in the paper, Lorentz lines within 30 cm-1 are taken off, and the rest is divided by the square of the density. The
    typical factor between law and measurement is the exponential of the root mean square of ln(law / measurement).

    The limit of 1.5 is the spread of published values at these wavenumbers: MT_CKD was 50 % too strong at 2500 cm-1
    (Mlawer et al. 2023, section 3.1), and Hartmann et al. (p. 682) give 50 % for their values near 2100 cm-1. The law misses
    it by a little over all values, and passes in the windows above 2300 cm-1.
    """
    path = Path(utils.dirs["output"], "H2O_sums.npz")
    if not path.exists():
        pytest.skip("needs output/H2O_sums.npz: python Tsum_lines.py H2O output/H2O_sums.npz")
    nu, temperature, measured = np.loadtxt(DATA / "hartmann1993_tables.csv", delimiter=",", skiprows=3, unpack=True)
    amagats, tolerance, known_miss, curves = 20.0, 1.5, 1.51, {}

    def lorentz(distance, pressure, t):
        return wings.lorentz(distance, wings.half_width(wings.GASES["H2O"], pressure, t, 1.0))

    def near(distance, pressure, t):
        return np.where(distance <= 30, lorentz(distance, pressure, t), 0)

    calculated = {"new": np.zeros(len(nu)), "Lorentz": np.zeros(len(nu))}
    for t in np.unique(temperature):
        with np.load(path) as sums:
            strength = strength_at(sums, t)
        pressure, at = amagats * wings.ATM * t / 273.15, temperature == t  # ideal gas
        grid_nu, lines_near = cross_section("H2O", strength, pressure, t, near)
        for law, shapes in (("new", None), ("Lorentz", lorentz)):
            far = (cross_section("H2O", strength, pressure, t, shapes)[1] - lines_near) * LOSCHMIDT / amagats
            calculated[law][at] = np.interp(nu[at], grid_nu, far)
            curves[t, law] = far

    def factor(law, chosen):
        return np.exp(np.sqrt(np.mean(np.log(calculated[law] / (measured * 1e-5))[chosen] ** 2)))

    def figure():
        fig, axes = plt.subplots(1, 2, figsize=(8, 3.8), sharey=True, layout="constrained")
        for ax, (low, high) in zip(axes, ((2060, 2620), (4080, 4600))):
            show = slice(round(low / lines.BIN), round(high / lines.BIN), 800)
            at = (temperature == 675) & (nu > low) & (nu < high)
            ax.plot(nu[at], measured[at] * 1e-5, "o", ms=4, label="measured")
            ax.plot(grid_nu[show], curves[675.0, "new"][show], label="new law")
            ax.plot(grid_nu[show], curves[675.0, "Lorentz"][show], "--", label="Lorentz line without a factor")
            ax.set(yscale="log", ylim=(1e-5, 2e-3), xlabel="wavenumber [cm$^{-1}$]")
        axes[0].set_ylabel("far wings [cm$^{-1}$ amagat$^{-2}$]")
        fig.legend(*axes[1].get_legend_handles_labels(), loc="outside lower center", ncols=3)
        return fig

    validation_plot(figure, "h2o_far_wings")
    for window in ((nu > 2300) & (nu < 3000), nu > 4000):
        assert factor("new", window) < tolerance
        assert factor("Lorentz", window) > tolerance
    assert factor("new", nu > 0) == pytest.approx(known_miss, abs=0.02)


def test_band_strength_of_dense_steam(validation_plot):
    """The band of H2O at 7000 cm-1 loses strength from 70 to 400 bar as Jin and Ikawa (2003, fig. 4) measured at 673 K.

    As in the paper, the strength counts from 6200 to 7800 cm-1, above the absorption at 7800 cm-1. Hydrogen bonds between
    the molecules also weaken the band. The law does not know them, so the tolerance is wide.
    """
    path = Path(utils.dirs["output"], "H2O_sums.npz")
    if not path.exists():
        pytest.skip("needs output/H2O_sums.npz: python Tsum_lines.py H2O output/H2O_sums.npz")
    pressure, measured = np.loadtxt(DATA / "jin2003_fig4.csv", delimiter=",", skiprows=3, usecols=(0, 1), unpack=True)
    with np.load(path) as sums:
        strength = strength_at(sums, 673.0)
    band, curves, tolerance = slice(round(6200 / lines.BIN), round(7800 / lines.BIN)), {}, 0.12
    for law, shapes in (("new", None), ("today", partial(table_of_today, end=25))):
        spectra = [cross_section("H2O", strength, p, 673.0, shapes)[1] for p in pressure]
        curves[law] = np.array([np.sum(s[band] - s[band.stop]) for s in spectra])
        curves[law] /= curves[law][0]
    measured = measured / measured[0]

    def figure():
        fig, ax = plt.subplots(figsize=(7, 3.6), layout="constrained")
        ax.plot(pressure, measured, "o", ms=4, label="measured")
        ax.plot(pressure, curves["new"], label="new law")
        ax.plot(pressure, curves["today"], "--", label="cut at 25 cm$^{-1}$, width of 0.07")
        ax.set(xlabel="pressure [bar]", ylabel="strength / strength at 70 bar", title="H$_2$O at 673 K, 6200 to 7800 cm$^{-1}$")
        fig.legend(loc="outside lower center", ncols=3)
        return fig

    validation_plot(figure, "h2o_dense_band")
    assert np.max(np.abs(curves["new"] - measured)) < tolerance
    assert np.max(np.abs(curves["today"] - measured)) > tolerance
