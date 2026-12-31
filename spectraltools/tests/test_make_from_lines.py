"""Spectral file from the cross-sections of wings.py: check of the input files, and the complete chain on 2 small gases."""
import json
import os
import re
import shutil
import subprocess
from itertools import combinations_with_replacement
from pathlib import Path

import numpy as np
import pytest
from netCDF4 import Dataset

import src.netcdf as netcdf
import src.phys as phys
import src.spectral as spectral
import src.utils as utils
import src.wings as wings
import Tmake_spectralfile_lines as make
import Tupload_zenodo
from src.lines import BIN, source

PROUDSPIRE = json.loads((Path(__file__).parent / "data" / "proudspire_axes.json").read_text())
PRESSURES, TEMPERATURES = [0.01, 1.0, 100.0], [25.0, 100.0, 450.0, 1000.0, 2000.0]
needs_socrates = pytest.mark.skipif(shutil.which("prep_spec") is None, reason="SOCRATES is not compiled")


@pytest.fixture
def small_grid(short_path, monkeypatch):
    """Output folder and a grid of 3 pressures, 5 temperatures and 10 to 2,500 cm-1."""
    monkeypatch.setitem(utils.dirs, "output", str(short_path))
    monkeypatch.setattr(make, "PRESSURES", PRESSURES)
    monkeypatch.setattr(make, "TEMPERATURES", TEMPERATURES)
    monkeypatch.setattr(make, "NUMAX", 2500.0)
    return short_path


def cross_sections(folder, gas, pressures=PRESSURES, temperatures=TEMPERATURES, numax=2500.0, lists=None):
    """Cross-sections of 300 random lines, in the place where the program looks for them."""
    rng = np.random.default_rng(len(gas))
    strength = np.zeros((int(3000 / BIN), len(temperatures)), np.float32)
    place = rng.integers(int(15 / BIN), int(2900 / BIN), 300)
    strength[place] = (10 ** rng.uniform(-23, -20, 300))[:, None] * np.linspace(2, 1, len(temperatures))
    np.savez(folder / f"{gas}.npz", strength=strength, temperatures=temperatures, n_lines=300, gas=gas, source=lists or source(gas))
    return wings.write_cross_sections(gas, folder / f"{gas}.npz", folder / f"t_{gas}.nc", pressures, 10.0, numax, threads=2)


def weights_of(path, block):
    """Weights of the k-terms of a spectral file: (band, gas) -> array from block 5, (band, continuum) -> array from block 19."""
    rows = [line.split() for line in Path(path).read_text().split(f"*BLOCK: TYPE ={block:5d}")[1].split("*END")[0].splitlines()]
    out, key = {}, None
    for row in rows:
        if len(row) == {5: 5, 19: 4}[block] and all(x.isdigit() for x in row):
            key = int(row[0]), int(row[1])
            out[key] = []
        elif key and len(row) == 2 and "E" in row[1]:  # value at the reference point, weight
            out[key].append(float(row[1]))
    return out


def tables_of(path, block, second):
    """Tables of a .sf_k file: (band, number after the word `second`, k-terms) -> all numbers of the table."""
    number = r"-?\d\.\d+(?:E[+-]\d+|[+-]\d{3})"
    text = Path(path).read_text().split(f"*BLOCK: {block}")[1].split("*END")[0]
    parts = re.split(rf"Band:\s+(\d+), {second}:\s+(\d+), k-terms:\s+(\d+)", text)[1:]
    return {tuple(map(int, key)): np.array([spectral._parse_fortran_float(x) for x in re.findall(number, table)])
            for *key, table in zip(*[iter(parts)] * 4)}


def axes_of(path, block):
    """Numbers between the header of a table of a .sf_k file and its first band: the points of pressure, temperature and gas fraction."""
    return [spectral._parse_fortran_float(x) for x in Path(path).read_text().split(f"*BLOCK: {block}")[1].split("Band:")[0].split() if "." in x[1:-1]]


def band_transmission(nu, kabs, temperature, amount):
    """Planck-weighted transmission of a band: nu [m-1], temperature [K], amount [kg m-2] for lines, [kg2 m-5] for a pair."""
    planck = nu**3 / np.expm1(phys.h_planck * phys.c_light / phys.k_B * nu / temperature)
    return np.average(np.exp(-kabs * amount), weights=planck)


def test_right_file_is_accepted(small_grid):
    make.check_file(cross_sections(small_grid, "SO2"), "SO2")


