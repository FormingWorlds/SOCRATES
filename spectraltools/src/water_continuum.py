"""Self continuum of steam for `Ccorr_k`: MT_CKD up to 400 K, 0 from 500 K, where the lines have full wings (see wings.py)."""

import os
from pathlib import Path

import numpy as np
from netCDF4 import Dataset
from scipy.interpolate import CubicSpline

import src.netcdf as netcdf
import src.phys as phys
import src.utils as utils
from src.lines import C2
from src.wings import GASES, STEP, T_REF, water_weight

MT_CKD = os.path.join(utils.dirs["socrates"], "data", "continua", "absco-ref_wv-mt-ckd4p3.nc")
P_REF = 1.013e5  # Pressure of the MT_CKD table [Pa]
NU_END = 20000.0  # End of the MT_CKD table [cm-1]


def continuum(nu: np.ndarray, temperature: float) -> np.ndarray:
    """Absorption per mass density of steam squared [m5 kg-2] at the wavenumbers `nu` [cm-1], as in h2o_continuum.f90.

    It is 0 above the end of the table. A temperature at which the interpolation gives negative values raises ValueError.
    """
    weight = 1 - water_weight(temperature)
    if weight == 0:
        return np.zeros(len(nu))
    with Dataset(MT_CKD) as table:
        coefficient = table["self_absco_ref"][:].data * (T_REF / temperature) ** table["self_texp"][:].data
        per_molecule = np.where(nu <= NU_END, CubicSpline(table["wavenumbers"][:].data, coefficient)(nu), 0)  # [cm2 molecule-1 cm]
    if per_molecule.min() < 0:
        raise ValueError(f"MT_CKD gives a negative continuum of H2O at {temperature} K")
    radiation = nu * np.tanh(C2 * nu / (2 * temperature))  # [cm-1]
    molar_mass = GASES["H2O"].molar_mass * 1e-3  # [kg mol-1]
    density = P_REF * molar_mass / (phys.R_gas * T_REF)  # of the table [kg m-3]
    return weight * 1e-4 * per_molecule * radiation * phys.N_av / molar_mass / density


def write_continuum(nc_path, pressure: float, temperatures: np.ndarray, numin: float, numax: float) -> Path:
    """Write the continuum file for `spectral.calc_kcoeff_cia`.

    Parameters
    ----------
    nc_path : str or Path
        Result
    pressure : float
        Pressure of the temperature grid of the continua [bar]; the values do not depend on it
    temperatures : np.ndarray
        Temperatures of the continua [K]
    numin, numax : float
        First and last point [cm-1], multiples of 0.025 cm-1
    """
    nu = np.arange(round(numin / STEP), round(numax / STEP) + 1) * STEP
    with netcdf.create_ncdf(str(nc_path), "Self continuum of H2O", np.full(len(temperatures), pressure), temperatures, nu * 100) as ds:
        ds["kabs"].units = "m5 kg-2"
        for i, t in enumerate(temperatures):
            ds["kabs"][i] = continuum(nu, t)
    return Path(nc_path)
