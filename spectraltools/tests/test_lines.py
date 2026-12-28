"""Line sum of an ExoMol list: strength of each line, partition function, reading as a stream."""
import bz2
import http.client
import io
import re

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

import src.lines as lines

TEMPERATURES = np.array([25.0, 296.0, 1000.0, 5000.0])
C2 = 1.438776877  # h c / k [cm K], CODATA 2018
C_CM = 2.99792458e10  # speed of light [cm s-1]


class Response(io.BytesIO):
    """Answer of a server: `sent` is the part of the file that arrives."""

    def __init__(self, whole, sent=None):
        super().__init__(whole if sent is None else sent)
        self.headers = {"Content-Length": str(len(whole))}


def level_text(energy, degeneracy):
    """States file: level number from 1, energy [cm-1], total degeneracy, J, 1 more column."""
    return "".join(f"{i + 1:12d} {e:12.6f} {g:6d} {0:7d} 0.001\n" for i, (e, g) in enumerate(zip(energy, degeneracy)))


def transition_text(upper, lower, einstein):
    """Transitions file: upper level, lower level, Einstein A [s-1]."""
    return "".join(f"{u:12d} {k:12d} {a:10.4E}\n" for u, k, a in zip(upper, lower, einstein))


def direct_sum(energy, degeneracy, upper, lower, einstein, q, n_bins):
    """Strength of every line from the textbook formula [cm per molecule], put into its bin."""
    out = np.zeros((n_bins, len(TEMPERATURES)))
    for u, k, a in zip(upper, lower, einstein):
        nu = energy[u - 1] - energy[k - 1]
        s = degeneracy[u - 1] * a / (8 * np.pi * C_CM * nu**2 * q)
        s *= np.exp(-C2 * energy[k - 1] / TEMPERATURES) * -np.expm1(-C2 * nu / TEMPERATURES)
        if int(nu / lines.BIN) < n_bins:
            out[int(nu / lines.BIN)] += s
    return out


@pytest.fixture
def small_list():
    """300 random lines between 40 levels up to 6,000 cm-1."""
    rng = np.random.default_rng(3)
    energy = np.sort(np.round(np.r_[0.0, rng.uniform(1, 6000, 39)], 6))
    degeneracy = rng.integers(1, 60, 40)
    pairs = np.sort(rng.integers(1, 41, (400, 2)), axis=1)
    pairs = pairs[pairs[:, 0] < pairs[:, 1]][:300]
    einstein = np.array([float(f"{a:.4E}") for a in 10 ** rng.uniform(-6, 2, len(pairs))])
    return energy, degeneracy, pairs[:, 1], pairs[:, 0], einstein


@pytest.fixture
def served(small_list, monkeypatch):
    """The small list on a fake server, as 2 files; the second one has 3 bz2 streams like the ExoMol files."""
    energy, degeneracy, upper, lower, einstein = small_list
    text = transition_text(upper, lower, einstein).encode()
    cut = [text.index(b"\n", int(len(text) * f)) + 1 for f in (0.4, 0.6, 0.8)]
    temperature = np.arange(1.0, 2001.0)
    q = (degeneracy * np.exp(-C2 * energy / temperature[:, None])).sum(1)
    # The table on the server is given 1.0002 times the sum over the levels, to see which one is used
    files = {
        "X__L.states.bz2": bz2.compress(level_text(energy, degeneracy).encode()),
        "X__L.pf": "".join(f"{t:8.1f} {1.0002 * v:15.6f}\n" for t, v in zip(temperature, q)).encode(),
        "X__L.def": f"X  # name\n{len(upper)}   # Total number of transitions\r\n2   # No. of transition files\n".encode(),
        "X__L__a.trans.bz2": bz2.compress(text[: cut[0]]),
        "X__L__b.trans.bz2": bz2.compress(text[cut[0] : cut[1] - 7]) + bz2.compress(text[cut[1] - 7 : cut[2]]) + bz2.compress(text[cut[2] :]),
        "": b'<a href="/db/M/X/L/X__L__a.trans.bz2">a</a> <a href="/db/M/X/L/X__L__b.trans.bz2">b</a> <a href="X__K.trans.bz2">other list</a>',
    }
    monkeypatch.setattr(lines, "open_url", lambda url: Response(files[url.split("/")[-1]]))
    return files


LIST = lines.LineList("M", "X", "L")


def summed(path, processes=1):
    """Strength grid of the small list, written to a file and read back."""
    with np.load(lines.sum_list(LIST, TEMPERATURES, path, processes=processes)) as result:
        np.testing.assert_array_equal(result["temperatures"], TEMPERATURES)
        assert result["gas"] == "M"
        return result["strength"]


