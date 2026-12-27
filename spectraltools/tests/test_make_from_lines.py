"""Spectral file from the cross-sections of wings.py: check of the input files, and the complete chain on 2 small gases."""
import json
import re
import shutil
from itertools import combinations_with_replacement
from pathlib import Path

import numpy as np
import pytest
from netCDF4 import Dataset

import src.phys as phys
import src.spectral as spectral
import src.utils as utils
import src.wings as wings
import Tmake_spectralfile_lines as make
import Tupload_zenodo
from src.lines import BIN

PROUDSPIRE = json.loads((Path(__file__).parent / "data" / "proudspire_axes.json").read_text())
PRESSURES, TEMPERATURES = [0.01, 1.0, 100.0], [100.0, 300.0, 1000.0, 2000.0]


@pytest.fixture
def small_grid(short_path, monkeypatch):
    """Output folder and a grid of 3 pressures, 4 temperatures and 10 to 2,500 cm-1."""
    monkeypatch.setitem(utils.dirs, "output", str(short_path))
    monkeypatch.setattr(make, "PRESSURES", PRESSURES)
    monkeypatch.setattr(make, "TEMPERATURES", TEMPERATURES)
    monkeypatch.setattr(make, "NUMAX", 2500.0)
    return short_path


def cross_sections(folder, gas, pressures=PRESSURES, temperatures=TEMPERATURES, numax=2500.0):
    """Cross-sections of 300 random lines, in the place where the program looks for them."""
    rng = np.random.default_rng(len(gas))
    strength = np.zeros((int(3000 / BIN), len(temperatures)), np.float32)
    place = rng.integers(int(15 / BIN), int(2900 / BIN), 300)
    strength[place] = (10 ** rng.uniform(-23, -20, 300))[:, None] * np.linspace(2, 1, len(temperatures))
    np.savez(folder / f"{gas}.npz", strength=strength, temperatures=temperatures, n_lines=300, gas=gas)
    return wings.write_cross_sections(gas, folder / f"{gas}.npz", folder / f"t_{gas}.nc", pressures, 10.0, numax, threads=2)


def weights_of(path):
    """Weights of the k-terms from block 5 of a spectral file: (band, gas) -> array."""
    rows = [line.split() for line in Path(path).read_text().split("*BLOCK: TYPE =    5")[1].split("*END")[0].splitlines()]
    out, key = {}, None
    for row in rows:
        if len(row) == 5 and all(x.isdigit() for x in row):
            key = int(row[0]), int(row[1])
            out[key] = []
        elif key and len(row) == 2 and "E" in row[1]:  # value at the reference point, weight
            out[key].append(float(row[1]))
    return out


def test_right_file_is_accepted(small_grid):
    make.check_file(cross_sections(small_grid, "SO2"), "SO2")


@pytest.mark.parametrize(("change", "message"), [
    ({"pressures": [0.01, 1.0, 90.0]}, "pressures"),
    ({"temperatures": [100.0, 300.0, 1000.0, 1900.0]}, "temperatures"),
    ({"pressures": [0.01, 1.0]}, "pressures"),
    ({"numax": 2400.0}, "wavenumbers"),
])
def test_file_of_another_grid_is_refused(small_grid, change, message):
    with pytest.raises(ValueError, match=message):
        make.check_file(cross_sections(small_grid, "SO2", **change), "SO2")


def test_file_of_another_gas_is_refused(small_grid):
    with pytest.raises(ValueError, match="CO2"):
        make.check_file(cross_sections(small_grid, "SO2"), "CO2")


@pytest.mark.parametrize("fractions", [None, (0.0, 0.5, 1.0), (1.0, 0.1, 0.0), (0.0, 1.0)])
def test_water_needs_its_gas_fractions(fractions, small_grid, monkeypatch):
    monkeypatch.setattr(wings, "GAS_FRACTIONS", {} if fractions is None else {"H2O": fractions})
    path = cross_sections(small_grid, "H2O")
    monkeypatch.undo()
    monkeypatch.setattr(make, "PRESSURES", PRESSURES)
    monkeypatch.setattr(make, "TEMPERATURES", TEMPERATURES)
    monkeypatch.setattr(make, "NUMAX", 2500.0)
    with pytest.raises(ValueError, match="fractions"):
        make.check_file(path, "H2O")


def test_step_of_the_wavenumbers_is_checked(small_grid):
    path = cross_sections(small_grid, "SO2")
    with Dataset(path, "a") as ds:
        ds["nu"].step = 17.0  # Ccorr_k integrates with this number
    with pytest.raises(ValueError, match="wavenumbers"):
        make.check_file(path, "SO2")


def test_gas_that_is_named_twice_is_refused(small_grid):
    with pytest.raises(ValueError, match="twice"):
        make.main("t", 4, ["CO2", "CO2"], jobs=1, threads=1)


