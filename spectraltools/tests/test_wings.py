"""Shape of a line far from its centre, its width, and the cross-sections made from the line sums."""
import re
from pathlib import Path

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from netCDF4 import Dataset
from scipy.constants import N_A, c, k
from scipy.stats import norm

import src.netcdf as netcdf
import src.wings as wings
from src.lines import BIN, LISTS, source

ATM = 1.01325  # bar
GRID = wings.Grid(int(12000 / BIN), reach=12000.0)
PRESSURE = st.floats(-5, 4).map(lambda x: 10.0**x)
TEMPERATURE = st.floats(25, 5000)


def lorentz(offset, half_width):
    """Lorentz line at single points [cm]."""
    return half_width / np.pi / (offset**2 + half_width**2)


def at(shape, offset):
    """Value of a shape at a distance from the line, per cm-1; negative is the red side."""
    return shape[int(round(offset / BIN))] / BIN


# Values of the 3 published tables, by hand from the numbers in the papers
@pytest.mark.parametrize(("offset", "temperature", "nu", "want"), [
    # Chaverot et al. 2025, tables 1 to 3, CO2-CO2: 15 um band, B1 = 0.085 + 1.962 exp(-0.02 T) = 0.0898632
    (2.0, 300.0, 700.0, 1.0),
    (20.0, 300.0, 700.0, np.exp(-0.0898632 * 17)),
    (100.0, 300.0, 700.0, np.exp(-0.0898632 * 27 - 0.0185 * 70)),
    (400.0, 300.0, 700.0, np.exp(-0.0898632 * 27 - 0.0185 * 120 - 0.011 * 250)),
    # 4.3 um band, B1 = 0.055 - 0.11 exp(-0.008 T) = 0.0450210, B2 = 0.021 + 0.08 exp(-0.0095 T) = 0.0256276
    (400.0, 300.0, 2349.0, np.exp(-0.0450210 * 47 - 0.0256276 * 170 - 0.01 * 180)),
    (400.0, 300.0, 7000.0, np.exp(-0.0450210 * 47 - 0.0256276 * 170 - 0.01 * 180)),
    # 2.7 um band, B1 = 0.034 - 0.4 exp(-0.0162 T) = 0.0308998, B2 = 0.016 + 2174.3 exp(-0.057 T) = 0.0160814
    (400.0, 300.0, 3737.0, np.exp(-0.0308998 * 117 - 0.0160814 * 180 - 0.01 * 100)),
])
def test_chi_of_co2(offset, temperature, nu, want):
    got = wings.chi_co2(np.array([offset]), temperature, wings.co2_band(np.array([nu]))[0])
    np.testing.assert_allclose(got, want, rtol=2e-5)


def test_chi_of_co2_stays_inside_the_measured_temperatures():
    d = np.array([10.0, 100.0, 400.0])
    for band in range(3):
        np.testing.assert_array_equal(wings.chi_co2(d, 25.0, band), wings.chi_co2(d, 200.0, band))
        np.testing.assert_array_equal(wings.chi_co2(d, 5000.0, band), wings.chi_co2(d, 750.0, band))
        assert not np.allclose(wings.chi_co2(d, 740.0, band), wings.chi_co2(d, 210.0, band), rtol=1e-3)


@pytest.mark.parametrize(("offset", "want"), [
    # Brodbeck et al. 1994, table I, CO-CO: the red side starts at 15 cm-1, the blue side has 2 parts
    (-10.0, 1.0), (-100.0, 1.70 * np.exp(-3.53)), (5.0, 1.0),
    (15.0, 3.39 * np.exp(-0.122 * 15)), (100.0, 0.57 * np.exp(-3.31)),
])
def test_chi_of_co(offset, want):
    np.testing.assert_allclose(wings.chi_co(np.array([offset])), want, rtol=1e-12)


