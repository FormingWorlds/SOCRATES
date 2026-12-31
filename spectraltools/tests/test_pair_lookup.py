"""Absorption of a pair of gases between the temperatures of its HITRAN records (calc_cia_abs_int of corr_k_single.f90)."""
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

SRC = Path(__file__).resolve().parents[2] / "src"
MODULES = ["modules_core/realtype_rd.F90", "correlated_k/def_hitran_record.f90", "radiance_core/interp1d.F90", "general/map_heap_func.f90"]


def procedure(name):
    """Text of 1 internal procedure of corr_k_single.f90."""
    text = (SRC / "correlated_k" / "corr_k_single.f90").read_text()
    start, end = f"  SUBROUTINE {name}\n", f"  END SUBROUTINE {name}\n"
    assert text.count(start) == text.count(end) == 1
    return text[text.index(start):text.index(end) + len(end)]


@pytest.fixture(scope="module")
def program(tmp_path_factory):
    """The driver, compiled with the present procedures."""
    if shutil.which("gfortran") is None:
        pytest.skip("gfortran is not installed")
    folder = tmp_path_factory.mktemp("pair_lookup")
    (folder / "procedures.inc").write_text(procedure("access_cia_int") + procedure("calc_cia_abs_int"))
    sources = [*(SRC / name for name in MODULES), Path(__file__).with_name("pair_lookup.f90")]
    subprocess.run(["gfortran", "-O1", "-fcheck=all", "-I", str(folder), "-J", str(folder), "-o", "run", *map(str, sources)], cwd=folder, check=True)
    return folder / "run"


def lookup(program, records, temperatures, wavenumbers, band=(100.0, 400.0)):
    """Number of records in the band [cm-1], and the absorption (temperature, wavenumber) in the unit of the records.

    A record is (first wavenumber [cm-1], last wavenumber, temperature [K], values at evenly spaced points).
    """
    with open(program.parent / "pair.cia", "w") as file:
        for low, high, temperature, values in records:
            file.write(f"{'N2-N2':>20}{low:10.4f}{high:10.4f}{len(values):7d}{temperature:7.2f}\n")
            file.writelines(f"{x:10.4f} {k:10.3E}\n" for x, k in zip(np.linspace(low, high, len(values)), values))
    rows = [[len(temperatures), len(wavenumbers)], np.array(band) * 100, temperatures, np.array(wavenumbers) * 100]
    text = "\n".join(" ".join(map(str, row)) for row in rows)
    done = subprocess.run([str(program)], input=text, capture_output=True, text=True, check=True, cwd=program.parent)
    words = [line.split() for line in done.stdout.splitlines()]  # the procedure prints a line of its own for each temperature
    [count] = [int(line[1]) for line in words if line[0] == "records"]
    return count, np.array([line[1:] for line in words if line[0] == "row"], dtype=float) * 1e10


# The record of 300 K ends inside the band; the 2 others follow in the order 400, 200 K
PARTIAL = [(100, 200, 300, [6, 6]), (100, 350, 400, [10, 10]), (100, 350, 200, [2, 2])]


@pytest.mark.parametrize("wavenumber", [150.0, 250.0])
def test_record_that_ends_inside_the_band(program, wavenumber):
    """Linear between 200 and 400 K and constant outside, where all 3 records have data and where only the last 2 have."""
    count, got = lookup(program, PARTIAL, [100, 200, 300, 400, 500], [wavenumber])
    assert count == 3
    np.testing.assert_allclose(got[:, 0], [2, 2, 6, 10, 10], rtol=1e-12)


def test_part_of_the_band_without_data_is_transparent(program):
    np.testing.assert_array_equal(lookup(program, PARTIAL, [100, 300, 500], [375.0])[1], 0)


def test_band_without_records(program):
    assert lookup(program, PARTIAL, [300], [450.0], band=(400.0, 500.0))[0] == 0


@pytest.mark.parametrize("seed", range(8))
def test_random_records_in_any_order(program, seed):
    """Every subset of the records that covers a wavenumber: linear in wavenumber, then in temperature, constant outside."""
    rng = np.random.default_rng(seed)
    records = [(low, low + width, temperature, rng.uniform(1, 9, 4).round(3)) for low, width, temperature in
               zip(rng.integers(50, 300, 9), rng.integers(30, 300, 9), rng.permutation(np.arange(100, 1000, 100)))]
    temperatures, wavenumbers = np.linspace(60, 1000, 13), np.linspace(101.3, 398.7, 23)
    want = np.zeros((13, 23))
    for j, x in enumerate(wavenumbers):
        here = sorted((t, np.interp(x, np.linspace(low, high, 4), k)) for low, high, t, k in records if low <= x <= high)
        if here:
            want[:, j] = np.interp(temperatures, *zip(*here))
    _, got = lookup(program, records, temperatures, wavenumbers)
    np.testing.assert_allclose(got, want, rtol=1e-4)  # the file holds 4 digits after the point of a wavenumber


def test_negative_value_of_a_record_counts_as_zero(program):
    """HITRAN records hold negative noise."""
    np.testing.assert_allclose(lookup(program, [(100, 400, 300, [-5, -5]), (100, 400, 400, [8, 8])], [300, 350, 400], [250.0])[1][:, 0], [0, 4, 8], atol=1e-12)
