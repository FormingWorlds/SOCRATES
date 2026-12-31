"""Absorption of a pair of gases from its HITRAN records: the copy in fixed columns, and the lookup in corr_k_single.f90."""
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

import src.spectral as spectral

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


def write_records(path, records, pair="N2-N2"):
    """Write a HITRAN CIA file; a record is (first wavenumber [cm-1], last one, temperature [K], values at evenly spaced points)."""
    with open(path, "w") as file:
        for low, high, temperature, values in records:
            file.write(f"{pair:>20}{low:10.4f}{high:10.4f}{len(values):7d}{temperature:7.1f}\n")
            file.writelines(f"{x:10.4f} {k:10.3E}\n" for x, k in zip(np.linspace(low, high, len(values)), values))


def absorption(program, temperatures, wavenumbers, band=(100.0, 400.0)):
    """Number of records of `pair.cia` in the band [cm-1], and the absorption (temperature, wavenumber) in the unit of the records."""
    rows = [[len(temperatures), len(wavenumbers)], np.array(band) * 100, temperatures, np.array(wavenumbers) * 100]
    text = "\n".join(" ".join(map(str, row)) for row in rows)
    done = subprocess.run([str(program)], input=text, capture_output=True, text=True, check=True, cwd=program.parent)
    words = [line.split() for line in done.stdout.splitlines()]  # the procedure prints a line of its own for each temperature
    [count] = [int(line[1]) for line in words if line[0] == "records"]
    return count, np.array([line[1:] for line in words if line[0] == "row"], dtype=float) * 1e10


def lookup(program, records, *args, **options):
    """Result of `absorption` for these records."""
    write_records(program.parent / "pair.cia", records)
    return absorption(program, *args, **options)


# The record of 300 K ends inside the band; the 2 others follow in the order 400, 200 K
PARTIAL = [(100, 200, 300, [7, 7]), (100, 350, 400, [10, 10]), (100, 350, 200, [2, 2])]


@pytest.mark.parametrize("wavenumber", [150.0, 250.0])
def test_record_that_ends_inside_the_band(program, wavenumber):
    """Linear between 200 and 400 K and constant outside, where all 3 records have data and where only the last 2 have."""
    count, got = lookup(program, PARTIAL, [100, 200, 300, 400, 500], [wavenumber])
    assert count == 3
    np.testing.assert_allclose(got[:, 0], [2, 2, 7 if wavenumber < 200 else 6, 10, 10], rtol=1e-12)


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


# Forms that occur in the files of HITRAN: whole numbers, columns on the left, 5 digits, 3-digit exponents, empty lines
LOOSE = """N2-N2  100 400  3  296  8.9E-46 -.999 a comment 12
100 2.00000E-46
250.0000   4.00000e-046  1.0E-47
400.  6.00000E-46

               N2-N2  100.0000  400.0000      2 350.0 8.9E-46
  100.0000 8.0000E-46
  400.0000 8.0000E-46
"""


def test_copy_in_fixed_columns_keeps_the_numbers(program, tmp_path):
    """Fortran reads 296 in a column for 2 decimals as 2.96 K, so the loose form gives another temperature."""
    (tmp_path / "loose.cia").write_text(LOOSE)
    assert spectral.write_cia_fixed(tmp_path / "loose.cia", program.parent / "pair.cia", "N2-N2") == 2
    count, got = absorption(program, [296, 323, 350], [175.0, 400.0])
    assert count == 2
    np.testing.assert_allclose(got * 1e46, [[3, 6], [5.5, 7], [8, 8]], rtol=1e-12)