@pytest.mark.parametrize(("offset", "temperature", "want"), [
    # Tran et al. 2022, eq. 5, CH4 in CO2, y(T) = -5.3e-4 + 0.0194 exp(-0.0041 T): 0.00514049 at 300 K
    (10.0, 300.0, 1.0), (40.0, 300.0, np.exp(-0.0375 * 25)),
    (200.0, 300.0, np.exp(-0.0375 * 45 - 0.00514049 * 140)),
    (200.0, 25.0, np.exp(-0.0375 * 45 - 0.00801438 * 140)),   # held at 200 K
    (200.0, 5000.0, np.exp(-0.0375 * 45 - 0.00323321 * 140)),  # held at 400 K
])
def test_chi_of_ch4(offset, temperature, want):
    np.testing.assert_allclose(wings.chi_ch4(np.array([offset]), temperature), want, rtol=1e-5)


def test_half_width_follows_pressure_temperature_and_fraction():
    gas = wings.Gas(width=0.4, exponent=0.7, foreign_width=0.1, wing="exp", length=600.0, molar_mass=18.0)
    # 10 bar and 592 K: twice the reference temperature
    assert wings.half_width(gas, 10.0, 592.0, 1.0) == pytest.approx(0.4 * 10 / ATM * 0.5**0.7)
    assert wings.half_width(gas, 10.0, 592.0, 0.1) == pytest.approx((0.04 + 0.09) * 10 / ATM * 0.5**0.7)
    assert wings.half_width(gas, 10.0, 592.0, 0.0) == pytest.approx(0.1 * 10 / ATM * 0.5**0.7)


@pytest.mark.parametrize(("name", "width", "exponent"), [("O3", 0.076, 0.74), ("NH3", 0.090, 0.72), ("HCN", 0.107, 0.80)])
def test_trace_gases_have_the_width_in_air(name, width, exponent):
    """Means of HITRAN2016. The self widths of NH3 and HCN, 0.44 and 0.92 cm-1 atm-1, are 5 and 9 times larger."""
    got = [wings.half_width(wings.GASES[name], ATM, t, 1.0) for t in (296.0, 592.0)]
    assert got == pytest.approx([width, width * 0.5**exponent], rel=1e-6)


@pytest.mark.parametrize("name", sorted(set(wings.GASES) - {"O3"}))
@settings(max_examples=12, deadline=None)
@given(pressure=PRESSURE, temperature=TEMPERATURE)
def test_each_line_keeps_its_strength(name, pressure, temperature):
    if name == "H2O":
        temperature = max(temperature, 500.0)
    for shape in wings.line_shapes(name, wings.GASES[name], pressure, temperature, 1.0, GRID):
        assert shape.min() >= 0
        assert shape.sum() == pytest.approx(1.0, abs=1e-9)


@pytest.mark.parametrize("name", ["SO2", "CO"])
def test_far_wing_is_lorentz_times_chi(name):
    gas = wings.GASES[name]
    shape = wings.line_shapes(name, gas, 1.0, 1000.0, 1.0, GRID)[0]
    y = wings.half_width(gas, 1.0, 1000.0, 1.0)
    for d in (-300.0, -100.0, 100.0, 300.0):
        chi = np.exp(-abs(d) / 40) if name == "SO2" else wings.chi_co(np.array([d]))[0]
        assert at(shape, d) == pytest.approx(lorentz(d, y) * chi, rel=1e-3)


def test_far_wing_grows_with_the_square_of_the_density():
    """The wing of a line per molecule is proportional to the pressure, as 2 molecules must collide."""
    gas = wings.GASES["CO2"]
    low, high = (wings.line_shapes("CO2", gas, p, 700.0, 1.0, GRID)[1] for p in (1.0, 10.0))
    assert at(high, 300.0) / at(low, 300.0) == pytest.approx(10.0, rel=1e-3)


def test_cold_water_has_no_pedestal_and_no_far_wing():
    gas = wings.GASES["H2O"]
    y = wings.half_width(gas, 1.0, 300.0, 1.0)
    shape = wings.line_shapes("H2O", gas, 1.0, 300.0, 1.0, GRID)[0]
    assert np.all(shape[np.abs(GRID.offset) > 25.1] == 0)
    assert at(shape, 10.0) == pytest.approx(lorentz(10.0, y) - lorentz(25.0, y), rel=1e-3)
    assert at(shape, -24.0) == pytest.approx(lorentz(24.0, y) - lorentz(25.0, y), rel=2e-2)
    assert 0.9 < shape.sum() < 1


