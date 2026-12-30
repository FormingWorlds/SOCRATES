"""Turn the line sums of a gas into cross-sections with pressure and Doppler widths.

For a line with full wings, multiply the Lorentz profile by chi and zeta. The factor chi
depends on the distance from the centre. It also depends on the side of a CO line, the
temperature for CH4 and CO2, and the band for CO2. The factor

    zeta = 1 + A y^2 / (d^2 + y^2)

restores unit area on the padded grid (Brodbeck et al. 1994, Eqs. 3 and 4). Here d is the
distance from the centre and y the half width, both in cm-1. The sum sets A for
each combination of y and chi.
Cut lines of O3 and the cold part of the steam profile do not have this normalisation.

At fixed temperature the absorption per molecule in the far wing is nearly proportional to
density while the line is narrow. For SO2 at 1000 K and d = 100 cm-1, absorption per bar
differs by less than 1% from the dilute limit up to 100 bar. It reaches 1.57 times the
dilute limit at 1000 bar and 0.27 times at 10000 bar. Absorption per molecule increases by
a factor of 27 from 100 to 10000 bar. The pressure range depends on the gas, d and
temperature.

Steam at or below 400 K follows the MT_CKD convention for self absorption (Mlawer et al.
2023, JQSRT 306, 108645, Sect. 2). The line ends at 25 cm-1. At all smaller distances the
profile is lower by the contribution of water-water collisions at 25 cm-1. The self
continuum includes this contribution. The contribution from collisions with other gases
stays in the line because the file has no air continuum.
At and above 500 K the lines have full wings and the continuum is zero. The weights vary
linearly with temperature between 400 and 500 K.
"""

import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
from scipy import fft
from scipy.special import ndtr

import src.netcdf as netcdf
import src.phys as phys
from src.lines import BIN, checked_grid

log = logging.getLogger("fwl."+__name__)

ATM = 1.01325          # Standard atmosphere [bar]
T_REF = 296.0          # Reference temperature of the half widths [K]
STEP = 2 * BIN         # Distance of the points of the cross-sections [cm-1]
WATER_COLD = 400.0     # Below this temperature [K] steam has the MT_CKD continuum and lines of 25 cm-1
WATER_HOT = 500.0      # Above this temperature [K] steam has full wings and no continuum
WATER_CUT = 25.0       # End of a line of cold steam [cm-1]
OZONE_CUT = 40.0       # End of a line of O3 [cm-1]
GAS_FRACTIONS = {"H2O": (0.0, 0.1, 1.0)}  # Mole fractions of the gas for which the widths of a mixture are tabulated


@dataclass(frozen=True)
class Gas:
    """Molar mass [g mol-1], half widths at 296 K [cm-1 atm-1], their exponent of temperature, and the law of the wing."""

    molar_mass: float
    width: float                 # in its own gas; of a trace gas in air
    exponent: float
    wing: str = "exp"            # exp: exp(-d / length); co2, co, ch4: fitted factors; water; cut: ends at 40 cm-1
    length: float = 40.0         # [cm-1]
    foreign_width: float = None  # in other gases, where the table has an axis for the gas fraction


# Molar masses as in gas_list_pcf.F90, in the order of the gases of the PROTEUS spectral files.
# Widths: mean of the self widths of HITRAN2016 at 296 K, weighted with the strength of the lines, where no source is named.
# O3, NH3 and HCN are trace gases: they have the same mean of the widths in air.
GASES = {
    "H2O": Gas(18.0153, 0.400, 0.70, "water", 600.0, foreign_width=0.10),  # ExoMol self file; other gases: 0.06 to 0.13
    # Avetisov et al. (2019), Table 1, doi:10.3390/s19235313, quote Wcisło et al. for S(1) (1-0).
    # The Wcisło width of 0.0019(1) cm-1 atm-1 at 315 K gives 0.0020 at 296 K with the model exponent 0.90.
    # Avetisov et al. measure 0.0024(3) at 296 K.
    "H2":  Gas(2.01588, 0.002, 0.90),        # Rotational Raman widths: Herring et al. (1986)
    "CO2": Gas(44.0100, 0.094, 0.68, "co2"),  # ExoMol self file
    "CO":  Gas(28.0106, 0.067, 0.73, "co"),   # exponent: Devi et al. 2012, doi:10.1016/j.jqsrt.2012.02.010
    "O2":  Gas(31.9988, 0.048, 0.79),        # exponent: Drouin et al. 2017, doi:10.1016/j.jqsrt.2016.03.037
    "O3":  Gas(47.9982, 0.076, 0.74, "cut"),  # in air
    "CH4": Gas(16.0430, 0.076, 0.84, "ch4"),  # exponent: Richard et al. 2023, arXiv:2307.00810
    "SO2": Gas(64.0628, 0.414, 0.85),        # exponent: Suleiman et al. 1996, doi:10.1029/95JE03728 (in CO2)
    "OCS": Gas(60.0750, 0.159, 0.66),        # exponent: Jellali et al. 2016, doi:10.1016/j.jms.2016.08.014
    "S2":  Gas(64.1300, 0.07, 0.50),         # no measurement; default values of ExoMol
    "H2S": Gas(34.0810, 0.159, 0.75),        # exponent: that of air in HITRAN2016
    "N2":  Gas(28.0134, 0.047, 0.53),        # exponent: Kliewer et al. 2012, doi:10.1007/s00340-012-5037-2
    "NH3": Gas(17.0306, 0.090, 0.72),        # in air
    "HCN": Gas(27.0253, 0.107, 0.80),        # in air
}


