# Tools for writing netcdf files

import logging
import threading
import numpy as np
from netCDF4 import Dataset

import src.utils as utils
import src.cross as cross

log = logging.getLogger("fwl."+__name__)
LOCK = threading.Lock()  # The netCDF library allows 1 thread at a time

def create_ncdf(nc_path:str, title:str, p_points:np.ndarray, t_points:np.ndarray, nu_arr:np.ndarray, gas_fractions=None) -> Dataset:
    """Create the netCDF file that Ccorr_k reads, with its p, t, nu grid and without the cross-sections.

    Parameters
    ----------
    nc_path : str
        Output file path
    title : str
        Title of the file
    p_points : np.ndarray
        Pressure of each point [bar]
    t_points : np.ndarray
        Temperature of each point [K]
    nu_arr : np.ndarray
        Wavenumbers [m-1], evenly spaced
    gas_fractions : sequence of float
        Mole fractions of the gas, for cross-sections that depend on the mixture; None results in no such axis

    Returns
    -------
    Dataset
        Open file. The caller fills its variable `kabs` [m2 kg-1] and closes it
    """

    utils.rmsafe(nc_path)
    ds = Dataset(nc_path, "w", format="NETCDF4")

    # Write header information into NetCDF file
    ds.title = title
    ds.date = utils.get_datetime_str()
    ds.user = utils.get_user()

    # Create dimensions
    log.info("    define dimensions")
    ds.createDimension("nu",      len(nu_arr))
    ds.createDimension("pt_pair", len(p_points))
    if gas_fractions is not None:
        ds.createDimension("gas_frac", len(gas_fractions))

    # Create variables
    log.info("    define variables")
    var_p = ds.createVariable("p_calc",np.float32,("pt_pair",))
    var_p.title = "pressure"
    var_p.long_name = "pressure"
    var_p.units = "Pa"

    var_t = ds.createVariable("t_calc",np.float32,("pt_pair",))
    var_t.title = "temperature"
    var_t.long_name = "temperature"
    var_t.units = "K"

    var_nu = ds.createVariable("nu",np.float64,("nu",))
    var_nu.title = "wavenumber"
    var_nu.long_name = "wavenumber"
    var_nu.units = "m-1"
    var_nu.step = float(nu_arr[1]-nu_arr[0])

    if gas_fractions is None:
        dims = ("pt_pair","nu",)
    else:
        dims = ("gas_frac","pt_pair","nu",)
        var_gf = ds.createVariable("gas_frac",np.float32,("gas_frac",))
        var_gf.title = "gas fraction"
        var_gf.long_name = "gas fraction"
        var_gf[:] = gas_fractions
    var_xc = ds.createVariable("kabs",np.float32,dims)
    var_xc.title = "absorption"
    var_xc.long_name = "absorption"
    var_xc.units = "m2 kg-1"

    # Round sig figs and convert units
    # This is important because unreasonable precision will mean the values in the PT dat file
    # won't match the values in the LbL netCDF file. It's better to round to ~3 dp instead.
    log.info("    write p, t, nu")
    var_p[:]  = np.round(p_points * 1.0e5, 3)
    var_t[:]  = np.round(t_points, 3)
    var_nu[:] = nu_arr
    return ds