def test_ozone_line_ends_at_40():
    y = wings.half_width(wings.GASES["O3"], 1.0, 300.0, 1.0)
    shape = wings.line_shapes("O3", wings.GASES["O3"], 1.0, 300.0, 1.0, GRID)[0]
    assert shape.sum() == pytest.approx(2 / np.pi * np.arctan(40 / y), abs=1e-6)
    assert at(shape, 39.0) == pytest.approx(lorentz(39.0, y), rel=1e-3) and at(shape, 41.0) == 0


@pytest.mark.parametrize("fraction", [0.0, 0.1, 0.6, 1.0])
def test_cold_water_keeps_the_pedestal_of_other_gases(fraction):
    """The self continuum holds only the flat part from collisions between water molecules, and the file has no other one."""
    gas = wings.GASES["H2O"]
    y = wings.half_width(gas, 1.0, 300.0, fraction)
    y_self = 0.4 * fraction / ATM * (296 / 300) ** 0.7
    shape = wings.line_shapes("H2O", gas, 1.0, 300.0, fraction, GRID)[0]
    for d in (10.0, 24.9):
        assert at(shape, d) == pytest.approx(lorentz(d, y) - lorentz(25.0, y) * y_self / y, rel=2e-3)
    assert at(shape, 26.0) == 0


def test_water_changes_from_cold_to_hot_in_a_straight_line():
    gas = wings.GASES["H2O"]
    cold, middle, hot = (wings.water_weight(t) for t in (400.0, 450.0, 500.0))
    assert (cold, middle, hot) == (0.0, 0.5, 1.0)
    assert wings.water_weight(25.0) == 0 and wings.water_weight(5000.0) == 1
    y = wings.half_width(gas, 1.0, 450.0, 1.0)
    shape = wings.line_shapes("H2O", gas, 1.0, 450.0, 1.0, GRID)[0]
    assert at(shape, 100.0) == pytest.approx(0.5 * lorentz(100.0, y) * np.exp(-100 / 600), rel=2e-3)


def test_widened_lines_equal_their_direct_sum():
    """5 lines, one of them at 3 cm-1, so that its red wing goes through 0 cm-1 and comes back."""
    places = [(3.0, 1.0), (600.0, 0.1), (3750.0, 1.0), (9000.0, 1e-3), (11000.0, 1e-6)]
    strength = np.zeros(GRID.n)
    for nu, s in places:
        strength[int(nu / BIN)] += s
    gas = wings.Gas(width=0.1, exponent=0.7, wing="exp", length=100.0, molar_mass=1e9)  # no Doppler width
    for pressure in (1e-3, 1.0, 1000.0):
        shape = wings.line_shapes("X", gas, pressure, 296.0, 1.0, GRID)[0]
        got = wings.widen(wings.transform(strength, gas, 296.0, GRID), [shape], GRID)
        nu = GRID.nu[7::53]
        want = np.zeros_like(nu)
        for a, s in places:
            centre = (int(a / BIN) + 0.5) * BIN
            for side in (nu - centre, nu + centre):  # nu + centre: the part of the wing below 0 cm-1
                want += s * shape[np.rint(side / BIN).astype(int)]
        big = want > 1e-11 * got.max()
        assert big.sum() > 700 and wings.half_width(gas, pressure, 296.0, 1.0) == pytest.approx(0.1 * pressure / ATM)
        np.testing.assert_allclose(got[7::53][big], want[big], rtol=1e-3)
        assert got.sum() == pytest.approx(strength.sum(), rel=1e-6)


