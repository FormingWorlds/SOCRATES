"""Edges of the bands for each way to choose them, and inputs that the programs refuse."""
import numpy as np
import pytest

import src.spectral as spectral
import src.utils as utils

STEP, LONG, SHORT = 0.5, 250.0, 25000.0  # [cm-1]; 40 and 0.4 micrometres
NU = np.arange(9.5, 50000.6, STEP)       # its first and last points are no edges: 10 to 50,000 cm-1
NEAREST = {"rtol": 0, "atol": STEP / 2 * 1.001}  # of an edge [cm-1]: the nearest point of the grid, and 0.1 % for round-off


def edges(method, nband, nu=NU):
    """Edges [cm-1]; each one is a point of the grid."""
    out = spectral.best_bands(nu, method, nband)
    assert len(out) == nband + 1 and np.all(np.isin(out, nu)) and (out[0], out[-1]) == (nu[1], nu[-2])
    return out


def test_equal_steps():
    np.testing.assert_allclose(edges(0, 40), np.linspace(10, 50000, 41), **NEAREST)


@pytest.mark.parametrize(("method", "first"), [(1, 10.0), (3, LONG), (3, 300.0)])  # method 3 has linear bands only below 250 cm-1
def test_equal_ratios(method, first):
    out = edges(method, 40, np.arange(first - STEP, 50000.6, STEP))
    np.testing.assert_allclose(out, first * (50000 / first) ** (np.arange(41) / 40), **NEAREST)


@pytest.mark.parametrize(("method", "nband"), [(2, 40), (3, 2), (4, 2)])  # 2 bands of methods 3 and 4 are those of method 2
def test_one_band_at_long_wavelengths(method, nband):
    out = edges(method, nband)
    np.testing.assert_allclose(out[1:], np.linspace(LONG, 50000, nband), **NEAREST)


@pytest.mark.parametrize(("nband", "low"), [(3, 1), (7, 1), (8, 1), (16, 2), (40, 4)])
def test_linear_and_logarithmic_bands(nband, low):
    """12 % of the edges, but at least 1, are below 250 cm-1 with equal steps; the others have equal ratios."""
    want = [*np.linspace(10, LONG, low + 1)[:-1], *np.geomspace(LONG, 50000, nband + 1 - low)]
    np.testing.assert_allclose(edges(3, nband), want, **NEAREST)


def test_three_regions():
    """12 % of 101 edges are below 250 cm-1 with equal steps, 7 % at 25,000 cm-1 or more; the 2 other regions have equal ratios."""
    out = edges(4, 100)
    low, middle, high = out[out <= LONG], out[(out >= LONG) & (out <= SHORT)], out[out >= SHORT]
    assert (len(low), len(middle), len(high)) == (13, 83, 7)
    np.testing.assert_allclose(np.diff(low), 20, atol=STEP)
    np.testing.assert_allclose(middle, LONG * 100 ** (np.arange(83) / 82), **NEAREST)
    np.testing.assert_allclose(high, SHORT * 2 ** (np.arange(7) / 6), **NEAREST)


@pytest.mark.parametrize(("nu", "method", "nband", "message"), [
    (NU[:1], 3, 10, "too short"), (NU[::-1], 3, 10, "not strictly ascending"), (NU, 3, 1, "at least two"), (NU[:11], 0, 10, "Too many"),
    (NU, 7, 10, "Invalid band selection"), (NU[NU < 201], 3, 5, "not complete"), (NU[NU < 251], 3, 5, "not complete")])
def test_bands_that_are_impossible(nu, method, nband, message):
    with pytest.raises(Exception, match=message):
        spectral.best_bands(nu, method, nband)


@pytest.mark.parametrize(("temperatures", "gases", "band_edges", "message"), [
    ([300.0], ["CO2"], [100.0, 90.0, 200.0], "strictly ascending"), ([300.0], ["CO2", "XY"], [10.0, 100.0], "XY is not supported"),
    ([25.0, 40.0], ["H2O"], [10.0, 100.0], "No CIA temperatures at or above 50")])
def test_skeleton_that_is_impossible(temperatures, gases, band_edges, message, tmp_path, monkeypatch):
    monkeypatch.setitem(utils.dirs, "output", str(tmp_path))
    with pytest.raises(Exception, match=message):
        spectral.create_skeleton("a", np.ones(len(temperatures)), np.array(temperatures), gases, band_edges, dry=True)
    assert not (tmp_path / "a_make_skel.sh").exists()


@pytest.mark.parametrize(("text", "value"), [("1.250000000-105", 1.25e-105), ("-3.5+100", -3.5e100), ("2.5E-03", 2.5e-3), ("-4.0", -4.0)])
def test_exponent_of_3_digits(text, value):
    """Fortran writes no E before an exponent of 3 digits."""
    assert spectral._parse_fortran_float(text) == pytest.approx(value, rel=1e-15, abs=0)