def expected_sum(small_list):
    """Direct sum with the partition function that the program must use: table to 2,000 K, levels above."""
    energy, degeneracy, *_ = small_list
    q = (degeneracy * np.exp(-C2 * energy / TEMPERATURES[:, None])).sum(1)
    q[TEMPERATURES <= 2000] *= 1.0002
    return direct_sum(*small_list, q, lines.N_BINS)


def test_sum_equals_direct_sum(small_list, served, tmp_path):
    got, want = summed(tmp_path / "x.npz"), expected_sum(small_list)
    assert got.shape == (lines.N_BINS, len(TEMPERATURES)) and got.dtype == np.float32
    assert np.count_nonzero(want[:, 2]) > 150
    # 32-bit numbers keep 1e-7 and the stimulated emission at the centre of a bin at most 2e-4 in cold gas
    np.testing.assert_allclose(got, want, rtol=3e-4, atol=1e-36)
    warm = want[:, 1:] > 1e-36
    np.testing.assert_allclose(got[:, 1:][warm], want[:, 1:][warm], rtol=2e-5)


def test_blocks_do_not_change_the_sum(served, tmp_path, monkeypatch):
    whole = summed(tmp_path / "whole.npz")
    monkeypatch.setattr(lines, "READ_BYTES", 37)
    monkeypatch.setattr(lines, "TEXT_BYTES", 200)
    pieces = summed(tmp_path / "pieces.npz")
    np.testing.assert_allclose(pieces, whole, rtol=1e-6)


@pytest.mark.parametrize("step", [1, -1])
def test_order_of_the_blocks_does_not_change_the_sum(step, small_list, served, tmp_path, monkeypatch):
    """Each line is a block of its own, from the lowest wavenumber to the highest or back, so the sums grow at 1 end each time."""
    energy, _, *columns = small_list
    whole = summed(tmp_path / "whole.npz")
    order = np.argsort(energy[columns[0] - 1] - energy[columns[1] - 1])[::step]
    streams = [bz2.compress(line.encode()) for line in transition_text(*(c[order] for c in columns)).splitlines(keepends=True)]
    served["X__L__a.trans.bz2"], served["X__L__b.trans.bz2"] = b"".join(streams[:150]), b"".join(streams[150:])
    monkeypatch.setattr(lines, "READ_BYTES", 30)  # less than a stream, else 1 read gives all lines as 1 block
    monkeypatch.setattr(lines, "TEXT_BYTES", 1)
    assert sum(1 for _ in lines.text_blocks("X__L__a.trans.bz2")) == 150
    np.testing.assert_allclose(summed(tmp_path / "blocks.npz"), whole, rtol=1e-6)


def test_line_at_the_end_of_the_grid_is_left_out():
    """A line at 52,000 cm-1 adds nothing, a line 0.01 cm-1 below it goes into the last bin."""
    energy, ones = np.array([0.0, 52000.0, 51999.99]), np.ones(3)
    line_sum = lines.LineSum(TEMPERATURES, energy, ones, np.ones(len(TEMPERATURES)))
    first, total, n_lines = line_sum.add_block(b"1 0 1.0\n")
    assert len(total) == 0 and n_lines == 1
    first, total, n_lines = line_sum.add_block(b"2 0 1.0\n")
    assert first == lines.N_BINS - 1 and total.shape == (1, len(TEMPERATURES)) and total.min() > 0


@pytest.mark.parametrize("upper_energy", [100.0, 99.0])
def test_line_without_a_positive_wavenumber_counts_but_adds_nothing(upper_energy):
    """Measured energies can put the upper level of a line at or below the lower one."""
    energy, ones = np.array([0.0, 100.0, upper_energy]), np.ones(3)
    line_sum = lines.LineSum(TEMPERATURES, energy, ones, np.ones(len(TEMPERATURES)))
    first, total, n_lines = line_sum.add_block(b"2 1 1.0\n1 0 1.0\n")
    alone_first, alone, _ = line_sum.add_block(b"1 0 1.0\n")
    assert n_lines == 2 and first == alone_first
    np.testing.assert_array_equal(total, alone)


def test_processes_do_not_change_the_sum(served, tmp_path):
    one = summed(tmp_path / "one.npz")
    two = summed(tmp_path / "two.npz", processes=2)
    np.testing.assert_array_equal(one, two)


def test_second_run_reads_only_the_missing_file(served, tmp_path):
    first = summed(tmp_path / "x.npz")
    (tmp_path / "x_parts" / "X__L__b.trans.bz2.npz").unlink()
    del served["X__L__a.trans.bz2"]
    again = summed(tmp_path / "x.npz")
    np.testing.assert_array_equal(first, again)