class Grid:
    """Bins of the line sum, and the distance between bins on the longer grid of the Fourier transform."""

    def __init__(self, n: int, reach: float = 20000.0):
        self.n = n
        self.nu = (np.arange(n) + 0.5) * BIN                              # Centre of each bin [cm-1]
        self.padded = fft.next_fast_len(n + int(reach / BIN), real=True)  # Room for wings beyond both ends
        k = np.arange(self.padded)
        self.offset = np.where(k <= self.padded // 2, k, k - self.padded) * BIN  # Distance, negative on the red side [cm-1]
        self.distance = np.abs(self.offset)


def half_width(gas: Gas, pressure: float, temperature: float, fraction: float) -> float:
    """Pressure half width [cm-1] at a pressure [bar], a temperature [K] and a mole fraction of the gas."""
    foreign = gas.width if gas.foreign_width is None else gas.foreign_width
    return (gas.width * fraction + foreign * (1 - fraction)) * pressure / ATM * (T_REF / temperature) ** gas.exponent


def lorentz(distance: np.ndarray, y: float) -> np.ndarray:
    """Part of a Lorentz line of half width y in each bin; the same as the difference of 2 arctan, without its loss of digits."""
    return np.arctan2(BIN * y, y**2 + distance**2 - BIN**2 / 4) / np.pi


def restore_strength(shape: np.ndarray, distance: np.ndarray, y: float) -> np.ndarray:
    """Multiply a shape by zeta (Brodbeck et al. 1994, eq. 3), so that its sum is 1."""
    near = y**2 / (distance**2 + y**2)
    return shape * (1 + (1 - shape.sum()) / (shape * near).sum() * near)


def co2_band(nu: np.ndarray) -> np.ndarray:
    """Band of Chaverot et al. (2025) whose factors a CO2 line uses: 0 = 15 um, 1 = 4.3 um and its overtones, 2 = 2.7 um."""
    return np.select([nu < 1800, (nu >= 3200) & (nu < 4300)], [0, 2], 1)


def chi_co2(distance: np.ndarray, temperature: float, band: int) -> np.ndarray:
    """Far-wing factor of CO2 in CO2 (Chaverot et al. 2025, arXiv:2508.18049, tables 1 to 3), held at 200 and 750 K.

    B = alpha + beta exp(-gamma T) [cm] is the slope of ln(chi) between the borders s1, s2, s3 [cm-1].
    """
    (s1, s2, s3), (a1, b1, g1), (a2, b2, g2), slope3 = [
        ((3, 30, 150), (0.085, 1.962, 0.02), (0.0185, 0, 0), 0.011),
        ((3, 50, 220), (0.055, -0.11, 0.008), (0.021, 0.08, 0.0095), 0.01),
        ((3, 120, 300), (0.034, -0.4, 0.0162), (0.016, 2174.3, 0.057), 0.01)][band]
    t = min(max(temperature, 200.0), 750.0)
    slope1, slope2 = a1 + b1 * np.exp(-g1 * t), a2 + b2 * np.exp(-g2 * t)
    return np.exp(-slope1 * (np.clip(distance, s1, s2) - s1) - slope2 * (np.clip(distance, s2, s3) - s2)
                  - slope3 * (np.maximum(distance, s3) - s3))


def chi_co(offset: np.ndarray) -> np.ndarray:
    """Far-wing factor of CO in CO (Brodbeck et al. 1994, table I); a negative offset is the red side."""
    red, blue = np.maximum(-offset, 0), np.maximum(offset, 0)
    return np.select([red >= 15, blue >= 20, blue >= 10],
                     [1.70 * np.exp(-0.0353 * red), 0.57 * np.exp(-0.0331 * blue), 3.39 * np.exp(-0.122 * blue)], 1.0)


def chi_ch4(distance: np.ndarray, temperature: float) -> np.ndarray:
    """Far-wing factor of CH4 in CO2 (Tran et al. 2022, Icarus 384, 115093, eq. 5), held at 200 and 400 K."""
    slope = -5.3e-4 + 0.0194 * np.exp(-0.0041 * min(max(temperature, 200.0), 400.0))
    return np.exp(-0.0375 * (np.clip(distance, 15, 60) - 15) - slope * (np.maximum(distance, 60) - 60))


def water_weight(temperature: float) -> float:
    """Weight of the rule for hot steam: 0 up to 400 K, 1 from 500 K. The MT_CKD continuum has 1 minus this weight."""
    return float(np.clip((temperature - WATER_COLD) / (WATER_HOT - WATER_COLD), 0, 1))


def line_shapes(name: str, gas: Gas, pressure: float, temperature: float, fraction: float, grid: Grid) -> list:
    """Shape of a line on the padded grid: strength in each bin of a line of strength 1. CO2 has 1 shape for each band."""
    y, d = half_width(gas, pressure, temperature, fraction), grid.distance
    line = lorentz(d, y)
    if gas.wing == "cut":
        return [np.where(d <= OZONE_CUT, line, 0)]
    if gas.wing == "co2":
        chi = [chi_co2(d, temperature, band) for band in range(3)]
    elif gas.wing == "co":
        chi = [chi_co(grid.offset)]
    elif gas.wing == "ch4":
        chi = [chi_ch4(d, temperature)]
    else:
        chi = [np.exp(-d / gas.length)]
    shapes = [restore_strength(line * factor, d, y) for factor in chi]
    if gas.wing == "water" and temperature < WATER_HOT:
        weight = water_weight(temperature)
        self_part = gas.width * fraction / (gas.width * fraction + gas.foreign_width * (1 - fraction))  # of the half width
        cold = np.where(d <= WATER_CUT, np.maximum(line - self_part * lorentz(WATER_CUT, y), 0), 0)
        shapes = [weight * shapes[0] + (1 - weight) * cold]
    return shapes


def doppler(strength: np.ndarray, temperature: float, molar_mass: float) -> np.ndarray:
    """Spread each bin over a Gaussian of the thermal speed, integrated over the bins. A piece of 1 % in wavenumber has 1 width."""
    n, out, start = len(strength), np.zeros(len(strength)), 0
    speed = np.sqrt(phys.R_gas * temperature / (molar_mass * 1e-3)) / phys.c_light  # standard deviation / wavenumber
    while start < n:
        end = min(n, max(start + 1, int((start + 0.5) * 1.01)))
        sigma = speed * (start + end) / 2  # [bins]
        k = int(np.ceil(5 * sigma))
        weight = np.diff(ndtr((np.arange(-k, k + 2) - 0.5) / sigma))
        piece = np.convolve(strength[start:end], weight / weight.sum())
        low, high = max(0, start - k), min(n, end + k)
        out[low:high] += piece[low - start + k:high - start + k]
        start = end
    return out


def transform(strength: np.ndarray, gas: Gas, temperature: float, grid: Grid) -> list:
    """Fourier transform of the lines with their Doppler width, for CO2 apart for the lines of each band."""
    parts = [strength]
    if gas.wing == "co2":
        band = co2_band(grid.nu)
        parts = (np.where(band == i, strength, 0) for i in range(3))
    return [fft.rfft(doppler(part, temperature, gas.molar_mass), grid.padded) for part in parts]


def widen(transformed: list, shapes: list, grid: Grid) -> np.ndarray:
    """Give each line its shape. The part of a wing below 0 cm-1 comes back above it.

    The most negative value shows the round-off of the Fourier transform; absorption up to twice this size is set to 0.
    In H2O, CO2 and SO2 from 1e-5 to 1e4 bar this is an optical depth below 2e-4 at 1e6 kg/m2, the largest mass of the fit.
    """
    spectrum = fft.irfft(sum(s * fft.rfft(shape) for s, shape in zip(transformed, shapes, strict=True)), grid.padded)
    below = (grid.padded - grid.n) // 2
    out = spectrum[:grid.n].copy()
    out[:below] += spectrum[grid.padded - below:][::-1][:grid.n]
    return np.where(out > -2 * min(spectrum.min(), 0), out, 0)


def title(name: str) -> str:
    """Title of the netCDF file of a gas; it tells these files from those of other sources."""
    return f"LBL absorption cross-sections for {name} with all lines"


def write_cross_sections(name: str, sums_path, nc_path, pressures, numin: float = 10.0, numax: float = 50000.0,
                         threads: int = 4, length: float = None) -> Path:
    """Make the netCDF file of the cross-sections of a gas, as `Ccorr_k` reads it.

    Parameters
    ----------
    name : str
        Gas, a key of `GASES`
    sums_path : str or Path
        Line sums of `lines.sum_list` (.npz)
    nc_path : str or Path
        Result
    pressures : sequence of float
        Pressures [bar], increasing; the temperatures are those of the line sums
    numin, numax : float
        First and last point [cm-1], multiples of 0.025 cm-1
    threads : int
        Temperatures that are done at the same time
    length : float
        Other length of the wing [cm-1], for H2O and the gases with the law "exp"

    Raises
    ------
    ValueError
        If a pressure, the length or a strength is invalid, if the sums belong to another gas, or if a spectrum from 0 to
        52,000 cm-1 loses or gains more than 1 % of the strength of its lines
    """
    pressures, gas = checked_grid(pressures, "pressures"), GASES[name]
    if length is not None:
        if gas.wing not in ("exp", "water") or not 0 < length < np.inf:
            raise ValueError(f"{name} cannot have a wing with the length {length} cm-1")
        gas = replace(gas, length=length)
    with np.load(sums_path) as sums:
        strength, temperatures, lists = sums["strength"], sums["temperatures"], str(sums["source"])
        if sums["gas"] != name:
            raise ValueError(f"{sums_path} holds the lines of {sums['gas']}, not of {name}")
    if not (strength.min() >= 0 and strength.max() < np.inf):
        raise ValueError(f"{sums_path} has an invalid strength")
    grid = Grid(len(strength))
    first, last = round(numin / STEP), round(numax / STEP)
    fractions = GAS_FRACTIONS.get(name, (1.0,))
    to_kg = phys.N_av / gas.molar_mass * 0.1 / BIN  # cm per molecule in a bin -> m2 kg-1

    def spectra(j):
        """Cross-sections at temperature j: fraction, pressure, wavenumber."""
        t, lines = temperatures[j], strength[:, j].astype(float)
        out = np.zeros((len(fractions), len(pressures), last - first + 1), np.float32)
        if not lines.any():  # no level is populated, as for N2 in cold gas
            return out
        transformed = transform(lines, gas, t, grid)
        for f, fraction in enumerate(fractions):
            for i, p in enumerate(pressures):
                shapes = line_shapes(name, gas, p, t, fraction, grid)
                wide = widen(transformed, shapes, grid)
                kept = wide.sum() / (lines.sum() * shapes[0].sum())
                if not abs(kept - 1) < 0.01:
                    raise ValueError(f"{name} at {p} bar and {t} K keeps {kept:.4f} of the strength of its lines")
                # The point k x 0.025 cm-1 is the mean of the 2 bins that meet there
                out[f, i] = wide[2 * first - 1:2 * last + 1].reshape(-1, 2).mean(1) * to_kg
        if not np.all(np.isfinite(out)):
            raise ValueError(f"The absorption of {name} at {t} K does not fit into 32 bits")
        return out

    n_t, partial = len(temperatures), Path(nc_path).with_suffix(".part")
    ds = netcdf.create_ncdf(str(partial), title(name),
                            np.repeat(pressures, n_t), np.tile(temperatures, len(pressures)),
                            np.arange(first, last + 1) * STEP * 100, fractions if len(fractions) > 1 else None)
    ds.line_shape, ds.lists = str(gas), lists
    with ds, ThreadPoolExecutor(threads) as pool:
        for start in range(0, n_t, threads):  # as many temperatures in memory as threads
            block = range(start, min(start + threads, n_t))
            for j, kabs in zip(block, pool.map(spectra, block)):
                if len(fractions) > 1:
                    ds["kabs"][:, j::n_t] = kabs
                else:
                    ds["kabs"][j::n_t] = kabs[0]
                log.info("    %s at %g K done", name, temperatures[j])
    return partial.replace(nc_path)
