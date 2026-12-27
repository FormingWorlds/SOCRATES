"""Sum all lines of an ExoMol list on a fine wavenumber grid, at many temperatures at once.

The strength of a line from the upper level u to the lower level l, in cm per molecule, is

    S = g_u A / (8 pi c nu^2 Q(T)) exp(-c2 E_l / T) (1 - exp(-c2 nu / T))

with the degeneracy g, the Einstein coefficient A [s-1], the wavenumber nu [cm-1], the partition
function Q and c2 = h c / k_B (e.g. Yurchenko et al. 2018, A&A 614, A131, eq. 1, doi:10.1051/0004-6361/201732531).
Every line of the list counts, also one with an uncertain position. The files are read as a stream:
no line list is stored, and a process holds one block of text and the sums of one file.
"""

import bz2
import io
import logging
import multiprocessing
import re
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix

import src.phys as phys

log = logging.getLogger("fwl."+__name__)

SERVER = "https://www.exomol.com"
BIN = 0.0125                # Width of a bin of the grid [cm-1]
N_BINS = 4_160_000          # Bins from 0 to 52,000 cm-1
C_CM = 100 * phys.c_light   # Speed of light [cm s-1]
C2 = phys.h_planck * C_CM / phys.k_B  # Second radiation constant [cm K]

READ_BYTES = 4 << 20        # Compressed data taken from the server at once
TEXT_BYTES = 150_000_000    # Text that is parsed at once
T_HITRAN = 296.0            # Temperature of the strengths in HITRAN [K]
RETRIES = 6                 # Attempts for each file
RETRY_WAIT = 30.0           # Wait before the next attempt [s], times the number of the attempt


@dataclass(frozen=True)
class LineList:
    """Name of a line list on the ExoMol server, e.g. CO2, 12C-16O2, Dozen."""

    molecule: str
    isotopologue: str
    name: str

    @property
    def page(self) -> str:
        """Web page that links all files of the list."""
        return f"{SERVER}/data/molecules/{self.molecule}/{self.isotopologue}/{self.name}/"

    def url(self, ending: str) -> str:
        """Address of the file of this list with the given ending, e.g. '.pf'."""
        return f"{SERVER}/db/{self.molecule}/{self.isotopologue}/{self.name}/{self.isotopologue}__{self.name}{ending}"


# The lists that ExoMol recommends; O3 has none there
LISTS = {
    "H2O": LineList("H2O", "1H2-16O", "POKAZATEL"),
    "H2":  LineList("H2", "1H2", "RACPPK"),
    "CO2": LineList("CO2", "12C-16O2", "Dozen"),
    "CO":  LineList("CO", "12C-16O", "4thplus"),
    "O2":  LineList("O2", "16O2", "SWYT"),
    "CH4": LineList("CH4", "12C-1H4", "MM"),
    "SO2": LineList("SO2", "32S-16O2", "ExoAmes"),
    "OCS": LineList("OCS", "16O-12C-32S", "OYT8"),
    "S2":  LineList("S2", "32S2", "Gomez"),
    "H2S": LineList("H2S", "1H2-32S", "AYT2"),
    "N2":  LineList("N2", "14N2", "WCCRMT"),
    "NH3": LineList("NH3", "14N-1H3", "CoYuTe"),
    "HCN": LineList("HCN", "1H-12C-14N", "Harris"),
}

O3_VIBRATIONS = (1103.1, 700.9, 1042.1)  # Fundamental wavenumbers of O3 [cm-1]

# Temperatures of the spectral files [K]
TEMPERATURES = [25.0, *range(100, 350, 25), *range(350, 1000, 50), *range(1000, 4100, 100), 4500.0, 5000.0]


