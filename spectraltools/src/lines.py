"""Sum all lines of an ExoMol list on a fine wavenumber grid, at many temperatures at once.

The strength of a line from the upper level u to the lower level l, in cm per molecule, is

    S = g_u A / (8 pi c nu^2 Q(T)) exp(-c2 E_l / T) (1 - exp(-c2 nu / T))

with the degeneracy g, the Einstein coefficient A [s-1], the wavenumber nu [cm-1], the partition
function Q and c2 = h c / k_B (e.g. Yurchenko et al. 2018, A&A 614, A131, eq. 1, doi:10.1051/0004-6361/201732531).
Every line of the list counts, also one with an uncertain position. The files are read as a stream:
no line list is stored, and a process holds one block of text and the sums of one file.
"""

import bz2
import hashlib
import http.client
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

HITRAN_LISTS = {"O3": "HITRAN", "CH4": "HITEMP2020"}  # Lists in the format of HITRAN; CH4 has both kinds
HITRAN_NUMBERS = {"O3": 3, "CH4": 6}
HITRAN_Q296 = {"O3": 3480, "CH4": 590}  # Partition function of the main isotopologue at 296 K
HITRAN_RECORD = np.dtype({"names": ["molecule", "nu", "strength", "energy", "end"], "formats": ["S2", "S12", "S10", "S10", "S1"],
                          "offsets": [0, 3, 15, 45, 160], "itemsize": 161})
HITRAN_RECORDS = 500_000                 # Lines that are parsed at once
O3_VIBRATIONS = (1103.1, 700.9, 1042.1)  # Fundamental wavenumbers of O3 [cm-1]
HITEMP_KELVIN = (1200.0, 1500.0)         # CH4: ExoMol list up to the first temperature, HITEMP2020 from the second [K]
HITEMP_RED = (6600.0, 6800.0)            # HITEMP2020 is complete at 2000 K up to the first; the ExoMol list from the second [cm-1]
MM_END = 12000.0                         # The ExoMol list of CH4 has no line above it [cm-1]

# Temperatures of the spectral files [K]
TEMPERATURES = [25.0, *range(100, 350, 25), *range(350, 1000, 50), *range(1000, 4100, 100), 4500.0, 5000.0]