def write_ncdf_from_grid(UV:bool, nc_path:str, formula:str, source:str, p_points:np.ndarray, t_points:np.ndarray, f_points:list,
                         dnu:float=-1, numin:float=0.0, numax:float=np.inf):
    """Write netCDF file containing P, T, nu, and cross-section data.

    Parameters
    ----------
    nc_path : str
        Output file path
    formula : str
        Chemical formula for absorber
    source : str
        Name of source database
    p_points : np.ndarray
        Sorted pressure values [bar]
    t_points : np.ndarray
        Sorted temperature values [K]
    f_points : list
        List of file paths mapping to the p,t values
    dnu : float
        Resolution to downsample to. Value of -1 results in no downsampling

    Returns
    -------
    float
        Wavenumber spacing [m-1]
    """

    # Check input is valid
    len_p = len(p_points)
    len_t = len(t_points)
    if len_p != len_t:
        raise Exception("Pressure and Temperature points have different lengths (%d,%d)"%(len_p,len_t))
    # if not utils.is_ascending(p_points):
    #     print(utils.get_arr_as_str(p_points))
    #     raise Exception("Pressure array is not strictly ascending")

    # Read first xsec to get nu array
    log.info("Writing netCDF for '%s' from '%s'...", formula, source)
    x_first = cross.xsec(formula, source, f_points[0])
    x_first.read(UV, numin=numin, numax=numax, dnu=dnu)
    nu_arr = x_first.get_nu() * 100.0  # convert cm-1 to m-1
    log.info("    nu_min , nu_max = %.3f , %.3f cm-1", x_first.numin, x_first.numax)

    ds = create_ncdf(nc_path, "LBL absorption cross-sections for %s from %s"%(formula, source), p_points, t_points, nu_arr)
    var_xc = ds.variables["kabs"]
    step_dnu = float(ds.variables["nu"].step)  # in [m-1]

    # Read and write cross-sections (2D)
    log.info("    write cross-section data")
    log.info("    point %4d of %4d  (%5.1f%%)", 0, len_p, 0)
    counter = 0
    modprint = max(int(len_p*0.05), 1)
    for i in range(len_p):  # for each p,t point
        counter = i+1
        if counter % modprint == 0:
            log.info("    point %4d of %4d  (%5.1f%%)", counter, len_p, 100.0*(counter/len_p))

        # Read file at this p,t
        this_xsec = cross.xsec(formula, source, f_points[i])
        this_xsec.read(UV, numin=numin, numax=numax, dnu=dnu)
        var_xc[i,:] = this_xsec.cross_cm2_per_gram() / 10.0  # convert cm2/g to m2/kg
        # del this_xsec

    # Finish up
    log.info("    done writing to '%s'", nc_path)
    ds.close()
    return step_dnu

def read_netcdf_pt(fpath:str):
    """Read p,t values from netCDF file

    Parameters
    ----------
    fpath : str
        Path to netCDF file

    Returns
    -------
    np.ndarray
        Sorted pressure values [bar]
    np.ndarray
        Sorted temperature values [K]
    """

    ds = Dataset(fpath, "r", format="NETCDF4")

    arr_p  = np.array(ds.variables["p_calc"][:] ) * 1.0e-5  # pa to bar
    arr_t  = np.array(ds.variables["t_calc"][:] )

    ds.close()

    return arr_p, arr_t

def read_netcdf_point(fpath:str, idx:int):
    """Read netCDF cross-section data at a specific index

    Parameters
    ----------
    fpath : str
        Path to netCDF file
    idx : int
        Index of point

    Returns
    -------
    np.ndarray
        Wavenumber array [cm-1]
    np.ndarray
        Cross-section array [cm2/g]
    """

    ds = Dataset(fpath, "r", format="NETCDF4")

    arr_nu = np.array(ds.variables["nu"][:]) / 100.0   # m-1 to cm-1
    arr_k  = np.array(ds.variables["kabs"][idx][:]) * 10.0  # m2/kg to cm2/g

    ds.close()

    return arr_nu, arr_k

def read_netcdf_nu(fpath:str):
    """Read netCDF wavenumber array.

    Parameters
    ----------
    fpath : str
        Path to netCDF file

    Returns
    -------
    np.ndarray
        Wavenumber array [cm-1]
    """

    ds = Dataset(fpath, "r", format="NETCDF4")
    arr_nu = np.array(ds.variables["nu"][:]) / 100.0   # m-1 to cm-1
    ds.close()
    return arr_nu

def read_gas_fractions(fpath:str):
    """Read the mole fractions of the gas at which a netCDF file holds cross-sections.

    Parameters
    ----------
    fpath : str
        Path to netCDF file

    Returns
    -------
    np.ndarray
        Mole fractions, or None for a file without this axis
    """

    with Dataset(fpath, "r", format="NETCDF4") as ds:
        return np.array(ds.variables["gas_frac"][:]) if "gas_frac" in ds.variables else None