@pytest.mark.parametrize(("nu", "molar_mass", "temperature"), [(3000.0, 18.0, 1000.0), (11000.0, 2.0, 5000.0), (100.0, 64.0, 25.0)])
def test_doppler_step_keeps_strength_and_gives_the_width(nu, molar_mass, temperature):
    strength = np.zeros(GRID.n)
    strength[int(nu / BIN)] = 2.0
    got = wings.doppler(strength, temperature, molar_mass)
    assert got.sum() == pytest.approx(2.0, rel=1e-12) and got.min() >= 0
    centre = GRID.nu[int(nu / BIN)]
    spread = np.sqrt((got * (GRID.nu - centre) ** 2).sum() / 2.0)
    sigma = nu * np.sqrt(8.314462618 * temperature / (molar_mass * 1e-3)) / 2.99792458e8
    # A bin of finite width adds 1/12 of its square to the variance, as long as the line is not much narrower than a bin
    assert spread == pytest.approx(np.hypot(sigma, BIN / 12**0.5) if sigma > BIN / 2 else 0.0, rel=0.01)


@pytest.mark.parametrize("sigma", [0.1, 0.2, 0.34, 0.5, 1.0, 3.0])
def test_doppler_line_has_the_part_of_a_gaussian_in_each_bin(sigma):
    """Also for lines that are narrower than a bin: 0.34 bins puts 14 % outside the bin of the centre."""
    nu, molar_mass = 3000.0, 20.0
    temperature = (sigma * BIN / nu * 2.99792458e8) ** 2 * molar_mass * 1e-3 / 8.314462618
    strength = np.zeros(GRID.n)
    place = int(nu / BIN)
    strength[place] = 1.0
    got = wings.doppler(strength, temperature, molar_mass)[place - 6:place + 7]
    want = np.diff(norm.cdf((np.arange(-6, 8) - 0.5) / sigma))
    np.testing.assert_allclose(got, want, atol=0.006 * want.max())  # pieces of 1 % in wavenumber share 1 width


def test_doppler_step_keeps_every_line_at_the_borders_of_its_pieces():
    rng = np.random.default_rng(3)
    for i in rng.integers(1000, GRID.n - 1000, 40):
        strength = np.zeros(GRID.n)
        strength[i] = 1.0
        assert wings.doppler(strength, 1000.0, 18.0).sum() == pytest.approx(1.0, rel=1e-12)


@pytest.fixture
def sums(tmp_path):
    """Function that stores the line sums of 60 random lines at 3 temperatures, in the form that lines.py stores."""
    rng = np.random.default_rng(5)
    strength = np.zeros((GRID.n, 3), np.float32)
    strength[rng.integers(int(30 / BIN), int(9000 / BIN), 60)] = 10 ** rng.uniform(-24, -19, (60, 3))
    return lambda gas: store(tmp_path, gas, strength, [300.0, 1000.0, 2000.0])


def store(folder, gas, strength, temperatures):
    """Write line sums and return the path."""
    np.savez(folder / f"{gas}.npz", strength=strength, temperatures=temperatures, n_lines=60, gas=gas, source=source(gas))
    return folder / f"{gas}.npz"


@pytest.mark.parametrize("name", ["H2O", "CO2", "SO2"])
def test_cross_section_file(name, sums, tmp_path):
    pressures = [1e-5, 1.0, 1000.0]
    path = wings.write_cross_sections(name, sums(name), tmp_path / "x.nc", pressures, 10.0, 10000.0, threads=2)
    with np.load(sums(name)) as f:
        strength = f["strength"].sum(0)
    with Dataset(path) as f:
        nu = f["nu"][:] / 100
        np.testing.assert_allclose(nu, 0.025 * np.arange(400, 400001), rtol=1e-12)
        assert f["nu"].step == pytest.approx(2.5) and f["kabs"].units == "m2 kg-1"
        np.testing.assert_allclose(f["p_calc"][:], np.repeat([1.0, 1e5, 1e8], 3), rtol=1e-6)
        np.testing.assert_allclose(f["t_calc"][:], np.tile([300, 1000, 2000], 3))
        kabs = f["kabs"][:].data
        assert f["kabs"].dimensions == (("gas_frac",) if name == "H2O" else ()) + ("pt_pair", "nu")
        if name == "H2O":
            np.testing.assert_allclose(f["gas_frac"][:], [0.0, 0.1, 1.0])
            assert kabs[2, 3].max() < kabs[0, 3].max()  # own gas makes the lines wider and lower
            kabs = kabs[2]
    assert kabs.dtype == np.float32 and kabs.min() >= 0
    # The integral over the spectrum gives the strength of all lines [m kg-1]
    per_kg = strength * 0.1 * N_A / wings.GASES[name].molar_mass
    total = kabs.reshape(3, 3, -1).sum(2) * 0.025
    warm = slice(1, None) if name == "H2O" else slice(None)  # cold steam gives part of a line to the continuum
    np.testing.assert_allclose(total[:2, warm], np.tile(per_kg[warm], (2, 1)), rtol=2e-3)