def checked_grid(values, name: str) -> np.ndarray:
    """Return increasing, positive, finite numbers as an array; refuse anything else."""
    values = list(values)
    if not values or any(isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, np.integer, np.floating)) for v in values):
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

    Raises
    ------
    ValueError
        If a level has no finite energy or degeneracy
    """
    with open_url(line_list.url(".states.bz2")) as f:
        table = pd.read_csv(io.BytesIO(f.read()), compression="bz2", sep=r"\s+", header=None, usecols=[0, 1, 2])
    number, values = table[0].to_numpy(), table[[1, 2]].to_numpy(float)
    if not np.all(np.isfinite(values)):
        raise ValueError(f"{line_list} has a level without a finite energy or degeneracy")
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
        If a value is not positive and finite, or if a temperature lies above the table and the levels do not give the last
        value of the table within 1 %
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
    if not (q.min() > 0 and q.max() < np.inf):
        raise ValueError(f"The partition function is not positive and finite: {q}")
    return q


def text_blocks(url: str):
    """Yield the text of a bz2 file on the server in blocks of complete lines."""
    with open_url(url) as f:
        unpack, parts, size, missing = bz2.BZ2Decompressor(), [], 0, int(f.headers.get("Content-Length") or 0)
        while data := f.read(READ_BYTES):
            missing -= len(data)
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
    if missing > 0 or not unpack.eof:  # the file can stop exactly between 2 streams
        raise OSError(f"{url} ended early")
    if text := b"".join(parts):
        yield text


class LineSum:
    """Sum of g_u A exp(-c2 E_l / T) / nu for each bin and temperature; the other factors follow in `strength`."""

    def __init__(self, temperatures, energy, degeneracy, q):
        self.temperatures, self.energy, self.degeneracy, self.q = temperatures, energy, degeneracy, q
        self.population = np.exp(-C2 * energy[:, None] / temperatures).astype(np.float32)
        self.digest = hashlib.sha256(b"".join(x.tobytes() for x in (temperatures, energy, degeneracy, q))).hexdigest()

    def add_block(self, text: bytes):
        """Return the first bin, the sums from there on, and the number of lines of a block of text.

        A line whose levels give no positive wavenumber counts, but adds nothing: ExoMol replaces energies by measured ones.
        """
        table = pd.read_csv(io.BytesIO(text), sep=r"\s+", header=None, usecols=[0, 1, 2],
                            dtype={0: np.int32, 1: np.int32, 2: np.float64})
        upper, lower, einstein = (table[i].to_numpy() for i in range(3))
        n_lines, last = len(table), len(self.degeneracy) - 1
        if (min(upper.min(), lower.min()) < 0 or max(upper.max(), lower.max()) > last or not (einstein.min() >= 0 and einstein.max() < np.inf)
                or np.any(self.degeneracy[upper] == 0) or np.any(self.degeneracy[lower] == 0)):
            raise ValueError("A line has an invalid coefficient, or names a level that the list does not have")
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
        except (OSError, http.client.HTTPException) as error:
            log.warning("    attempt %d at %s: %s", attempt, url, error)
            if attempt == RETRIES:
                raise
            time.sleep(RETRY_WAIT * attempt)
    partial = part.with_suffix(".tmp.npz")
    np.savez(partial, first=first, strength=_line_sum.strength(first, total), n_lines=n_lines, digest=_line_sum.digest)
    partial.rename(part)
    return part, n_lines, time.time() - start


def stated_number(text: bytes, name: str) -> int:
    """Number in a line `<number>  # <name>` of the .def file of a list."""
    if not (found := re.search(rf"^[ \t]*(\d+)[ \t]*#[ \t]*{re.escape(name)}".encode(), text, re.MULTILINE)):
        raise ValueError(f"The .def file has no valid line '{name}'")
    return int(found[1])


def sum_list(line_list: LineList, temperatures, out_path, processes: int = 1) -> Path:
    """Sum all lines of a list on the grid and store the strengths.

    A second run after a stop reads only the files that are not in the folder `<name>_parts` yet. It does not see that the
    server has a new version of a file that it has read.

    Parameters
    ----------
    line_list : LineList
        List on the ExoMol server
    temperatures : sequence of float
        Temperatures [K], increasing
    out_path : str or Path
        Result (.npz): `strength` in each bin at each temperature [cm per molecule], `temperatures` [K], `n_lines`, `gas`, `source`
    processes : int
        Files that are read at the same time

    Returns
    -------
    Path
        `out_path`

    Raises
    ------
    ValueError
        If the server lists no file or fewer files than the .def file of the list states, if the files hold fewer lines or
        10 % more, or if a part of an earlier run belongs to other temperatures, levels or partition function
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
    with open_url(line_list.url(".def")) as f:
        stated = f.read()
    n_files, expected = stated_number(stated, "No. of transition files"), stated_number(stated, "Total number of transitions")
    if len(names) < max(n_files, 1):
        raise ValueError(f"{line_list.page} lists only {len(names)} of {n_files} files")
    folder, todo = line_list.url("").rsplit("/", 1)[0], []
    for name in names:
        part = parts / (name + ".npz")
        if not part.exists():
            todo.append((f"{folder}/{name}", part))
        elif np.load(part)["digest"] != _line_sum.digest:
            raise ValueError(f"{part} belongs to other temperatures, levels or partition function; use another folder")
    with multiprocessing.get_context("fork").Pool(processes) as pool:
        for i, (part, n_lines, seconds) in enumerate(pool.imap_unordered(_sum_file, todo, chunksize=1)):
            log.info("    %d of %d: %s, %d lines, %.0f s", i + 1, len(todo), part.stem, n_lines, seconds)

    total, n_lines = np.zeros((N_BINS, len(temperatures)), np.float32), 0
    for name in names:
        with np.load(parts / (name + ".npz")) as part:
            first, strength = part["first"], part["strength"]
            total[first:first + len(strength)] += strength
            n_lines += int(part["n_lines"])
    log.info("%s: %d lines in %d files, of %d", line_list, n_lines, len(names), expected)
    if not expected <= n_lines <= 1.1 * expected:  # ExoMol rounds some of these numbers down, that of SO2 by 7 %
        raise ValueError(f"{line_list} gave {n_lines} of {expected} lines")
    np.savez(out_path, strength=total, temperatures=temperatures, n_lines=n_lines, gas=line_list.molecule, source=f"ExoMol-{line_list.name}")
    return out_path