def test_parts_of_another_temperature_grid_are_refused(served, tmp_path):
    lines.sum_list(LIST, TEMPERATURES, tmp_path / "x.npz")
    with pytest.raises(ValueError, match="temperature"):
        lines.sum_list(LIST, TEMPERATURES + 1, tmp_path / "x.npz")


def change_last_level(served, energy, degeneracy):
    """Pass the energy and the degeneracy of the last level on the server through 2 functions."""
    text = bz2.decompress(served["X__L.states.bz2"]).decode().splitlines()
    number, e, g, *rest = text[-1].split()
    text[-1] = " ".join([number, str(energy(float(e))), str(degeneracy(int(g))), *rest])
    served["X__L.states.bz2"] = bz2.compress("\n".join(text).encode())


@pytest.mark.parametrize(("energy", "degeneracy"), [(lambda e: e + 1, lambda g: g), (lambda e: e, lambda g: 3 * g)])
def test_parts_of_other_levels_are_refused(energy, degeneracy, served, tmp_path):
    """Other levels change the lines, also where the partition function of the table stays the same."""
    inside = TEMPERATURES[:3]
    lines.sum_list(LIST, inside, tmp_path / "x.npz")
    change_last_level(served, energy, degeneracy)
    with pytest.raises(ValueError, match="X__L__a.*levels"):
        lines.sum_list(LIST, inside, tmp_path / "x.npz")


@pytest.mark.parametrize("energy", ["nan", "inf"])
def test_level_without_a_finite_energy_is_refused(energy, served, tmp_path):
    """The lines of this level would be missing in the sum."""
    change_last_level(served, lambda _: energy, lambda g: g)
    with pytest.raises(ValueError, match="energy"):
        lines.sum_list(LIST, TEMPERATURES[:3], tmp_path / "x.npz")


@pytest.mark.parametrize("value", ["inf", "nan", "0.0", "-1.0"])
def test_invalid_partition_function_is_refused(value, served, tmp_path):
    served["X__L.pf"] = re.sub(rb"(?m)^( *296.0 ).*$", rb"\g<1>" + value.encode(), served["X__L.pf"])
    with pytest.raises(ValueError, match="partition function"):
        lines.sum_list(LIST, TEMPERATURES[:3], tmp_path / "x.npz")


def test_parts_of_another_partition_function_are_refused(served, tmp_path):
    """The parts hold strengths, so a new table on the server must not be mixed with the old one."""
    inside = TEMPERATURES[:3]  # the table ends at 2,000 K
    lines.sum_list(LIST, inside, tmp_path / "x.npz")
    rows = [line.split() for line in served["X__L.pf"].decode().splitlines()]
    served["X__L.pf"] = "".join(f"{t} {2 * float(q)}\n" for t, q in rows).encode()
    (tmp_path / "x_parts" / "X__L__b.trans.bz2.npz").unlink()
    del served["X__L__b.trans.bz2"]  # the refusal comes before any download
    with pytest.raises(ValueError, match="X__L__a.*partition function"):
        lines.sum_list(LIST, inside, tmp_path / "x.npz")


@pytest.mark.parametrize("name", ["X__L__a.trans.bz2", "X__L__b.trans.bz2"])
def test_short_file_is_refused(name, served, tmp_path, monkeypatch):
    """Cut inside a bz2 stream, and exactly after the first of the 3 streams of the second file."""
    monkeypatch.setattr(lines, "RETRIES", 1)
    whole, stream = served[name], bz2.BZ2Decompressor()
    stream.decompress(whole)
    short = whole[:-len(stream.unused_data)] if stream.unused_data else whole[:-40]
    monkeypatch.setattr(lines, "open_url", lambda url: Response(whole, short) if url.endswith(name) else Response(served[url.split("/")[-1]]))
    with pytest.raises(OSError, match="ended early"):
        lines.sum_list(LIST, TEMPERATURES, tmp_path / "x.npz")


def test_short_file_of_unknown_length_is_refused(served, tmp_path, monkeypatch):
    """The server gives no length, so only the open bz2 stream shows that the file is not complete."""
    monkeypatch.setattr(lines, "RETRIES", 1)

    def open_url(url):
        name = url.split("/")[-1]
        answer = Response(served[name], served[name][:-40] if name == "X__L__a.trans.bz2" else None)
        answer.headers = {}
        return answer

    monkeypatch.setattr(lines, "open_url", open_url)
    with pytest.raises(OSError, match="ended early"):
        lines.sum_list(LIST, TEMPERATURES, tmp_path / "x.npz")


