#!/usr/bin/env python3
# Make a spectral file from the cross-sections of Tmake_crosssections.py, with the gases, bands and axes of Proudspire

import argparse
import glob
import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations_with_replacement

import numpy as np
from netCDF4 import Dataset

import src.spectral as spectral
import src.utils as utils
import src.water_continuum as water_continuum
from src.lines import TEMPERATURES, source
from src.wings import GAS_FRACTIONS, GASES, STEP, title
from Tmake_crosssections import PRESSURES

log = logging.getLogger("fwl."+__name__)

NUMIN, NUMAX = 10.0, 50000.0    # Range of the cross-sections [cm-1]
BAND_METHOD = 3                 # Bands with equal steps in log(wavenumber), and a few wide ones at long wavelength
PATH_LENGTH = 132               # Characters of a path that corr_k and prep_spec keep
MAXPATH_LINES = 1.0e6           # Largest mass path of the fit for lines [kg/m2]: 100 bar at 10 m/s2
ONLY_PAIRS = ("He",)            # Gases without lines here; the file holds the absorption of their pairs


def wavenumbers() -> np.ndarray:
    """Points of the cross-sections [cm-1]."""
    return np.arange(round(NUMIN / STEP), round(NUMAX / STEP) + 1) * STEP


def check_file(path, gas:str):
    """Refuse a netCDF file of another gas, from other line lists, on another grid, or with other gas fractions."""
    nu = wavenumbers()
    with Dataset(path) as ds:
        ds.set_auto_maskandscale(False)  # the stored numbers, which Ccorr_k reads
        if ds.title != title(gas):
            raise ValueError(f"{path} holds '{ds.title}', not '{title(gas)}'")
        if (lists := getattr(ds, "lists", "an unknown list")) != source(gas):
            raise ValueError(f"The lines of {path} come from {lists}, not from {source(gas)}")
        log.info("    %s, %s", ds.title, getattr(ds, "line_shape", "unknown line shape"))
        for name, want in [("p_calc", np.repeat(PRESSURES, len(TEMPERATURES)) * 1e5), ("t_calc", np.tile(TEMPERATURES, len(PRESSURES)))]:
            got = ds[name][:]
            if got.shape != want.shape or not np.allclose(got, want, rtol=1e-6):
                raise ValueError(f"The {'pressures' if name == 'p_calc' else 'temperatures'} of {path} differ from those of the spectral file")
        step_is_right = np.isclose(ds["nu"].step, STEP * 100, rtol=1e-6)
        if ds["nu"].shape != nu.shape or not step_is_right or not np.allclose(ds["nu"][:] / 100, nu, rtol=1e-9):
            raise ValueError(f"The wavenumbers of {path} differ from those of the spectral file")
        fractions = ds["gas_frac"][:] if "gas_frac" in ds.variables else []
        if not np.array_equal(fractions, np.float32(GAS_FRACTIONS.get(gas, []))):
            raise ValueError(f"{path} has the gas fractions {fractions}, not {GAS_FRACTIONS.get(gas)}")


def remove_old_fits(alias:str):
    """Remove the fits that an earlier run left under this name, and refuse a folder with a fit that this program does not write."""
    start = os.path.join(utils.dirs["output"], alias+"_")
    own = [f"{start}{gas}_lbl.sf_k" for gas in GASES] + [f"{start}{a}-{b}_cia.sf_k" for a, b in utils.cia_pairs]
    for path in glob.glob(glob.escape(start)+"*.sf_k"):
        # A gas or pair has no underscore, so the files of the name <alias>_more do not count
        if path not in own and re.fullmatch(r"[^_]+_(lbl|cia)\.sf_k", path[len(start):]):
            raise ValueError(f"This program does not write {path}. Move it to another folder.")
    for path in [start+"droplet.sct", *own]:
        utils.rmsafe(path)
        utils.rmsafe(path+".nc")