def checked_grid(values, name: str) -> np.ndarray:
    """Return increasing, positive, finite numbers as an array; refuse anything else."""
    values = list(values)
    if not values or any(isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, np.number)) for v in values):
        raise ValueError(f"The {name} must be a list of numbers, not {values}")
    grid = np.array(values, dtype=float)
    if not np.all(np.isfinite(grid)) or grid[0] <= 0 or np.any(np.diff(grid) <= 0):
        raise ValueError(f"The {name} must be positive, finite and increasing, not {values}")
    return grid


def open_url(url: str):
    """Open a file on the server."""
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=300)


def read_levels(line_list: LineList):
    """Read the energy levels of a list.

    Returns
    -------
    energy, degeneracy : np.ndarray
        Energy [cm-1] and total degeneracy, at the number of the level. A number without a level has degeneracy 0.
    """
    with open_url(line_list.url(".states.bz2")) as f:
        table = pd.read_csv(io.BytesIO(f.read()), compression="bz2", sep=r"\s+", header=None, usecols=[0, 1, 2])
    number, values = table[0].to_numpy(), table[[1, 2]].to_numpy(float)
    energy, degeneracy = np.zeros((2, number.max() + 1))
    energy[number], degeneracy[number] = values.T
    return energy, degeneracy


def partition_function(temperatures: np.ndarray, energy: np.ndarray, degeneracy: np.ndarray, table: np.ndarray) -> np.ndarray:
    """Partition function from the table of the list, and above the table from the sum over the levels.

    Parameters
    ----------
    temperatures : np.ndarray
        Temperatures [K]
    energy, degeneracy : np.ndarray
        Energy [cm-1] and total degeneracy of the levels
    table : np.ndarray
        Temperature [K] and partition function, 1 row for each temperature

    Raises
    ------
    ValueError
        If a temperature lies above the table and the levels do not give the last value of the table within 1 %
    """
    def over_levels(t):
        return np.sum(degeneracy * np.exp(-C2 * energy / t))

    q = np.interp(temperatures, table[:, 0], table[:, 1])
    above = temperatures > table[-1, 0]
    if np.any(above):
        ratio = over_levels(table[-1, 0]) / table[-1, 1]
        if abs(ratio - 1) > 0.01:
            raise ValueError(f"The levels give {ratio:.3f} times the partition function of the table at {table[-1, 0]} K")
        q[above] = [over_levels(t) for t in temperatures[above]]
    return q


def text_blocks(url: str):
    """Yield the text of a bz2 file on the server in blocks of complete lines."""
    with open_url(url) as f:
        unpack, parts, size = bz2.BZ2Decompressor(), [], 0
        while data := f.read(READ_BYTES):
            while data:
                if unpack.eof:  # the ExoMol files consist of many bz2 streams
                    unpack = bz2.BZ2Decompressor()
                parts.append(unpack.decompress(data))
                size += len(parts[-1])
                data = unpack.unused_data
            if size > TEXT_BYTES:
                text = b"".join(parts)
                end = text.rfind(b"\n") + 1
                if end:
                    yield text[:end]
                parts, size = [text[end:]], len(text) - end
    if not unpack.eof:
        raise OSError(f"{url} ended early")
    if text := b"".join(parts):
        yield text