def test_more_lines_than_the_rounded_number_of_exomol(served, tmp_path):
    """ExoMol gives 1.3e9 lines for the list ExoAmes of SO2, whose files hold 1.402e9."""
    want = summed(tmp_path / "exact.npz")
    served["X__L.def"] = served["X__L.def"].replace(b"300", b"280")
    np.testing.assert_array_equal(summed(tmp_path / "rounded.npz"), want)


def test_file_that_repeats_all_lines_is_noticed(served, tmp_path):
    """More files than stated are allowed: the list of N2 has a second one, for the system C-B."""
    served["X__L__c.trans.bz2"] = served["X__L__a.trans.bz2"]
    served[""] += b'<a href="/db/M/X/L/X__L__c.trans.bz2">c</a>'
    with pytest.raises(ValueError, match="gave 4.. of 300 lines"):
        lines.sum_list(LIST, TEMPERATURES, tmp_path / "x.npz")


def test_empty_list_is_refused(served, tmp_path):
    served[""], served["X__L.def"] = b"", b"0  # Total number of transitions\n0  # No. of transition files\n"
    with pytest.raises(ValueError, match="0 of 0 files"):
        lines.sum_list(LIST, TEMPERATURES, tmp_path / "x.npz")


def test_missing_file_in_the_listing_is_noticed(served, tmp_path):
    served[""] = b'<a href="/db/M/X/L/X__L__a.trans.bz2">a</a>'
    with pytest.raises(ValueError, match="1 of 2 files"):
        lines.sum_list(LIST, TEMPERATURES, tmp_path / "x.npz")


@pytest.mark.parametrize(("number", "message"), [
    (b"301", "300 of 301 lines"), (b"300\n", "Total number of transitions"), (b"1.3e9", "Total number of transitions"), (b"1,300", "Total number of transitions"),
    (b"", "Total number of transitions"),
])
def test_missing_line_is_noticed(number, message, served, tmp_path):
    served["X__L.def"] = served["X__L.def"].replace(b"300", number)
    with pytest.raises(ValueError, match=message):
        lines.sum_list(LIST, TEMPERATURES, tmp_path / "x.npz")


@pytest.mark.parametrize("error", [OSError("connection reset"), http.client.IncompleteRead(b"1234")])
def test_broken_connection_is_tried_again(error, small_list, served, tmp_path, monkeypatch):
    monkeypatch.setattr(lines, "RETRY_WAIT", 0.0)
    failures, whole = iter([True, True, False]), lines.open_url

    def unreliable(url):
        if url.endswith("a.trans.bz2") and next(failures, False):
            raise error
        return whole(url)

    monkeypatch.setattr(lines, "open_url", unreliable)
    got = summed(tmp_path / "x.npz")
    np.testing.assert_allclose(got.sum(0), expected_sum(small_list).sum(0), rtol=2e-4)


@pytest.mark.parametrize(("upper", "lower", "einstein"), [(41, 1, 1.0), (-1, 1, 1.0), (2, 0, 1.0), (2, 1, -1e-9), (2, 1, np.nan), (2, 1, np.inf)])
def test_invalid_line_is_refused(upper, lower, einstein, served, tmp_path):
    served["X__L__a.trans.bz2"] = bz2.compress(transition_text([upper], [lower], [einstein]).lower().encode())
    with pytest.raises(ValueError, match="level"):
        lines.sum_list(LIST, TEMPERATURES, tmp_path / "x.npz")


def test_partition_function_table_and_levels():
    energy, degeneracy = np.array([0.0, 100.0, 2500.0]), np.array([1.0, 3.0, 7.0])
    levels = lambda t: (degeneracy * np.exp(-C2 * energy / t)).sum()
    grid = np.arange(10.0, 1001.0)
    table = np.c_[grid, [1.005 * levels(t) for t in grid]]
    got = lines.partition_function(np.array([20.0, 500.5, 1000.0, 3000.0]), energy, degeneracy, table)
    want = [1.005 * levels(20.0), 1.005 * levels(500.5), 1.005 * levels(1000.0), levels(3000.0)]
    np.testing.assert_allclose(got, want, rtol=1e-6)
    # Holding the last value of the table, the most likely mistake, is 25 % off
    assert got[3] / table[-1, 1] > 1.25


