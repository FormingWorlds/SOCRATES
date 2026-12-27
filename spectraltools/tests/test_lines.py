"""Line sum of an ExoMol list: strength of each line, partition function, reading as a stream."""
import bz2
import io

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

import src.lines as lines

TEMPERATURES = np.array([25.0, 296.0, 1000.0, 5000.0])
C2 = 1.438776877  # h c / k [cm K], CODATA 2018
C_CM = 2.99792458e10  # speed of light [cm s-1]


class FakeServer:
    """Serve files from memory and count how often each one is opened."""

    def __init__(self, files):
        self.files = files
        self.opened = []

    def __call__(self, url):
        name = url.split("/")[-1]
        self.opened.append(name)
        return io.BytesIO(self.files[name])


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
    server = FakeServer({
        "X__L.states.bz2": bz2.compress(level_text(energy, degeneracy).encode()),
        "X__L.pf": "".join(f"{t:8.1f} {1.0002 * v:15.6f}\n" for t, v in zip(temperature, q)).encode(),
        "X__L__a.trans.bz2": bz2.compress(text[: cut[0]]),
        "X__L__b.trans.bz2": bz2.compress(text[cut[0] : cut[1] - 7]) + bz2.compress(text[cut[1] - 7 : cut[2]]) + bz2.compress(text[cut[2] :]),
        "": b'<a href="/db/M/X/L/X__L__a.trans.bz2">a</a> <a href="/db/M/X/L/X__L__b.trans.bz2">b</a>',
    })
    monkeypatch.setattr(lines, "open_url", server)
    return server


LIST = lines.LineList("M", "X", "L")


def expected_sum(small_list):
    """Direct sum with the partition function that the program must use: table to 2,000 K, levels above."""
    energy, degeneracy, *_ = small_list
    q = (degeneracy * np.exp(-C2 * energy / TEMPERATURES[:, None])).sum(1)
    q[TEMPERATURES <= 2000] *= 1.0002
    return direct_sum(*small_list, q, lines.N_BINS)


def test_sum_equals_direct_sum(small_list, served, tmp_path):
    out = lines.sum_list(LIST, TEMPERATURES, tmp_path / "x.npy", processes=1)
    got, want = np.load(out), expected_sum(small_list)
    assert got.shape == (lines.N_BINS, len(TEMPERATURES)) and got.dtype == np.float32
    assert np.count_nonzero(want[:, 2]) > 150
    # 32-bit numbers keep 1e-7 and the stimulated emission at the centre of a bin at most 2e-4 in cold gas
    np.testing.assert_allclose(got, want, rtol=3e-4, atol=1e-36)
    warm = want[:, 1:] > 1e-36
    np.testing.assert_allclose(got[:, 1:][warm], want[:, 1:][warm], rtol=2e-5)


def test_blocks_do_not_change_the_sum(small_list, served, tmp_path, monkeypatch):
    whole = np.load(lines.sum_list(LIST, TEMPERATURES, tmp_path / "whole.npy", processes=1))
    monkeypatch.setattr(lines, "READ_BYTES", 37)
    monkeypatch.setattr(lines, "TEXT_BYTES", 200)
    pieces = np.load(lines.sum_list(LIST, TEMPERATURES, tmp_path / "pieces.npy", processes=1))
    np.testing.assert_allclose(pieces, whole, rtol=1e-6)


def test_processes_do_not_change_the_sum(served, tmp_path):
    one = np.load(lines.sum_list(LIST, TEMPERATURES, tmp_path / "one.npy", processes=1))
    two = np.load(lines.sum_list(LIST, TEMPERATURES, tmp_path / "two.npy", processes=2))
    np.testing.assert_array_equal(one, two)


def test_second_run_reads_only_the_missing_file(served, tmp_path):
    first = np.load(lines.sum_list(LIST, TEMPERATURES, tmp_path / "x.npy", processes=1))
    (tmp_path / "x_parts" / "X__L__b.trans.bz2.npz").unlink()
    served.opened.clear()
    again = np.load(lines.sum_list(LIST, TEMPERATURES, tmp_path / "x.npy", processes=1))
    assert [f for f in served.opened if "trans" in f] == ["X__L__b.trans.bz2"]
    np.testing.assert_array_equal(first, again)


def test_parts_of_another_temperature_grid_are_refused(served, tmp_path):
    lines.sum_list(LIST, TEMPERATURES, tmp_path / "x.npy", processes=1)
    with pytest.raises(ValueError, match="temperature"):
        lines.sum_list(LIST, TEMPERATURES + 1, tmp_path / "x.npy", processes=1)


def test_short_file_is_refused(served, tmp_path, monkeypatch):
    monkeypatch.setattr(lines, "RETRIES", 1)
    served.files["X__L__a.trans.bz2"] = served.files["X__L__a.trans.bz2"][:-40]
    with pytest.raises(OSError, match="ended early"):
        lines.sum_list(LIST, TEMPERATURES, tmp_path / "x.npy", processes=1)


def test_broken_connection_is_tried_again(small_list, served, tmp_path, monkeypatch):
    monkeypatch.setattr(lines, "RETRY_WAIT", 0.0)
    failures = iter([True, True, False])

    def unreliable(url):
        if url.endswith("a.trans.bz2") and next(failures, False):
            raise OSError("connection reset")
        return served(url)

    monkeypatch.setattr(lines, "open_url", unreliable)
    got = np.load(lines.sum_list(LIST, TEMPERATURES, tmp_path / "x.npy", processes=1))
    np.testing.assert_allclose(got.sum(0), expected_sum(small_list).sum(0), rtol=2e-4)


def test_unknown_level_is_refused(served, tmp_path):
    served.files["X__L__a.trans.bz2"] = bz2.compress(transition_text([41], [1], [1.0]).encode())
    with pytest.raises(ValueError, match="level"):
        lines.sum_list(LIST, TEMPERATURES, tmp_path / "x.npy", processes=1)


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


def test_partition_function_refuses_levels_that_do_not_match_the_table():
    energy, degeneracy = np.array([50000.0]), np.array([3.0])  # no ground state, as in the N2 list
    table = np.c_[np.arange(1.0, 1001.0), np.linspace(6, 1600, 1000)]
    inside = lines.partition_function(np.array([500.0]), energy, degeneracy, table)
    np.testing.assert_allclose(inside, np.interp(500, table[:, 0], table[:, 1]))
    with pytest.raises(ValueError, match="partition function"):
        lines.partition_function(np.array([500.0, 1500.0]), energy, degeneracy, table)


@settings(max_examples=60, deadline=None)
@given(st.lists(st.one_of(st.floats(), st.booleans(), st.integers(-10, 6000), st.just("300")), min_size=0, max_size=4))
def test_temperature_grid_is_checked(values):
    good = len(values) > 0 and all(type(v) in (int, float) and np.isfinite(v) and v > 0 for v in values)
    good = good and all(b > a for a, b in zip(values, values[1:]))
    if good:
        np.testing.assert_array_equal(lines.checked_grid(values, "temperatures"), np.array(values, float))
    else:
        with pytest.raises(ValueError, match="temperatures"):
            lines.checked_grid(values, "temperatures")