class LineSum:
    """Sum of g_u A exp(-c2 E_l / T) / nu for each bin and temperature; the other factors follow in `strength`."""

    def __init__(self, temperatures, energy, degeneracy, q):
        self.temperatures, self.energy, self.degeneracy, self.q = temperatures, energy, degeneracy, q
        self.population = np.exp(-C2 * energy[:, None] / temperatures).astype(np.float32)

    def add_block(self, text: bytes):
        """Return the first bin, the sums from there on, and the number of lines of a block of text."""
        table = pd.read_csv(io.BytesIO(text), sep=r"\s+", header=None, usecols=[0, 1, 2],
                            dtype={0: np.int32, 1: np.int32, 2: np.float64})
        upper, lower, einstein = (table[i].to_numpy() for i in range(3))
        n_lines, last = len(table), len(self.degeneracy) - 1
        if max(upper.max(), lower.max()) > last or np.any(self.degeneracy[upper] == 0) or np.any(self.degeneracy[lower] == 0):
            raise ValueError("A line names a level that the list does not have")
        nu = self.energy[upper] - self.energy[lower]
        keep = (nu > 0) & (nu < N_BINS * BIN)
        if not np.any(keep):
            return 0, np.zeros((0, len(self.temperatures)), np.float32), n_lines
        upper, lower, einstein, nu = upper[keep], lower[keep], einstein[keep], nu[keep]
        place = np.minimum((nu / BIN).astype(np.int64), N_BINS - 1)
        first = place.min()
        weight = (self.degeneracy[upper] * einstein / nu).astype(np.float32)
        matrix = csr_matrix((weight, (place - first, lower)), shape=(place.max() - first + 1, last + 1))
        return first, matrix @ self.population, n_lines

    def add_file(self, url: str):
        """Return the first bin, the sums from there on, and the number of lines of a file."""
        first, total, n_lines = 0, np.zeros((0, len(self.temperatures)), np.float32), 0
        for text in text_blocks(url):
            start, block, n = self.add_block(text)
            n_lines += n
            if len(total) == 0:
                first, total = start, block
            elif len(block):
                low, high = min(first, start), max(first + len(total), start + len(block))
                if (low, high) != (first, first + len(total)):
                    total = np.pad(total, ((first - low, high - first - len(total)), (0, 0)))
                    first = low
                total[start - low:start - low + len(block)] += block
        return first, total, n_lines

    def strength(self, first: int, total: np.ndarray) -> np.ndarray:
        """Strength of all lines in each bin [cm per molecule] from the sums."""
        nu = (first + np.arange(len(total)) + 0.5)[:, None] * BIN
        emission = -np.expm1(-C2 * nu / self.temperatures) / nu
        return (total * emission / (8 * np.pi * C_CM * self.q)).astype(np.float32)


_line_sum: LineSum  # set before the processes start, so that they share the table of the levels


def _sum_file(job):
    """Sum 1 file and store the result; try again after an error of the connection."""
    url, part = job
    for attempt in range(1, RETRIES + 1):
        start = time.time()
        try:
            first, total, n_lines = _line_sum.add_file(url)
            break
        except OSError as error:
            log.warning("    attempt %d at %s: %s", attempt, url, error)
            if attempt == RETRIES:
                raise
            time.sleep(RETRY_WAIT * attempt)
    partial = part.with_suffix(".tmp.npz")
    np.savez(partial, first=first, strength=_line_sum.strength(first, total), n_lines=n_lines, temperatures=_line_sum.temperatures)
    partial.rename(part)
    return part, n_lines, time.time() - start