@pytest.mark.parametrize("factor", [0.98, 1.02])
def test_partition_function_refuses_a_table_that_is_2_percent_off(factor):
    energy, degeneracy, grid = np.array([0.0, 100.0]), np.array([1.0, 3.0]), np.arange(10.0, 1001.0)
    table = np.c_[grid, [factor * (degeneracy * np.exp(-C2 * energy / t)).sum() for t in grid]]
    with pytest.raises(ValueError, match="partition function"):
        lines.partition_function(np.array([1500.0]), energy, degeneracy, table)


def test_partition_function_refuses_levels_that_do_not_match_the_table():
    energy, degeneracy = np.array([50000.0]), np.array([3.0])  # no ground state, as in the N2 list
    table = np.c_[np.arange(1.0, 1001.0), np.linspace(6, 1600, 1000)]
    inside = lines.partition_function(np.array([500.0]), energy, degeneracy, table)
    np.testing.assert_allclose(inside, np.interp(500, table[:, 0], table[:, 1]))
    with pytest.raises(ValueError, match="partition function"):
        lines.partition_function(np.array([500.0, 1500.0]), energy, degeneracy, table)


@settings(max_examples=60, deadline=None)
@given(st.lists(st.one_of(st.floats(), st.booleans(), st.integers(-10, 6000), st.just("300"), st.just(300 + 1j)), min_size=0, max_size=4))
def test_temperature_grid_is_checked(values):
    good = len(values) > 0 and all(type(v) in (int, float) and np.isfinite(v) and v > 0 for v in values)
    good = good and all(b > a for a, b in zip(values, values[1:]))
    if good:
        np.testing.assert_array_equal(lines.checked_grid(values, "temperatures"), np.array(values, float))
    else:
        with pytest.raises(ValueError, match="temperatures"):
            lines.checked_grid(values, "temperatures")


def hitran_record(iso, nu, strength, energy, molecule=3):
    """Line of a HITRAN .par file with 160 characters; only the 5 values are filled."""
    return f"{molecule:2d}{iso}{nu:12.6f}{strength:10.3E} 0.000E-00.07000.080{energy:10.4f}0.75".ljust(160) + "\n"


def test_hitran_lines(tmp_path):
    """Strength at another temperature from the strength at 296 K (HITRAN definitions, eq. A11), with 2 isotopologues."""
    rows = [(1, 1030.123456, 3.5e-20, 100.0), (1, 2110.5, 1.1e-21, 850.25), (2, 1030.124, 2.0e-22, 0.0)]
    (tmp_path / "o3.par").write_text("".join(hitran_record(*r) for r in rows))
    grid = np.arange(1.0, 1001.0)
    vibration = lambda t: np.prod([1 / -np.expm1(-C2 * nu / t) for nu in (1103.1, 700.9, 1042.1)], axis=0)
    (tmp_path / "q.txt").write_text("".join(f"{t:4.0f} {q:20.5f}\n" for t, q in zip(grid, 0.67 * grid**1.5 * vibration(grid))))
    temperatures = np.array([296.0, 600.0, 1000.0, 3000.0])
    out = lines.sum_hitran("O3", tmp_path / "o3.par", tmp_path / "q.txt", temperatures, tmp_path / "o3.npz")
    with np.load(out) as f:
        got = f["strength"]
        assert f["gas"] == "O3"
        assert f["n_lines"] == 3 and got.shape == (lines.N_BINS, 4)
    want = np.zeros((2, 4))
    q = temperatures**1.5 * vibration(temperatures)
    for _, nu, s, energy in rows:
        boltzmann = np.exp(-C2 * energy * (1 / temperatures - 1 / 296)) * np.expm1(-C2 * nu / temperatures) / np.expm1(-C2 * nu / 296)
        want[int(nu > 2000)] += s * boltzmann * q[0] / q
    np.testing.assert_allclose(got[[int(1030.12 / lines.BIN), int(2110.5 / lines.BIN)]], want, rtol=2e-5)
    np.testing.assert_allclose(got.sum(0), want.sum(0), rtol=2e-5)
    assert got[int(1030.12 / lines.BIN), 0] == pytest.approx(3.52e-20, rel=1e-6, abs=0)