def hitran_blocks(path):
    """Yield the lines of a HITRAN .par file, plain or .bz2, in blocks."""
    with (bz2.open if str(path).endswith(".bz2") else open)(path, "rb") as f:
        while data := f.read(HITRAN_RECORDS * HITRAN_RECORD.itemsize):
            if len(data) % HITRAN_RECORD.itemsize or np.any((block := np.frombuffer(data, HITRAN_RECORD))["end"] != b"\n"):
                raise ValueError(f"{path} has a line that is not 160 characters long")
            yield block


def hitran_partition_function(gas: str, table: np.ndarray, temperatures: np.ndarray) -> np.ndarray:
    """Partition function from a table; above it, that of O3 grows like that of harmonic oscillators and a rigid rotor.

    Raises
    ------
    ValueError
        If the table belongs to another gas, does not increase in temperature, or does not cover the temperatures (that of O3
        can end below the highest one), or if a value is not positive and finite
    """
    first, last = table[0, 0], table[-1, 0]
    if np.any(np.diff(table[:, 0]) <= 0):
        raise ValueError(f"The temperature in the partition function of {gas} does not increase")
    if temperatures.min() < first:
        raise ValueError(f"The partition function of {gas} starts at {first:g} K")
    if not abs(np.interp(T_HITRAN, table[:, 0], table[:, 1]) / HITRAN_Q296[gas] - 1) < 0.05:
        raise ValueError(f"The partition function is not that of {gas}, which has the value {HITRAN_Q296[gas]} at {T_HITRAN:g} K")
    if gas != "O3" and temperatures.max() > last:
        raise ValueError(f"The partition function of {gas} ends at {last:g} K")
    inside = np.minimum(temperatures, last)
    modes = np.array(O3_VIBRATIONS)[:, None]
    growth = np.prod(np.expm1(-C2 * modes / inside) / np.expm1(-C2 * modes / temperatures), axis=0)
    q = np.interp(inside, table[:, 0], table[:, 1]) * (temperatures / inside) ** 1.5 * growth
    if not (q.min() > 0 and q.max() < np.inf):
        raise ValueError(f"The partition function of {gas} is not positive and finite: {q}")
    return q


def sum_hitran(gas: str, par_path, q_path, temperatures, out_path) -> Path:
    """Sum the lines of O3 or CH4 in a HITRAN .par file; the form of the result is that of `sum_list`.

    The strength at a temperature follows from the strength at 296 K (https://hitran.org/docs/definitions-and-units/, eq. 4).
    It holds the natural abundance of each isotopologue; all of them use the partition function of the main one.

    Parameters
    ----------
    gas : str
        O3 or CH4
    par_path : str or Path
        Lines in the format of 160 characters, plain or compressed (.bz2)
    q_path : str or Path
        Temperature [K] and partition function of the main isotopologue, 1 row for each temperature. O3:
        https://hitran.org/data/Q/q16.txt; CH4: the .pf file of its ExoMol list, so that both lists use the same function
    temperatures : sequence of float
        Temperatures [K], increasing
    out_path : str or Path
        Result (.npz)

    Raises
    ------
    ValueError
        If the file has no line, a line of another length or gas, or an invalid number, or if the partition function is invalid
    """
    temperatures = checked_grid(temperatures, "temperatures")
    q_reference, *q = hitran_partition_function(gas, np.loadtxt(q_path), np.array([T_HITRAN, *temperatures]))
    total, n_lines = np.zeros((N_BINS, len(temperatures)), np.float32), 0
    for block in hitran_blocks(par_path):
        nu, reference, energy = (block[name].astype(float) for name in ("nu", "strength", "energy"))
        if np.any(block["molecule"].astype(int) != HITRAN_NUMBERS[gas]) or not nu.min() > 0 or not nu.max() < N_BINS * BIN:
            raise ValueError(f"{par_path} has a line of another gas than {gas}, or outside 0 to {N_BINS * BIN:.0f} cm-1")
        if not (reference.min() >= 0 and reference.max() < np.inf and energy.min() >= 0 and energy.max() < np.inf):
            raise ValueError(f"{par_path} has a line with an invalid strength or energy")
        place = (nu / BIN).astype(np.int64)
        first = place.min()
        part = total[first:place.max() + 1]
        for j, t in enumerate(temperatures):
            boltzmann = np.exp(-C2 * energy * (1 / t - 1 / T_HITRAN)) * np.expm1(-C2 * nu / t) / np.expm1(-C2 * nu / T_HITRAN)
            part[:, j] += np.bincount(place - first, reference * boltzmann * q_reference / q[j], len(part))
        n_lines += len(block)
    if n_lines == 0:
        raise ValueError(f"{par_path} has no line")
    np.savez(out_path, strength=total, temperatures=temperatures, n_lines=n_lines, gas=gas, source=HITRAN_LISTS[gas])
    log.info("%s: %d lines", par_path, n_lines)
    return Path(out_path)