def log_settings(alias:str, nband:int, gases:list):
    """Write the settings into the log, in the form of Tmake_spectralfile.py that Tupload_zenodo.py reads."""
    log.info("Spectral Tools Wizard (version %s)", utils.__version__)
    log.info("    SOCRATES version: %s", utils.socratesver())
    log.info("    SOCRATES git hash: %s", utils.git_hash())
    log.info("Parameters")
    log.info("    source:   lines")
    log.info("    gases:    (N=%d)", len(gases))
    for gas in gases:
        log.info("           %6s from %-8s maxpath %.2e kg/m2", gas, source(gas) or "none", MAXPATH_LINES)
    log.info("    alias:    %s", alias)
    log.info("    nband:    %d", nband)
    log.info("    numin, numax, dnu : %.3f, %.3f, %.3f cm-1", NUMIN, NUMAX, STEP)
    log.info("    method:   %d", BAND_METHOD)
    log.info("    masspath: %.2e kg/m2", MAXPATH_LINES)
    log.info("    path of pairs: %.2e kg2/m5", spectral.CCORRK_MAXPATH)
    log.info("    UV:       False")
    log.info("    n_tp:     %d", len(PRESSURES) * len(TEMPERATURES))
    log.info("    drops:    %s", "H2O" in gases)


def main(alias:str, nband:int, gases:list, jobs:int) -> str:
    """Fit the k-coefficients of all gases and pairs of gases, and assemble the spectral file.

    Parameters
    ----------
    alias : str
        Name of the spectral file; the cross-sections of each gas with lines are output/<alias>_<gas>.nc
    nband : int
        Number of bands
    gases : list
        Gases, the most important one first
    jobs : int
        Fits at the same time; each one uses 1 CPU

    Returns
    -------
    str
        Path of the spectral file
    """
    if len(set(gases)) < len(gases):
        raise ValueError(f"A gas is named twice: {gases}")
    for gas in ONLY_PAIRS:
        if gas in gases and not any(spectral.get_cia_pair(gas, other) for other in gases):
            raise ValueError(f"{gas} has no lines and no pair in {gases}")
    longest = max((os.path.join(utils.dirs["output"], f"{alias}_{a}-{b}_cia.sf_k.nc") for a in gases for b in gases), key=len)
    if len(longest) > PATH_LENGTH:
        raise ValueError(f"corr_k and prep_spec keep {PATH_LENGTH} characters of a path, but {longest} has {len(longest)}. Use a shorter folder.")
    files = {gas: os.path.join(utils.dirs["output"], f"{alias}_{gas}.nc") for gas in gases if gas not in ONLY_PAIRS}
    log_settings(alias, nband, gases)
    for gas, path in files.items():
        if not os.path.exists(path):
            raise FileNotFoundError(path)
        check_file(path, gas)
    remove_old_fits(alias)

    spectral.CCORRK_NPROC = 1  # Ccorr_k has threads for line lists only, not for tables
    edges = spectral.best_bands(wavenumbers(), BAND_METHOD, nband, alias=alias+"_")
    spectral.create_skeleton(alias, np.repeat(PRESSURES, len(TEMPERATURES)), np.tile(TEMPERATURES, len(PRESSURES)), gases, edges)
    continuum = None
    if "H2O" in gases:
        cia_temperatures = np.array([t for t in TEMPERATURES if t >= spectral.CIA_TMIN_H2O])
        continuum = os.path.join(utils.dirs["output"], f"{alias}_continuum.nc")
        water_continuum.write_continuum(continuum, 1.0, cia_temperatures, NUMIN, NUMAX)

    def fit_pair(pair):
        spectral.calc_kcoeff_cia(alias, *pair, STEP*100, continuum_path=continuum if pair == ("H2O", "H2O") else None)

    with ThreadPoolExecutor(jobs) as pool:
        # The continuum of steam needs the map of its lines, so the pairs come after all lines
        list(pool.map(lambda gas: spectral.calc_kcoeff_lbl(alias, gas, files[gas], maxpath=MAXPATH_LINES), files))
        list(pool.map(fit_pair, combinations_with_replacement(gases, 2)))
    if "H2O" in gases:
        spectral.calc_waterdroplets(alias)
    return spectral.assemble(alias, gases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Make a spectral file from the cross-sections of Tmake_crosssections.py")
    parser.add_argument("alias", help="Name of the file; the input is output/<alias>_<gas>.nc")
    parser.add_argument("nband", type=int, help="Number of bands")
    parser.add_argument("--gases", nargs="+", default=list(GASES), choices=[*GASES, *ONLY_PAIRS], help="Gases, the most important one first")
    parser.add_argument("--jobs", type=int, default=4, help="Fits at the same time; each one uses 1 CPU")
    args = parser.parse_args()
    logfile = utils.setup_logger("Tmake_spectralfile")  # The release programs look for this name
    utils.checkenv()
    main(args.alias, args.nband, args.gases, args.jobs)
    utils.move_log_to_output(logfile, alias=args.alias)