@pytest.mark.parametrize(("records", "message"), [
    ([(1030.0, 3)], None),  # 1 line
    ([(1030.0, 3), (2300.0, 2)], "O3"),
    ([(0.0, 3)], "O3"),
    ([(52000.0, 3)], "O3"),
    ([(1030.0, 3, -1e-20)], "strength"),
    ([(1030.0, 3, np.inf)], "strength"),
    ([(1030.0, 3, np.nan)], "strength"),
    ([(1030.0, 3, 1e-20, np.nan)], "energy"),
    ([(1030.0, 3, 1e-20, -1.0)], "energy"),  # HITRAN writes -1 for an unknown energy
])
def test_hitran_file_is_checked(records, message, tmp_path):
    def record(nu, molecule, strength=1e-20, energy=100.0):
        return hitran_record(1, nu, strength, energy, molecule)

    (tmp_path / "o3.par").write_text("".join(record(*row) for row in records))
    (tmp_path / "q.txt").write_text("".join(f"{t} {3480 * (t / 296)**1.5}\n" for t in range(1, 1001)))
    args = "O3", tmp_path / "o3.par", tmp_path / "q.txt", [296.0], tmp_path / "o3.npz"
    if message is None:
        with np.load(lines.sum_hitran(*args)) as f:
            assert f["strength"].sum() == pytest.approx(1e-20, rel=1e-6, abs=0)
    else:
        with pytest.raises(ValueError, match=message):
            lines.sum_hitran(*args)


@pytest.mark.parametrize("temperature", [296, 600])
@pytest.mark.parametrize("value", ["inf", "nan", "0.0"])
def test_hitran_partition_function_is_checked(temperature, value, tmp_path):
    (tmp_path / "o3.par").write_text(hitran_record(1, 1030.0, 1e-20, 100.0))
    (tmp_path / "q.txt").write_text("".join(f"{t} {value if t == temperature else t**1.5}\n" for t in range(1, 1001)))
    with pytest.raises(ValueError, match="partition function"):
        lines.sum_hitran("O3", tmp_path / "o3.par", tmp_path / "q.txt", [296.0, 600.0], tmp_path / "o3.npz")


def methane_partition_file(path, last=5000):
    """Partition function in the form of a .pf file of ExoMol, with a made-up law that has the value of CH4 at 296 K."""
    path.write_text("".join(f"{t:7.1f} {590.5 * (t / 296)**1.5 * np.exp((t - 296) / 900):20.4f}\n" for t in range(1, last + 1)))
    return path


@pytest.mark.parametrize("packed", [False, True])
def test_hitran_methane(packed, tmp_path, monkeypatch):
    """The lines of CH4 come from a plain or a packed file in several blocks, and 2 lines of 1 bin add up."""
    monkeypatch.setattr(lines, "HITRAN_RECORDS", 2)
    rows = [(1, 13.2, 3.5e-23, 5.0), (1, 2600.004, 1.1e-26, 6850.25), (3, 2600.005, 2.0e-24, 0.0), (2, 1300.5, 4e-20, 60.0), (1, 9000.0, 1e-24, 900.0)]
    text = "".join(hitran_record(*r, molecule=6) for r in rows).encode()
    par = tmp_path / ("ch4.par.bz2" if packed else "ch4.par")
    par.write_bytes(bz2.compress(text) if packed else text)
    temperatures = np.array([296.0, 1500.0, 4500.0])
    out = lines.sum_hitran("CH4", par, methane_partition_file(tmp_path / "q.pf"), temperatures, tmp_path / "ch4.npz")
    with np.load(out) as f:
        got = f["strength"]
        assert (f["gas"], f["n_lines"]) == ("CH4", 5)
    want, q = {}, temperatures**1.5 * np.exp(temperatures / 900)
    for _, nu, s, energy in rows:
        boltzmann = np.exp(-C2 * energy * (1 / temperatures - 1 / 296)) * np.expm1(-C2 * nu / temperatures) / np.expm1(-C2 * nu / 296)
        want[int(nu / lines.BIN)] = want.get(int(nu / lines.BIN), 0) + s * boltzmann * q[0] / q
    assert sorted(want) == list(np.flatnonzero(got.any(1)))
    np.testing.assert_allclose(got[sorted(want)], [want[i] for i in sorted(want)], rtol=2e-5)


def test_hitran_methane_needs_a_long_partition_table(tmp_path):
    """Only for O3 the function goes on above the table; for CH4 its law would be wrong."""
    (tmp_path / "ch4.par").write_text(hitran_record(1, 1300.0, 1e-20, 100.0, molecule=6))
    table = methane_partition_file(tmp_path / "q.pf", last=2500)
    lines.sum_hitran("CH4", tmp_path / "ch4.par", table, [296.0, 2500.0], tmp_path / "ch4.npz")
    with pytest.raises(ValueError, match="partition function .* ends at 2500 K"):
        lines.sum_hitran("CH4", tmp_path / "ch4.par", table, [296.0, 2600.0], tmp_path / "ch4.npz")