def one_line(folder, gas, nu, pressures, temperatures, numax=5000.0, **options):
    """Cross-sections of 1 line of 1e-20 cm per molecule at the border of 2 bins [cm2 per molecule], and their wavenumbers."""
    strength = np.zeros((GRID.n, len(temperatures)), np.float32)
    border = round(nu / BIN)
    strength[border - 1:border + 1] = 0.5e-20
    path = wings.write_cross_sections(gas, store(folder, gas, strength, temperatures), folder / "x.nc", pressures, 10.0, numax, **options)
    with Dataset(path) as f:
        return f["nu"][:].data / 100, f["kabs"][:].data * 10 * wings.GASES[gas].molar_mass / N_A


@pytest.mark.parametrize(("nu", "band"), [(700.0, 0), (2349.0, 1), (3199.975, 1), (3200.025, 2), (4299.975, 2), (4300.025, 1)])
def test_co2_line_has_the_wing_of_its_own_band(nu, band, tmp_path):
    """Also a line at the border of 2 bands, whose Doppler core reaches into the other band."""
    axis, kabs = one_line(tmp_path, "CO2", nu, [100.0], [5000.0])
    y = 0.094 * 100 / ATM * (296 / 5000) ** 0.68
    for d in (-300.0, -100.0, 100.0, 300.0):
        want = 1e-20 * lorentz(d, y) * wings.chi_co2(np.array([abs(d)]), 5000.0, band)[0]
        assert kabs[0, np.argmin(abs(axis - nu - d))] == pytest.approx(want, rel=5e-3, abs=0)


@pytest.mark.parametrize("gas", ["CO2", "SO2"])
def test_line_of_thin_gas_is_a_gaussian(gas, tmp_path):
    """Each point holds the mean over 0.025 cm-1 around it; the line has 2 halves, 0.00625 cm-1 beside its centre."""
    nu, temperatures = 4300.025, [1000.0, 5000.0]
    axis, kabs = one_line(tmp_path, gas, nu, [1e-5], temperatures)
    core = abs(axis - nu) < 0.1
    for row, temperature in zip(kabs, temperatures):
        sigma = nu * np.sqrt(k * N_A * temperature / (1e-3 * wings.GASES[gas].molar_mass)) / c
        edges = np.subtract.outer(np.append(axis[core] - BIN, axis[core][-1] + BIN) - nu, [-BIN / 2, BIN / 2])
        want = 1e-20 * np.diff(norm.cdf(edges / sigma).mean(1)) / (2 * BIN)
        np.testing.assert_allclose(row[core], want, atol=2e-3 * want.max())


def test_water_line_has_the_width_of_each_mixture(tmp_path):
    axis, kabs = one_line(tmp_path, "H2O", 2000.0, [32.0], [1000.0])
    centre = np.argmin(abs(axis - 2000))
    for row, width in zip(kabs[:, 0], (0.10, 0.13, 0.40)):
        y = width * 32 / ATM * (296 / 1000) ** 0.7
        zeta = row[centre] / (1e-20 * lorentz(0, y))
        assert 1 <= zeta < 1.07  # the strength that the far wing lost
        half = 1e-20 * lorentz(y, y) * (1 + (zeta - 1) / 2)
        assert np.interp(2000 + y, axis, row) == pytest.approx(half, rel=0.01, abs=0)
        assert row[np.argmin(abs(axis - 2200))] == pytest.approx(1e-20 * lorentz(200.0, y) * np.exp(-200 / 600), rel=2e-3, abs=0)


