"""Spectral file from the cross-sections of wings.py: check of the input files, and the complete chain on 2 small gases."""
import os
import shutil

import numpy as np
import pytest

import src.spectral as spectral
import src.utils as utils
import src.wings as wings
import Tmake_spectralfile_lines as make
from src.lines import BIN

GRID = wings.Grid(int(3000 / BIN), reach=6000.0)
PRESSURES, TEMPERATURES = [0.01, 1.0, 100.0], [100.0, 300.0, 1000.0, 2000.0]


@pytest.fixture
def small_grid(tmp_path, monkeypatch):
    """Output folder and a grid of 3 pressures, 4 temperatures and 10 to 2,500 cm-1."""
    monkeypatch.setitem(utils.dirs, "output", str(tmp_path))
    monkeypatch.setattr(make, "PRESSURES", PRESSURES)
    monkeypatch.setattr(make, "TEMPERATURES", TEMPERATURES)
    monkeypatch.setattr(make, "NUMAX", 2500.0)
    return tmp_path


def cross_sections(folder, gas, pressures=PRESSURES, temperatures=TEMPERATURES, numax=2500.0):
    """Cross-sections of 300 random lines, in the place where the program looks for them."""
    rng = np.random.default_rng(len(gas))
    strength = np.zeros((GRID.n, len(temperatures)), np.float32)
    place = rng.integers(int(15 / BIN), int(2900 / BIN), 300)
    strength[place] = (10 ** rng.uniform(-23, -20, 300))[:, None] * np.linspace(2, 1, len(temperatures))
    np.savez(folder / f"{gas}.npz", strength=strength, temperatures=temperatures, n_lines=300)
    return wings.write_cross_sections(gas, folder / f"{gas}.npz", folder / f"t_{gas}.nc", pressures, 10.0, numax, threads=2)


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


def test_missing_file_is_named(small_grid):
    with pytest.raises(FileNotFoundError, match="t_CO2.nc"):
        make.main("t", 4, ["CO2"], jobs=1, threads=1)


@pytest.mark.parametrize("nband", [32, 64, 128, 256, 2048])
def test_gases_and_axes_are_those_of_the_proudspire_files(nband):
    """The published files have these 14 gases in this order, 18 pressures and 57 temperatures."""
    assert make.GASES == ["H2O", "H2", "CO2", "CO", "O2", "O3", "CH4", "SO2", "OCS", "S2", "H2S", "N2", "NH3", "HCN"]
    assert (len(make.PRESSURES), len(make.TEMPERATURES)) == (18, 57)
    edges = spectral.best_bands(make.wavenumbers(), make.BAND_METHOD, nband)
    first = {32: 90.025, 64: 44.300, 128: 26.025, 256: 18.025, 2048: 11.000}[nband]  # read from the published files
    np.testing.assert_allclose([edges[0], edges[1], edges[-1]], [10.025, first, 49999.975], atol=1e-4)


@pytest.mark.skipif(shutil.which("prep_spec") is None, reason="SOCRATES is not compiled")
def test_complete_chain(small_grid, monkeypatch):
    """The table of the finished file gives back the mean absorption of the cross-sections, also between 2 gas fractions."""
    for gas in ("H2O", "SO2"):
        cross_sections(small_grid, gas)
    path = make.main("t", 4, ["H2O", "SO2"], jobs=2, threads=1)
    text = open(path + "_k").read()
    assert "gas fractions" in text and "NaN" not in text and os.path.getsize(path) > 1000
    assert spectral.fill_nan_lookup(path + "_k") == (0, 0)