@pytest.mark.parametrize(("change", "message"), [
    (lambda table: table[199:], "starts at 200 K"),
    (lambda table: table[::-1], "does not increase"),
    (lambda table: table * [1, 6], "not that of CH4"),   # O3 has 3484 at 296 K, CH4 590
])
def test_hitran_partition_table_is_checked(change, message, tmp_path):
    """The value between 2 rows is interpolated, so a table that starts too late or runs backwards gives a wrong strength."""
    (tmp_path / "ch4.par").write_text(hitran_record(1, 1300.0, 1e-20, 100.0, molecule=6))
    table = np.loadtxt(methane_partition_file(tmp_path / "q.pf"))
    np.savetxt(tmp_path / "bad.pf", change(table))
    with pytest.raises(ValueError, match=message):
        lines.sum_hitran("CH4", tmp_path / "ch4.par", tmp_path / "bad.pf", [25.0, 296.0], tmp_path / "ch4.npz")


@pytest.mark.parametrize("value", [0.0, -1.0, np.nan, np.inf])
def test_hitran_partition_function_is_positive_and_finite(value):
    """The value at 296 K is right, so only the check of the result can find the bad one at 500 K."""
    table = np.array([[200.0, 330.0], [296.0, lines.HITRAN_Q296["CH4"]], [500.0, value], [600.0, 3000.0]])
    with pytest.raises(ValueError, match="not positive and finite"):
        lines.hitran_partition_function("CH4", table, np.array([296.0, 500.0]))


@pytest.mark.parametrize(("change", "message"), [
    (lambda text: text[:-1], "160 characters"),
    (lambda text: text.replace("\n", "\r\n"), "160 characters"),
    (lambda text: text[:161] + " " + text[161:-1], "160 characters"),
    (lambda text: text.replace(" 61", " 31", 1), "another gas than CH4"),
    (lambda text: "", "no line"),
])
def test_hitran_records_are_checked(change, message, tmp_path):
    text = "".join(hitran_record(1, nu, 1e-20, 100.0, molecule=6) for nu in (1300.0, 1301.0, 1302.0))
    (tmp_path / "ch4.par").write_text(change(text), newline="")
    with pytest.raises(ValueError, match=message):
        lines.sum_hitran("CH4", tmp_path / "ch4.par", methane_partition_file(tmp_path / "q.pf"), [296.0], tmp_path / "ch4.npz")


def test_hitran_download_that_ended_early(tmp_path):
    text = "".join(hitran_record(1, 1000.0 + i / 7, 1e-20, i, molecule=6) for i in range(5000)).encode()
    (tmp_path / "ch4.par.bz2").write_bytes(bz2.compress(text)[:-2000])
    with pytest.raises(EOFError):
        lines.sum_hitran("CH4", tmp_path / "ch4.par.bz2", methane_partition_file(tmp_path / "q.pf"), [296.0], tmp_path / "ch4.npz")


def store_sums(path, strength, temperatures, gas="CH4", source="ExoMol-MM"):
    np.savez(path, strength=np.float32(strength), temperatures=temperatures, n_lines=len(strength), gas=gas, source=source)
    return path


def test_join_moves_from_one_list_to_the_other(tmp_path):
    """MM alone up to 1200 K and from 6800 to 12,000 cm-1; HITEMP2020 alone from 1500 K up to 6600 cm-1, and above 12,000 cm-1."""
    temperatures = np.array([300.0, 1200.0, 1300.0, 1400.0, 1500.0, 5000.0])
    n = int(13000 / lines.BIN)
    cold = store_sums(tmp_path / "cold.npz", np.full((n, 6), 1.0), temperatures)
    hot = store_sums(tmp_path / "hot.npz", np.full((n, 6), 4.0), temperatures, source="HITEMP2020")
    with np.load(lines.join_sums(cold, hot, cold)) as f:  # the result can replace the first file
        got = f["strength"][[int(nu / lines.BIN) for nu in (100, 6599, 6700, 6801, 11999, 12001)]]
        want = [[1, 1, 2, 3, 4, 4], [1, 1, 2, 3, 4, 4], [1, 1, 1.5, 2, 2.5, 2.5], [1] * 6, [1] * 6, [4] * 6]
        np.testing.assert_allclose(got, want, rtol=1e-4)
        assert f["strength"].dtype == np.float32
        np.testing.assert_array_equal(f["temperatures"], temperatures)
        assert (f["gas"], f["n_lines"], f["source"]) == ("CH4", 2 * n, lines.source("CH4"))