@pytest.mark.parametrize(("gas", "end"), [("O3", 45.0), ("H2O", 30.0), ("SO2", 1600.0)])
def test_window_without_lines_is_empty(gas, end, tmp_path):
    """The round-off of the Fourier transform must not leave absorption far from all lines."""
    axis, kabs = one_line(tmp_path, gas, 1000.0, [1e-5, 1.0], [300.0])
    assert np.all(kabs[..., abs(axis - 1000) > end] == 0)
    assert np.all(kabs[..., abs(axis - 1000) < 20] > 0)


def test_temperature_without_a_populated_level(tmp_path):
    """All lines of N2 start from levels at 50,000 cm-1, so their strength is 0 in cold gas."""
    strength = np.zeros((GRID.n, 2), np.float32)
    strength[int(2000 / BIN), 1] = 1e-24
    path = wings.write_cross_sections("N2", store(tmp_path, "N2", strength, [25.0, 5000.0]), tmp_path / "x.nc", [1.0], 10.0, 5000.0)
    with Dataset(path) as f:
        assert np.all(f["kabs"][0].filled(9.0) == 0) and f["kabs"][1].max() > 0


def test_failed_run_leaves_the_last_good_file(sums, tmp_path, monkeypatch):
    path = wings.write_cross_sections("SO2", sums("SO2"), tmp_path / "x.nc", [1.0], 10.0, 100.0)
    before = path.read_bytes()
    monkeypatch.setattr(wings, "widen", lambda *a: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        wings.write_cross_sections("SO2", sums("SO2"), path, [1.0], 10.0, 100.0)
    assert path.read_bytes() == before


def test_sums_of_another_gas_are_refused(sums, tmp_path):
    with pytest.raises(ValueError, match="CO2.*SO2"):
        wings.write_cross_sections("SO2", sums("CO2"), tmp_path / "x.nc", [1.0], 10.0, 100.0)


@pytest.mark.parametrize("value", [np.nan, -1e-20, np.inf])
def test_invalid_strength_is_refused(value, tmp_path):
    strength = np.zeros((GRID.n, 1), np.float32)
    strength[5] = value
    with pytest.raises(ValueError, match="strength"):
        wings.write_cross_sections("SO2", store(tmp_path, "SO2", strength, [300.0]), tmp_path / "x.nc", [1.0], 10.0, 100.0)


def test_sums_without_a_line_are_refused(tmp_path):
    """They would make a gas that absorbs nothing, without a word in the log."""
    empty = store(tmp_path, "SO2", np.zeros((GRID.n, 2), np.float32), [300.0, 1000.0])
    with pytest.raises(ValueError, match="strength"):
        wings.write_cross_sections("SO2", empty, tmp_path / "x.nc", [1.0], 10.0, 100.0)
    assert not (tmp_path / "x.nc").exists()


def test_other_length_of_the_wing(tmp_path):
    y = 0.414 / ATM * (296 / 300) ** 0.85
    for length in (25.0, 600.0):
        axis, kabs = one_line(tmp_path, "SO2", 2000.0, [1.0], [300.0], length=length)
        assert kabs[0, np.argmin(abs(axis - 2100))] == pytest.approx(1e-20 * lorentz(100.0, y) * np.exp(-100 / length), rel=2e-3, abs=0)
        with Dataset(tmp_path / "x.nc") as f:
            assert f"length={length}" in f.line_shape


@pytest.mark.parametrize(("gas", "length"), [("CO", 25.0), ("O3", 25.0), ("SO2", 0.0), ("SO2", -1.0), ("SO2", np.nan), ("SO2", np.inf)])
def test_length_is_checked(gas, length, sums, tmp_path):
    with pytest.raises(ValueError, match="length"):
        wings.write_cross_sections(gas, sums(gas), tmp_path / "x.nc", [1.0], 10.0, 100.0, length=length)


def test_file_has_the_form_of_the_other_sources(sums, tmp_path):
    """Same variables, types, units and attributes as the files made from DACE or ExoCross data."""
    path = wings.write_cross_sections("SO2", sums("SO2"), tmp_path / "x.nc", [1.0], 10.0, 100.0, threads=1)
    made = netcdf.create_ncdf(str(tmp_path / "y.nc"), "SO2 from another source", np.ones(3), np.array([300.0, 1000.0, 2000.0]), np.arange(1000.0, 10002.5, 2.5))
    made.close()
    with Dataset(path) as a, Dataset(tmp_path / "y.nc") as b:
        assert list(a.variables) == list(b.variables) and list(a.dimensions) == list(b.dimensions)
        assert [a[v].units for v in ("p_calc", "t_calc", "nu", "kabs")] == ["Pa", "K", "m-1", "m2 kg-1"]
        for v in a.variables:
            assert a[v].dtype == b[v].dtype and a[v].dimensions == b[v].dimensions
            assert {k: a[v].getncattr(k) for k in a[v].ncattrs()} == {k: b[v].getncattr(k) for k in b[v].ncattrs()}


def test_lost_strength_stops_the_program(sums, tmp_path, monkeypatch):
    whole = wings.widen
    monkeypatch.setattr(wings, "widen", lambda *a: 0.97 * whole(*a))
    with pytest.raises(ValueError, match="strength"):
        wings.write_cross_sections("SO2", sums("SO2"), tmp_path / "x.nc", [1.0], 10.0, 100.0, threads=1)


@pytest.mark.parametrize("pressures", [[], [0.0], [1.0, 1.0], [2.0, 1.0], [float("nan")], [True], ["1"], [-1.0], [float("inf")]])
def test_invalid_pressures_are_refused(pressures, sums, tmp_path):
    with pytest.raises(ValueError, match="pressures"):
        wings.write_cross_sections("SO2", sums("SO2"), tmp_path / "x.nc", pressures, 10.0, 100.0, threads=1)


def test_every_gas_of_the_line_lists_has_a_width():
    assert set(wings.GASES) == set(LISTS) | {"O3"}
    for gas in wings.GASES.values():
        assert 0 < gas.width < 2 and 0 < gas.exponent < 1.5


def test_molar_masses_are_those_of_socrates():
    text = (Path(__file__).parents[2] / "src/radiance_core/gas_list_pcf.F90").read_text().split("molar_weight(npd_gases)")[1].split("/)")[0]
    masses = {name: float(mass) for mass, name in re.findall(r"([\d.]+)_RealK.*?!\s*\d+: (\w+)", text)}
    assert {name: gas.molar_mass for name, gas in wings.GASES.items()} == {name: masses[name] for name in wings.GASES}


@pytest.mark.filterwarnings("ignore:overflow")
def test_absorption_beyond_32_bits_is_refused(tmp_path):
    """A finite strength could become infinite in the file."""
    strength = np.zeros((GRID.n, 1), np.float32)
    strength[int(50 / BIN)] = 1e20
    with pytest.raises(ValueError, match="32 bits"):
        wings.write_cross_sections("SO2", store(tmp_path, "SO2", strength, [300.0]), tmp_path / "x.nc", [1.0], 10.0, 100.0, threads=1)


def test_table_of_the_reference_page():
    page = (Path(__file__).parents[2] / "docs/Reference/line_opacity_reference.md").read_text()
    rows = {row[0]: row[1:] for row in re.findall(r"^\| (\S+) \| ([^|]+) \| (\S+) \| (\S+) \|", re.sub("</?sub>", "", page), re.M)}
    for name, gas in wings.GASES.items():
        line_list = source(name).removeprefix("ExoMol-").replace("+", ", ")
        assert rows[name] == (line_list, f"{gas.width:g}", f"{gas.exponent:.2f}")