@pytest.mark.parametrize(("change", "message"), [
    (lambda text: "", "no record"),
    (lambda text: " \n\n", "no record"),
    (lambda text: text[:text.rindex("  400")], "ends early"),
    (lambda text: text.replace("400.  6.00000E-46\n", ""), "record at 296 K"),
    (lambda text: text.replace("4.00000e-046", "nan"), "record at 296 K"),
    (lambda text: text.replace("4.00000e-046", "******"), "record at 296 K"),
    (lambda text: text.replace("250.0000", "50.0000"), "record at 296 K"),
    (lambda text: text.replace("250.0000", "100.00004"), "record at 296 K"),  # the copy holds 4 digits
    (lambda text: text.replace("100 2.0", "100.00005 2.0").replace("250.0000", "100.0001"), "record at 296 K"),
    (lambda text: text.replace("4.00000e-046", "1.7976e308"), "record at 296 K"),  # 1.798E+308 is infinite
    (lambda text: text.replace("100 2.0", "100.002 2.0"), "record at 296 K"),
    (lambda text: text.replace("400.  6.0", "399.998  6.0"), "record at 296 K"),
    (lambda text: "N2-N2 100 400 2 296\n\n\n", "record at 296 K"),
    (lambda text: "N2-N2 100 400 2 296\n100.0\n400.0\n", "record at 296 K"),
    (lambda text: text.replace("  400.0000 8.0", "  400.0000 x"), "record at 350 K"),
    (lambda text: text.replace(" 296 ", " 0 "), "temperature"),
    (lambda text: text.replace(" 296 ", " 0.004 "), "temperature"),
    (lambda text: text.replace(" 296 ", " -296 "), "temperature"),
    (lambda text: text.replace(" 296 ", " nan "), "temperature"),
    (lambda text: text.replace(" 296 ", " inf "), "temperature"),
    (lambda text: text.replace(" 296 ", " "), "temperature"),  # the next number then stands in its place
    (lambda text: text.replace("N2-N2  100 ", "N2-H2  100 "), "N2-H2"),
    (lambda text: "<html><body>404 Not Found</body></html>\n", "header"),
    (lambda text: text.replace("  3  296", "  0  296"), "header"),
    (lambda text: text.replace(" 100 400 ", " 100 nan "), "header"),
    (lambda text: text.replace(" 100 400 ", " 100 inf "), "header"),
    (lambda text: text.replace(" 100 400 ", " -100 400 ").replace("100 2.0", "-100 2.0"), "header"),
    (lambda text: "N2-N2 100.0 100.00004 1 296\n100.0 1.0\n", "header"),  # equal limits in the copy
    (lambda text: "N2-N2 100.0004 100.0 2 296\n100.0 1.0\n100.0001 2.0\n", "header"),
])
def test_broken_file_of_a_pair_is_refused(change, message, tmp_path):
    """A record that is short or empty would leave the pair out of the spectral file, or fill it with numbers that no one wrote."""
    path = tmp_path / "broken.cia"
    path.write_text(change(LOOSE))
    with pytest.raises(ValueError, match=message):
        spectral.write_cia_fixed(path, tmp_path / "fixed.cia", "N2-N2")
    assert not (tmp_path / "fixed.cia").exists()


def test_last_digits_of_the_copy_count(tmp_path):
    """The limits of a HITRAN header differ from its points by up to 4e-4 cm-1."""
    (tmp_path / "a.cia").write_text("N2-N2 100 100.0006 3 0.01\n100 1.0\n100.00005 2.0\n100.0002 3.0\n")
    assert spectral.write_cia_fixed(tmp_path / "a.cia", tmp_path / "b.cia", "N2-N2") == 1
    assert (tmp_path / "b.cia").read_text().split() == ["N2-N2", "100.0000", "100.0006", "3", "0.01",
                                                        "100.0000", "1.000E+00", "100.0001", "2.000E+00", "100.0002", "3.000E+00"]


def test_order_of_the_names_does_not_matter(tmp_path):
    (tmp_path / "a.cia").write_text(LOOSE.replace("N2-N2", "H2-N2"))
    assert spectral.write_cia_fixed(tmp_path / "a.cia", tmp_path / "b.cia", "N2-H2") == 2