def test_release_program_reads_the_settings_from_the_log(tmp_path, caplog):
    caplog.set_level("INFO")
    make.log_settings("Test", 64, ["H2O", "O3"])
    others = ["SOCRATES version: 2606", "SOCRATES git hash: abc", "line absorption: H2O O3"]  # from other functions
    path = tmp_path / "Test_Tmake_spectralfile_20260101T000000.log"
    path.write_text("\n".join([*caplog.messages, *others]))
    info = Tupload_zenodo.parse_log(path)
    assert info.gases == [("H2O", "ExoMol-POKAZATEL", "1.00e+06"), ("O3", "HITRAN", "1.00e+06")]
    assert (info.alias, info.nband, info.n_gases, info.method, info.n_tp) == ("Test", 64, 2, 3, 18 * 57)
    assert (info.numin, info.numax, info.dnu, info.masspath) == ("10.000", "50000.000", "0.025", "1.00e+03")
    assert info.uv is False and info.drops_param is True


def test_missing_file_is_named(small_grid):
    with pytest.raises(FileNotFoundError, match="t_CO2.nc"):
        make.main("t", 4, ["CO2"], jobs=1, threads=1)


@pytest.mark.parametrize("nband", [32, 64, 128, 256, 2048])
def test_gases_and_axes_are_those_of_the_proudspire_files(nband):
    """Gases in this order, pairs of gases, pressures, temperatures and the edges of all bands."""
    assert make.GASES == PROUDSPIRE["gases"]
    pairs = [spectral.get_cia_pair(*pair) for pair in combinations_with_replacement(make.GASES, 2)]
    assert {"-".join(pair) for pair in pairs if pair} == set(PROUDSPIRE["pairs"])
    np.testing.assert_allclose(np.array(make.PRESSURES) * 1e5, PROUDSPIRE["pressures"], rtol=1e-6)
    np.testing.assert_allclose(make.TEMPERATURES, PROUDSPIRE["temperatures"], rtol=1e-6)
    edges = np.sort(0.01 / spectral.best_bands(make.wavenumbers(), make.BAND_METHOD, nband))  # cm-1 -> m
    np.testing.assert_allclose(edges[::16 if nband == 2048 else 1], PROUDSPIRE[f"edges {nband}"], rtol=2e-6)


@pytest.mark.skipif(shutil.which("prep_spec") is None, reason="SOCRATES is not compiled")
def test_complete_chain(small_grid):
    """The finished file gives back the transmission of each band, for each gas, pressure, temperature and gas fraction."""
    for gas in ("H2O", "SO2"):
        cross_sections(small_grid, gas)
    path = make.main("t", 4, ["H2O", "SO2"], jobs=2, threads=1)
    edges, weights = np.array(spectral.read_band_edges(path)), weights_of(path)
    number = r"-?\d\.\d+(?:E[+-]\d+|[+-]\d{3})"
    tables = re.split(r"Band:\s+(\d+), gas:\s+(\d+), k-terms:\s+(\d+)", Path(path + "_k").read_text().split("*END")[0])
    assert "NaN" not in tables[0] and len(tables) == 1 + 4 * 8  # 4 bands for each of 2 gases
    for band, gas, terms, text in zip(*[iter(tables[1:])] * 4):
        name, band, terms = ["H2O", "SO2"][int(gas) - 1], int(band), int(terms)
        table = np.array([float(re.sub(r"(\d)([+-]\d{3})$", r"\1E\2", x)) for x in re.findall(number, text)])
        fractions = len(wings.GAS_FRACTIONS.get(name, [1]))
        table = table.reshape(terms, fractions, len(PRESSURES), len(TEMPERATURES))
        with Dataset(small_grid / f"t_{name}.nc") as ds:
            nu = ds["nu"][:].data
            inside = (nu >= 1 / edges[band]) & (nu <= 1 / edges[band - 1])
            kabs = ds["kabs"][:].data[..., inside].reshape(fractions, len(PRESSURES), len(TEMPERATURES), -1)
        for f, i, j in np.ndindex(table.shape[1:]):
            planck = nu[inside] ** 3 / np.expm1(100 * phys.h_planck * phys.c_light / phys.k_B * nu[inside] / 100 / TEMPERATURES[j])
            k = kabs[f, i, j]
            for path_length in (0.1 / k.mean(), 1 / k.mean(), 10 / k.mean()):
                want = np.average(np.exp(-k * path_length), weights=planck)
                got = np.dot(weights[band, int(gas)], np.exp(-table[:, f, i, j] * path_length))
                # 4 wide bands of cold gas have a coarse fit; the table of another gas fraction would be off by more than 0.3
                assert got == pytest.approx(want, abs=0.06 if TEMPERATURES[j] >= 300 else 0.16), (name, band, f, i, j)