def hitemp_weight(temperature: float, nu: np.ndarray) -> np.ndarray:
    """Weight of HITEMP2020 against the ExoMol list of CH4, at a temperature [K] and wavenumbers [cm-1].

    HITEMP2020 has more lines of hot gas, but above 6600 cm-1 only up to 1800 K (Hargreaves et al. 2020, ApJS 247, 55, table 1).
    The weight moves in a straight line between the borders. Above 12,000 cm-1 HITEMP2020 is the only list.
    """
    (cold, hot), (red, blue) = HITEMP_KELVIN, HITEMP_RED
    both = np.clip((temperature - cold) / (hot - cold), 0, 1) * np.clip((blue - nu) / (blue - red), 0, 1)
    return np.where(nu >= MM_END, 1, both)


def join_sums(exomol_path, hitemp_path, out_path) -> Path:
    """Join the sums of the 2 lists of CH4 with `hitemp_weight`; all files have the form of `sum_list`.

    Raises
    ------
    ValueError
        If the files hold other gases or temperatures, or if the second one has no line where it is the only list
    """
    with np.load(exomol_path) as exomol, np.load(hitemp_path) as hitemp:
        if exomol["gas"] != hitemp["gas"] or not np.array_equal(exomol["temperatures"], hitemp["temperatures"]):
            raise ValueError(f"{exomol_path} and {hitemp_path} hold another gas or other temperatures")
        gas, temperatures, n_lines = str(exomol["gas"]), exomol["temperatures"], int(exomol["n_lines"] + hitemp["n_lines"])
        strength, other, lists = exomol["strength"], hitemp["strength"], f"{exomol['source']}+{hitemp['source']}"
    nu = (np.arange(len(strength)) + 0.5) * BIN
    if not other[nu >= MM_END].any():
        raise ValueError(f"{hitemp_path} has no line above {MM_END:.0f} cm-1, so it is not the whole list")
    for j, t in enumerate(temperatures):
        weight = hitemp_weight(t, nu)
        strength[:, j] = (1 - weight) * strength[:, j] + weight * other[:, j]
    np.savez(out_path, strength=strength, temperatures=temperatures, n_lines=n_lines, gas=gas, source=lists)
    return Path(out_path)


def source(gas: str) -> str:
    """Names of the lists of a gas, e.g. ExoMol-MM+HITEMP2020."""
    exomol = [f"ExoMol-{LISTS[gas].name}"] if gas in LISTS else []
    hitran = [HITRAN_LISTS[gas]] if gas in HITRAN_LISTS else []
    return "+".join(exomol + hitran)


def sum_gas(gas: str, temperatures, out_path, processes: int = 1, hitran=None) -> Path:
    """Sum all lines of a gas from its lists: ExoMol, HITRAN for O3, or both for CH4.

    Parameters
    ----------
    gas : str
        Key of `LISTS` or `HITRAN_LISTS`
    temperatures : sequence of float
        Temperatures [K], increasing
    out_path : str or Path
        Result (.npz); the 2 lists of CH4 also leave their own sums next to it
    processes : int
        Files of the ExoMol list that are read at the same time
    hitran : tuple of str or Path
        Line file and partition function for `sum_hitran`, for O3 and CH4 only

    Raises
    ------
    ValueError
        If `hitran` is missing for O3 or CH4, or given for another gas
    """
    if (gas in HITRAN_LISTS) != (hitran is not None):
        raise ValueError(f"{' and '.join(HITRAN_LISTS)} need a file in the HITRAN format, the other gases have none")
    out_path = Path(out_path)
    if gas not in HITRAN_LISTS:
        return sum_list(LISTS[gas], temperatures, out_path, processes)
    if gas not in LISTS:
        return sum_hitran(gas, *hitran, temperatures, out_path)
    exomol = sum_list(LISTS[gas], temperatures, out_path.with_name(f"{out_path.stem}_{LISTS[gas].name}.npz"), processes)
    hitemp = sum_hitran(gas, *hitran, temperatures, out_path.with_name(f"{out_path.stem}_{HITRAN_LISTS[gas]}.npz"))
    return join_sums(exomol, hitemp, out_path)