@pytest.mark.parametrize(("change", "message"), [
    ({"pressures": [0.01, 1.0, 90.0]}, "pressures"),
    ({"temperatures": [*TEMPERATURES[:-1], 1900.0]}, "temperatures"),
    ({"pressures": [0.01, 1.0]}, "pressures"),
    ({"numax": 2400.0}, "wavenumbers"),
])
def test_file_of_another_grid_is_refused(small_grid, change, message):
    with pytest.raises(ValueError, match=message):
        make.check_file(cross_sections(small_grid, "SO2", **change), "SO2")


def test_file_of_another_gas_or_source_is_refused(small_grid):
    path = cross_sections(small_grid, "SO2")
    with pytest.raises(ValueError, match="CO2"):
        make.check_file(path, "CO2")
    with Dataset(path, "a") as ds:
        ds.title = "LBL absorption cross-sections for SO2 from dace"  # as written by netcdf.py
    with pytest.raises(ValueError, match="dace"):
        make.check_file(path, "SO2")


@pytest.mark.parametrize("lists", ["ExoMol-MM", "HITEMP2020"])
def test_methane_needs_both_lists(lists, small_grid):
    """The sums of 1 list lie next to the joined ones, under a similar name."""
    make.check_file(cross_sections(small_grid, "CH4"), "CH4")
    with pytest.raises(ValueError, match=f"{lists}.*ExoMol-MM\\+HITEMP2020"):
        make.check_file(cross_sections(small_grid, "CH4", lists=lists), "CH4")