def test_join_takes_the_weight_at_the_centre_of_a_bin(tmp_path):
    """HITEMP2020 goes from 1 to 0 between 6600 and 6800 cm-1, so half a bin moves its weight by 2.5e-5 of the full step."""
    n = int(12001 / lines.BIN)
    exomol = store_sums(tmp_path / "exomol.npz", np.zeros((n, 1)), [1500.0])
    hitemp = store_sums(tmp_path / "hitemp.npz", np.ones((n, 1)), [1500.0], source="HITEMP2020")
    with np.load(lines.join_sums(exomol, hitemp, tmp_path / "ch4.npz")) as f:
        got = f["strength"][[round(nu / lines.BIN) for nu in (6650, 6700, 6750)], 0]
    np.testing.assert_allclose(got, (6800 - np.array([6650, 6700, 6750]) - lines.BIN / 2) / 200, rtol=0, atol=2e-7)


def test_join_needs_the_whole_second_list(tmp_path):
    """Above 12,000 cm-1 only HITEMP2020 has lines; the CH4 file of HITRAN itself ends at 11,502 cm-1."""
    strength = np.ones((int(13000 / lines.BIN), 1))
    cold = store_sums(tmp_path / "cold.npz", strength, [300.0])
    strength[int(11502 / lines.BIN):] = 0
    hot = store_sums(tmp_path / "hot.npz", strength, [300.0], source="HITEMP2020")
    with pytest.raises(ValueError, match="no line above 12000 cm-1"):
        lines.join_sums(cold, hot, tmp_path / "ch4.npz")


def test_join_keeps_the_exact_strength_of_a_single_list(tmp_path):
    """Next to a strong line of the other list, a weak strength must not change by round-off."""
    n = int(12001 / lines.BIN)
    exomol = store_sums(tmp_path / "exomol.npz", np.full((n, 2), 1e-18), [300.0, 1500.0])
    hitemp = store_sums(tmp_path / "hitemp.npz", np.full((n, 2), 3e-36), [300.0, 1500.0])
    with np.load(lines.join_sums(exomol, hitemp, tmp_path / "ch4.npz")) as f:
        np.testing.assert_array_equal(f["strength"][:3], np.float32([[1e-18, 3e-36]] * 3))


@given(st.floats(1.0, 6000.0), st.floats(1.0, 6000.0), st.floats(0.0, 11999.0))
def test_weight_of_hitemp(a, b, nu):
    low, high = sorted([a, b])
    assert 0 <= lines.hitemp_weight(low, nu) <= lines.hitemp_weight(high, nu) <= 1
    if low <= 1200 or nu >= 6800:
        assert lines.hitemp_weight(low, nu) == 0
    assert lines.hitemp_weight(low, 12000.0) == 1


@pytest.mark.parametrize(("temperatures", "gas"), [([300.0, 1500.0], "O3"), ([300.0, 1600.0], "CH4")])
def test_join_refuses_other_sums(temperatures, gas, tmp_path):
    cold = store_sums(tmp_path / "cold.npz", np.ones((3, 2)), [300.0, 1500.0])
    hot = store_sums(tmp_path / "hot.npz", np.ones((3, 2)), temperatures, gas)
    with pytest.raises(ValueError, match="gas or other temperatures"):
        lines.join_sums(cold, hot, tmp_path / "ch4.npz")


@pytest.mark.parametrize(("gas", "files", "steps"), [
    ("CO", None, ["list"]), ("O3", ("par", "q"), ["hitran"]), ("CH4", ("par", "q"), ["list", "hitran", "join"]),
    ("CO", ("par", "q"), None), ("O3", None, None), ("CH4", None, None)])
def test_sources_of_a_gas(gas, files, steps, tmp_path, monkeypatch):
    """O3 comes from HITRAN, CH4 from both kinds of lists, every other gas from ExoMol; anything else stops."""
    done, out = [], tmp_path / "x.npz"
    monkeypatch.setattr(lines, "sum_list", lambda line_list, t, path, n: done.append(("list", path)) or path)
    monkeypatch.setattr(lines, "sum_hitran", lambda name, par, q, t, path: done.append(("hitran", path)) or path)
    monkeypatch.setattr(lines, "join_sums", lambda *paths: done.append(("join", *paths)) or paths[-1])
    if steps is None:
        with pytest.raises(Exception) as caught:
            lines.sum_gas(gas, [300.0], out, 1, files)
        assert "need a file in the HITRAN format" in str(caught.value)
        assert not done
        return
    assert lines.sum_gas(gas, [300.0], out, 1, files) == out
    assert [step for step, *_ in done] == steps
    if gas == "CH4":
        (_, cold), (_, hot), joined = done
        assert (cold.name, hot.name) == ("x_MM.npz", "x_HITEMP2020.npz") and joined == ("join", cold, hot, out)