def sum_list(line_list: LineList, temperatures, out_path, processes: int = 1) -> Path:
    """Sum all lines of a list on the grid and store the strengths.

    A second run after a stop reads only the files that are not in the folder `<name>_parts` yet.

    Parameters
    ----------
    line_list : LineList
        List on the ExoMol server
    temperatures : sequence of float
        Temperatures [K], increasing
    out_path : str or Path
        Result (.npz): `strength` in each bin at each temperature [cm per molecule], `temperatures` [K], `n_lines`
    processes : int
        Files that are read at the same time

    Returns
    -------
    Path
        `out_path`
    """
    global _line_sum
    temperatures, out_path = checked_grid(temperatures, "temperatures"), Path(out_path)
    parts = out_path.with_name(out_path.stem + "_parts")
    parts.mkdir(parents=True, exist_ok=True)

    energy, degeneracy = read_levels(line_list)
    with open_url(line_list.url(".pf")) as f:
        table = np.loadtxt(io.BytesIO(f.read()), usecols=(0, 1))
    q = partition_function(temperatures, energy, degeneracy, table)
    _line_sum = LineSum(temperatures, energy, degeneracy, q)
    log.info("%s: %d levels up to %.0f cm-1", line_list, np.count_nonzero(degeneracy), energy.max())

    name = f"{line_list.isotopologue}__{line_list.name}"
    with open_url(line_list.page) as f:
        names = sorted(set(re.findall(rf"{re.escape(name)}(?:__[^\"/<> ]*)?\.trans\.bz2", f.read().decode())))
    if not names:
        raise OSError(f"No transition files on {line_list.page}")
    folder = line_list.url("").rsplit("/", 1)[0]
    todo = [(f"{folder}/{name}", parts / (name + ".npz")) for name in names if not (parts / (name + ".npz")).exists()]
    with multiprocessing.get_context("fork").Pool(processes) as pool:
        for i, (part, n_lines, seconds) in enumerate(pool.imap_unordered(_sum_file, todo, chunksize=1)):
            log.info("    %d of %d: %s, %d lines, %.0f s", i + 1, len(todo), part.stem, n_lines, seconds)

    total, n_lines = np.zeros((N_BINS, len(temperatures)), np.float32), 0
    for name in names:
        with np.load(parts / (name + ".npz")) as part:
            if not np.array_equal(part["temperatures"], temperatures):
                raise ValueError(f"{parts / name} holds other temperatures; use another folder")
            total[part["first"]:part["first"] + len(part["strength"])] += part["strength"]
            n_lines += int(part["n_lines"])
    np.savez(out_path, strength=total, temperatures=temperatures, n_lines=n_lines)
    log.info("%s: %d lines in %d files", line_list, n_lines, len(names))
    return out_path


def sum_hitran(par_path, q_path, vibrations, temperatures, out_path) -> Path:
    """Sum the lines of a HITRAN .par file; the form of the result is that of `sum_list`.

    The strength at a temperature follows from the strength at 296 K (https://hitran.org/docs/definitions-and-units/, eq. 4).
    It holds the natural abundance of each isotopologue; all of them use the partition function of the main one.

    Parameters
    ----------
    par_path : str or Path
        Lines in the format of 160 characters
    q_path : str or Path
        Temperature [K] and partition function of the main isotopologue, e.g. https://hitran.org/data/Q/q16.txt for O3
    vibrations : sequence of float
        Fundamental wavenumbers of the gas [cm-1], for harmonic oscillators and a rigid rotor above the end of the table
    temperatures : sequence of float
        Temperatures [K], increasing
    out_path : str or Path
        Result (.npz)
    """
    temperatures = checked_grid(temperatures, "temperatures")
    nu, reference, energy = np.genfromtxt(par_path, delimiter=[3, 12, 10, 10, 10, 10], usecols=(1, 2, 5), unpack=True, encoding="latin1")
    table = np.loadtxt(q_path)

    def partition(t):
        inside = np.minimum(t, table[-1, 0])
        modes = np.array(vibrations)[:, None]
        growth = np.prod(np.expm1(-C2 * modes / inside) / np.expm1(-C2 * modes / t), axis=0)
        return np.interp(inside, table[:, 0], table[:, 1]) * (t / inside) ** 1.5 * growth

    q_ratio = partition(np.array([T_HITRAN])) / partition(temperatures)
    place = (nu / BIN).astype(np.int64)
    total = np.zeros((N_BINS, len(temperatures)), np.float32)
    for j, t in enumerate(temperatures):
        boltzmann = np.exp(-C2 * energy * (1 / t - 1 / T_HITRAN)) * np.expm1(-C2 * nu / t) / np.expm1(-C2 * nu / T_HITRAN)
        total[:, j] = np.bincount(place, reference * boltzmann * q_ratio[j], N_BINS)
    np.savez(out_path, strength=total, temperatures=temperatures, n_lines=len(nu))
    log.info("%s: %d lines", par_path, len(nu))
    return Path(out_path)