@pytest.mark.parametrize("fractions", [None, (0.0, 0.5, 1.0), (1.0, 0.1, 0.0), (0.0, 1.0), (0.0, 0.1000004, 1.0)])
def test_water_needs_its_gas_fractions(fractions, small_grid, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(wings, "GAS_FRACTIONS", {} if fractions is None else {"H2O": fractions})
        path = cross_sections(small_grid, "H2O")
    with pytest.raises(ValueError, match="fractions"):
        make.check_file(path, "H2O")


@pytest.mark.parametrize(("name", "message"), [("p_calc", "pressures"), ("t_calc", "temperatures"), ("nu", "wavenumbers")])
def test_missing_value_on_an_axis_is_refused(name, message, small_grid):
    path = cross_sections(small_grid, "SO2")
    with Dataset(path, "a") as ds:
        ds[name][2] = np.ma.masked
    with pytest.raises(ValueError, match=message):
        make.check_file(path, "SO2")


@pytest.mark.parametrize(("name", "message"), [("p_calc", "pressures"), ("t_calc", "temperatures"), ("nu", "wavenumbers")])
def test_packed_axis_is_refused(name, message, small_grid):
    """Ccorr_k reads the stored numbers and does not apply the scale factor of netCDF."""
    path = cross_sections(small_grid, "SO2")
    with Dataset(path, "a") as ds:
        ds[name].scale_factor = 2.0
        ds[name][:] = ds[name][:] / 2
    with pytest.raises(ValueError, match=message):
        make.check_file(path, "SO2")


def test_step_of_the_wavenumbers_is_checked(small_grid):
    path = cross_sections(small_grid, "SO2")
    with Dataset(path, "a") as ds:
        ds["nu"].step = 17.0  # Ccorr_k integrates with this number
    with pytest.raises(ValueError, match="wavenumbers"):
        make.check_file(path, "SO2")


def test_gas_that_is_named_twice_is_refused(small_grid):
    with pytest.raises(ValueError, match="twice"):
        make.main("t", 4, ["CO2", "CO2"], jobs=1)


def test_release_program_reads_the_settings_from_the_log(tmp_path, caplog):
    caplog.set_level("INFO")
    make.log_settings("Test", 64, ["H2O", "O3", "CH4"])
    others = ["line absorption: H2O O3 CH4"]  # from spectral.assemble
    path = tmp_path / "Test_Tmake_spectralfile_20260101T000000.log"
    path.write_text("\n".join([*caplog.messages, *others]))
    info = Tupload_zenodo.parse_log(path)
    assert info.gases == [("H2O", "ExoMol-POKAZATEL", "1.00e+06"), ("O3", "HITRAN", "1.00e+06"),
                          ("CH4", "ExoMol-MM+HITEMP2020", "1.00e+06")]
    assert (info.alias, info.nband, info.n_gases, info.method, info.n_tp) == ("Test", 64, 3, 3, 18 * 57)
    assert (info.numin, info.numax, info.dnu, info.masspath) == ("10.000", "50000.000", "0.025", "1.00e+06")
    assert info.uv is False and info.drops_param is True
    assert (info.socrates_version, info.git_hash, info.tools_version) == (utils.socratesver(), utils.git_hash(), utils.__version__)


def test_release_program_knows_a_gas_without_lines(tmp_path, caplog):
    """Helium absorbs only with a partner; the description of the release names no lines for it."""
    caplog.set_level("INFO")
    make.log_settings("Test", 64, ["H2", "He"])
    path = tmp_path / "Test_Tmake_spectralfile_20260101T000000.log"
    path.write_text("\n".join([*caplog.messages, "line absorption: H2", "CIA: H2-H2 H2-He"]))
    info = Tupload_zenodo.parse_log(path)
    assert info.with_lines == [("H2", "ExoMol-RACPPK", "1.00e+06")]
    files = [Tupload_zenodo.LocalFile(name=name, path=tmp_path / name) for name in ("Test.sf", "Test.sf_k")]
    block0 = {"nband": 64, "absorbers": ["H2", "He"], "continua": ["H2-H2", "H2-He"]}
    item = Tupload_zenodo.Item("Test", 64, tmp_path, log=info, files=files, block0=block0)
    text = Tupload_zenodo.describe_html(item, "A, B")
    for part in ("fitted to ExoMol-RACPPK opacities", "Line absorbers: H2.", "Absorbers without lines: He."):
        assert part in text
    assert "none" not in text


@pytest.mark.parametrize("messages", [
    # Pairs that are fitted at the same time
    ["Calculating k-coefficients for 'H2O-H2O' CIA", "Calculating k-coefficients for 'H2-H2' CIA",
     "Using MT_CKD for 'H2O-H2O' in bands [1, 4]", "Using HITRAN CIA database for 'H2-H2'"],
    # A pair without a band, in the middle of another one
    ["Using MT_CKD for 'H2O-H2O' in bands [1, 4]", "Calculating k-coefficients for 'H2-H2' CIA", "Using HITRAN CIA database for 'H2-H2'",
     "No bands lie within the MT_CKD domain; skipping H2O-H2O continuum"],
    # Logs of version 1.1.0
    ["Calculating k-coefficients for 'H2O-H2O' CIA", "MT_CKD table covers 0 to 20000 cm-1", "Using MT_CKD with band limits: [1, 4]",
     "Calculating k-coefficients for 'H2-H2' CIA", "Using HITRAN CIA database"],
])
def test_release_program_reads_the_source_of_each_pair(messages, tmp_path, caplog):
    caplog.set_level("INFO")
    make.log_settings("Test", 64, ["H2O", "H2"])
    path = tmp_path / "Test_Tmake_spectralfile_20260101T000000.log"
    path.write_text("\n".join([*caplog.messages, "line absorption: H2O H2", *messages]))
    assert Tupload_zenodo.parse_log(path).continuum_sources == {"H2O-H2O": "MT_CKD", "H2-H2": "HITRAN CIA"}


def test_path_that_the_fortran_programs_cut_is_refused(small_grid):
    """corr_k and prep_spec keep 132 characters of a path, so a longer one is refused before the first fit."""
    alias = "t" * (132 - len(utils.dirs["output"] + "/_CO2-CO2_cia.sf_k.nc"))
    with pytest.raises(FileNotFoundError):  # 132 characters: the next check
        make.main(alias, 4, ["CO2"], jobs=1)
    with pytest.raises(Exception) as caught:
        make.main(alias + "t", 4, ["CO2"], jobs=1)
    assert "has 133" in str(caught.value)


@pytest.mark.parametrize("gases", [["He"], ["CO", "He"]])
def test_helium_without_a_partner_is_refused(gases, small_grid):
    """It has no lines, so without a pair it would stand in the file and absorb nothing."""
    with pytest.raises(ValueError, match="He has no lines and no pair"):
        make.main("t", 4, gases, jobs=1)


def test_missing_file_is_named(small_grid):
    with pytest.raises(FileNotFoundError, match="t_CO2.nc"):
        make.main("t", 4, ["CO2"], jobs=1)


@pytest.mark.parametrize("nband", [32, 64, 128, 256, 2048])
def test_gases_and_axes_are_those_of_the_proudspire_files(nband):
    """Gases in this order, pairs of gases, pressures, temperatures and the edges of all bands."""
    assert list(make.GASES) == PROUDSPIRE["gases"]
    pairs = [spectral.get_cia_pair(*pair) for pair in combinations_with_replacement(make.GASES, 2)]
    assert {"-".join(pair) for pair in pairs if pair} == set(PROUDSPIRE["pairs"])
    np.testing.assert_allclose(np.array(make.PRESSURES) * 1e5, PROUDSPIRE["pressures"], rtol=1e-6)
    np.testing.assert_allclose(make.TEMPERATURES, PROUDSPIRE["temperatures"], rtol=1e-6)
    edges = np.sort(0.01 / spectral.best_bands(make.wavenumbers(), make.BAND_METHOD, nband))  # cm-1 -> m
    np.testing.assert_allclose(edges, PROUDSPIRE[f"edges {nband}"], rtol=1e-9)  # the files hold 10 digits


@pytest.fixture
def usual_stack(short_path, monkeypatch):
    """Output folder, and a stack of 8 MB for the programs, the usual limit; macOS allows at most 64 MB."""
    for name in ("prep_spec", "corr_k"):
        tool = short_path / name
        tool.write_text(f'#!/bin/bash\nulimit -S -s 8176\nexec {shutil.which(name)} "$@"\n')
        tool.chmod(0o755)
    monkeypatch.setenv("PATH", f"{short_path}:{os.environ['PATH']}")
    monkeypatch.setitem(utils.dirs, "output", str(short_path))
    return short_path


@needs_socrates
def test_skeleton_of_the_largest_file(usual_stack):
    spectral.create_skeleton("t", np.ones(2), np.array([200.0, 300.0]), list(make.GASES), spectral.best_bands(make.wavenumbers(), make.BAND_METHOD, 2048))
    np.testing.assert_allclose(spectral.read_band_edges(usual_stack / "t_skel.sf"), PROUDSPIRE["edges 2048"], rtol=1e-9)


@needs_socrates
def test_bands_that_leave_out_others(usual_stack):
    """2048 bands of which the last leaves out bands 5 and 7, as block 14 of the file must list."""
    nband = 2048
    path = spectral.create_skeleton("t", np.ones(2), np.array([200.0, 300.0]), ["CO"], np.linspace(100, 50000, nband + 1), dry=True)
    script = usual_stack / "t_make_skel.sh"
    assert script.read_text().count("\nn \n") == 1
    script.write_text(script.read_text().replace("\nn \n", "\ny\n" + "0\n" * (nband - 1) + "5 7\n"))
    subprocess.run(["bash", str(script)], check=True, capture_output=True, timeout=30)
    block = Path(path).read_text().split("*BLOCK: TYPE =   14")[1].split("*END")[0]
    rows = [[int(word) for word in line.split()] for line in block.splitlines() if re.fullmatch(r"[\d ]*\d[\d ]*", line)]
    assert rows == [[band, 0] for band in range(1, nband)] + [[nband, 2], [5, 7]]


@needs_socrates
def test_fit_on_all_pressures_and_temperatures(usual_stack):
    pressures, temperatures = np.repeat(make.PRESSURES, len(make.TEMPERATURES)), np.tile(make.TEMPERATURES, len(make.PRESSURES))
    nu = np.arange(400, 4401) * 0.025  # cm-1
    spectral.create_skeleton("t", pressures, temperatures, ["CO"], np.geomspace(10, 110, 17))
    with netcdf.create_ncdf(str(usual_stack / "t_CO.nc"), "test", pressures, temperatures, nu * 100) as ds:
        ds["kabs"][:] = 1e-3
    path = spectral.calc_kcoeff_lbl("t", "CO", str(usual_stack / "t_CO.nc"), maxpath=make.MAXPATH_LINES)
    with Dataset(path + ".nc") as ds:
        assert ds["kopt"].shape[:2] == (16, len(pressures))
        np.testing.assert_allclose(ds["kopt"][..., 0], 1e-3, rtol=1e-5)


@needs_socrates
@pytest.mark.parametrize("start", [11000, 47000])
def test_cold_gas_at_short_wavelengths(start, short_path, monkeypatch):
    """Planck-weighted mean of k, also where exp(-hc nu/kT) is too small for double precision: above 12,309 cm-1 at 25 K, 49,236 at 100 K."""
    monkeypatch.setitem(utils.dirs, "output", str(short_path))
    pressures, temperatures = np.repeat([0.01, 1.0], 5), np.tile([25.0, 50.0, 100.0, 300.0, 1000.0], 2)
    edges = start + np.arange(4) * 1000.0  # cm-1
    nu = np.arange(10 * start - 1000, 10 * start + 31000) * 10.0  # m-1
    kabs = 1e-3 * (1 + 1e-7 * (nu - 100 * start))  # rises by 1 % in each band: 1 k-term
    spectral.create_skeleton("t", pressures, temperatures, ["CO"], edges)
    with netcdf.create_ncdf(str(short_path / "t_CO.nc"), "test", pressures, temperatures, nu) as ds:
        ds["kabs"][:] = kabs
    path = spectral.calc_kcoeff_lbl("t", "CO", str(short_path / "t_CO.nc"), maxpath=make.MAXPATH_LINES)
    with Dataset(path + ".nc") as ds:
        got = ds["kopt"][:].filled(np.nan)
    assert got.shape[:2] == (3, 10) and not np.any(got[..., 1:])
    for band, low in enumerate(100 * edges[-2::-1]):  # from short to long wavelengths
        inside = (nu > low) & (nu < low + 1e5)
        for j, temperature in enumerate(temperatures):
            x = phys.h_planck * phys.c_light / phys.k_B * nu[inside] / temperature
            want = np.average(kabs[inside], weights=nu[inside] ** 3 * np.exp(x[0] - x))
            assert got[band, j, 0] == pytest.approx(want, rel=5e-5, abs=0), (low, temperature)  # equal weights: 5e-3 more at 25 K


@needs_socrates
def test_complete_chain(small_grid):
    """Axes of the tables, and the transmission of each band for lines and for the steam continuum, with half its weight at 450 K."""
    for gas in ("H2O", "SO2"):
        cross_sections(small_grid, gas)
    for name in ("H2O_lbl", "SO2_lbl", "H2O-H2O_cia"):  # of an earlier run
        (small_grid / f"t_{name}.sf_k.nc").write_text("old")
    nband = 5  # the last band has the longest wavelengths
    path = make.main("t", nband, ["H2O", "SO2"], jobs=2)
    assert "NaN" not in Path(path + "_k").read_text()
    edges = np.array(spectral.read_band_edges(path))
    np.testing.assert_allclose(0.01 / edges[[0, -2, -1]], [2500, 250, 10], rtol=3e-3)  # cm-1

    weights, tables = weights_of(path, 5), tables_of(path + "_k", "k-table", "gas")
    assert sorted(key[:2] for key in tables) == [(band, gas) for band in range(1, nband + 1) for gas in (1, 2)]
    points = [x for p in PRESSURES for x in (p * 1e5, *TEMPERATURES)]
    np.testing.assert_allclose(axes_of(path + "_k", "k-table"), [*points, 0.0, 0.1, 1.0])
    for (band, gas, terms), table in tables.items():
        name = ["H2O", "SO2"][gas - 1]
        fractions = len(wings.GAS_FRACTIONS.get(name, [1]))
        table = table.reshape(terms, fractions, len(PRESSURES), len(TEMPERATURES))
        with Dataset(small_grid / f"t_{name}.nc") as ds:
            nu = ds["nu"][:].data
            inside = (nu >= 1 / edges[band]) & (nu <= 1 / edges[band - 1])
            kabs = ds["kabs"][:].data[..., inside].reshape(fractions, len(PRESSURES), len(TEMPERATURES), -1)
        for f, i, j in np.ndindex(table.shape[1:]):
            if TEMPERATURES[j] < 100:  # the thermal radiation then covers only the start of these wide bands
                continue
            k = kabs[f, i, j]
            for amount in (0.1 / k.mean(), 1 / k.mean(), 10 / k.mean()):
                want = band_transmission(nu[inside], k, TEMPERATURES[j], amount)
                got = np.dot(weights[band, gas], np.exp(-table[:, f, i, j] * amount))
                # Cold gas and the last band have a coarse fit; the table of another gas fraction would be off by more than 0.19
                assert got == pytest.approx(want, abs=0.16 if TEMPERATURES[j] == 100 else 0.1 if band == nband else 0.06), (name, band, f, i, j)

    weights, tables = weights_of(path, 19), tables_of(path + "_k", "continuum k-table", "continuum")
    assert [key[:2] for key in tables] == [(band, 1) for band in range(1, nband + 1)]
    temperatures = TEMPERATURES[1:]  # MT_CKD gives no k-terms at 25 K
    np.testing.assert_allclose(axes_of(path + "_k", "continuum k-table"), temperatures)
    for (band, _, terms), table in tables.items():
        table = table.reshape(terms, len(temperatures))
        with Dataset(small_grid / "t_continuum.nc") as ds:
            nu = ds["nu"][:].data
            inside = (nu >= 1 / edges[band]) & (nu <= 1 / edges[band - 1])
            kabs = ds["kabs"][:].data[:, inside]
        assert np.all(kabs[:2] > 0) and not np.any(kabs[2:]) and not np.any(table[:, 2:])
        for j in range(2):
            # The k-terms follow the order of the lines, so this holds for thin gas only; half or twice the continuum is off by 0.18
            want = band_transmission(nu[inside], kabs[j], temperatures[j], 1 / kabs[j].mean())
            got = np.dot(weights[band, 1], np.exp(-table[:, j] / kabs[j].mean()))
            assert got == pytest.approx(want, abs=0.1 if band == nband else 0.07), (band, j)
