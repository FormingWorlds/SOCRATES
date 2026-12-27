# Tools for handling socrates spectral files

import logging
import numpy as np
import os
import re
import subprocess
import time
from netCDF4 import Dataset
import src.utils as utils
import src.phys as phys
import src.netcdf as netcdf

log = logging.getLogger("fwl."+__name__)

CCORRK_NPROC    = 40        # Number of processes to use for Ccorr_k. 
CCORRK_MAXPATH  = 1.0e3     # Default maximum absorptive pathlength (kg/m2) for the gas. Also used for CIA pairs (kg2/m5).
CCORRK_CIA_CUTOFF = 2500.0  # Line cutoff [m-1]

# Tolerence type for Ccorr_k when calculating k-terms. Options:
#  n = Use a fixed number of k-terms (CCORRK_N_TERMS)
#  t = Calculate k-terms needed to keep RMS error in the transmission below this value (CCORRK_T_RMSERR)
#  b = Calculate k-terms according to where absorption scaling peaks, keeping the maximum transmission error below this value (CCORRK_B_MAXERR)
CCORRK_CIA_TOLTYPE = 't'    
CCORRK_LBL_TOLTYPE = 't'

# Tolerence values for Ccorr_k when calculating k-terms
CCORRK_N_TERMS  = 25        # Use this many k-terms.
CCORRK_T_RMSERR = 5.0e-3    # Calculate k-terms needed to keep RMS error in the transmission below this value.
CCORRK_B_MAXERR = 5.0e-3    # Calculate k-terms according to where absorption scaling peaks, keeping the maximum transmission error below this value.

# Threshold on the summed absorption below which a band is treated as transparent by Ccorr_k. 0 (or negative) uses the machine epsilon.
CCORRK_TRANSPARENT_TOL = 1e-40

# Maximum number of sub-bands per band allowed when fitting k-terms
CCORRK_N_DIV_MAX = 500

# Band determination
BANDS_LONG_WL_SWITCH  = 40.0 * 1000 # nm
BANDS_SHORT_WL_SWITCH = 400.0 # nm
BANDS_LONG_FRACTION   = 0.12
BANDS_SHORT_FRACTION  = 0.07
BANDS_TMPS            = [(180.0,0.45), (1800.0,0.3), (6500.0,0.25)]  # (temperature, weight) pairs for method=5

# Version of MT-CKD continua to use. Options: mt_ckd3p2, mt_ckd4p3
#    mt_ckd3p2 uses text tables at 296 K and 260 K, which Ccorr_k interpolates exponentially in temperature.
#    mt_ckd4p3 uses the reference netCDF file from MT_CKD for both temperatures, so that Ccorr_k applies
#    its temperature exponents, (296/T)^texp. Both hold coefficients without the radiation term
#    nu*tanh(hc*nu/2kT), which Ccorr_k applies itself.
MT_CKD_VERSION = "mt_ckd4p3"
MT_CKD_FILES = {
    "mt_ckd3p2": ("mt_ckd3p2_s296", "mt_ckd3p2_s260"),
    "mt_ckd4p3": ("absco-ref_wv-mt-ckd4p3.nc", "absco-ref_wv-mt-ckd4p3.nc"),
}

# Minimum CIA temperature when H2O is included [K].
#    Planck weights exp(-hc*nu/kT) underflow for hc*nu/kT > ~708, i.e. T < ~40 K at 19900 cm-1
CIA_TMIN_H2O = 50.0

# Replace NaN values in the assembled spectral file. NaNs in the k-table are filled from
#    valid neighbours in temperature (see fill_nan_lookup); any others are set to zero.
REPLACE_NAN = True

# Pade fit coefficients for water droplet scattering.
PADE_FIT_MIN = "1.50000E-06"
PADE_FIT_MAX = "5.00000E-05" 
PADE_TEMPERATURE = 250.0 # Reference temperature [K]

def best_bands(nu_arr:np.ndarray, method:int, nband:int, floor=1.0, alias="") -> np.ndarray:
    """Choose the best band edges.

    Given all the available nu values, calculates the 'best' band edges for a given method. \n
    Methods:
        0 = linspace   \n
        1 = logspace   \n
        2 = linspace, using a single band to cover long WL \n
        3 = logspace, using a few linear-spaced bands to cover long WL \n
        4 = piecewise density (linspace - logspace - logspace) \n
        5 = selected by density of the planck function at given temperature \n
        9 = match legacy spectral file (IN THIS CASE nband MUST BE SET TO 318)

    Parameters
    ----------
    nu_arr : np.ndarray
        Wavenumber array [cm-1]
    method : int
        Selection method
    nband : int
        Required number of bands
    floor : float
        Restrict nu to be larger than this value
    alias : str
        Alias for this spectral file (used for logging and plotting)

    Returns
    -------
    np.ndarray
        Band edges, ascending [cm-1]
    """

    log.info("Finding best bands (method=%d)...", method)

    # Validate
    if len(nu_arr) < 2:
        raise Exception("Wavenumber array is too short")
    if not utils.is_ascending(nu_arr):
        raise Exception("Wavenumber array is not strictly ascending")
    if nband <= 1:
        raise Exception("There must be at least two bands")
    if (nband > len(nu_arr)-2) or (nband >= 9998):
        raise Exception("Too many bands! (%d requested)"%nband)
    if (method == 9) and (nband != 318):
        raise Exception("When method=9 (legacy), you must set nband=318")

    # Check range
    numin = max(nu_arr[1], floor)
    numax = nu_arr[-2]
    lognumin = np.log10(numin)
    lognumax = np.log10(numax)

    # Simple case
    if nband == 1:
        return np.array([numin, numax], dtype=float)

    # Other cases ...
    if (nband == 2) and (method > 2):
        log.warning("    Requested nband=2, but method=%d. Switching to method=2 (linear)"%method)
        method = 2

    shrt_cutoff = utils.wl2wn(BANDS_SHORT_WL_SWITCH)  # Where the "short wavelength" region starts.
    if (numax < shrt_cutoff) and (method == 4):
        log.warning("    Requested nu range is entirely in the short WL region. Switching to method=1 (logarithmic)")
        method = 3

    long_cutoff = utils.wl2wn(BANDS_LONG_WL_SWITCH)  # Where the "long wavelength" region starts.
    if (numin > long_cutoff) and (method in [2,3]):
        log.warning("    Requested nu range is entirely in the long WL region. Switching to method=0 (linear)")
        method = 1

    # Get target bands
    nedges = nband+1
    match method:
        case 0:
            # linear
            bands = np.linspace(numin, numax, nedges)
        case 1:
            # logarithmic
            bands = np.logspace(lognumin, lognumax, nedges)
        case 2:
            # linear, but use a single band to cover the long wavelength region
            bands = np.array([numin, long_cutoff])
            bands = np.append(bands, np.linspace(long_cutoff, numax, nedges-1)[1:])
        case 3:
            # logarithmic, but use a few linear-spaced bands to cover the long wavelength region
            len_lin = int(nedges*BANDS_LONG_FRACTION)
            bands = np.linspace(numin, long_cutoff, len_lin+1)[:-1]
            bands = np.append(bands, np.logspace(np.log10(long_cutoff), lognumax, nedges-len_lin))
        case 4:
            # piecewise density (linspace - logspace - logspace)
            len1 = int( max(nedges*BANDS_LONG_FRACTION, 2) )
            len3 = int( max(nedges*BANDS_SHORT_FRACTION, 2) )
            len2 = nedges-len1-len3
            bands = np.linspace(numin, long_cutoff, len1+1)[:-1]
            bands = np.append(bands, np.logspace(np.log10(long_cutoff), np.log10(shrt_cutoff), len2+1)[:-1])
            bands = np.append(bands, np.logspace(np.log10(shrt_cutoff), lognumax, len3))
        case 5:
            # selected by density of the planck function at given temperature

            import matplotlib.pyplot as plt
            fig, ax = plt.subplots(1,1, figsize=(6,4))
            ax.set_xlabel('Wavenumber (cm⁻¹)')
            ax.set_ylabel('Intensity')
            
            # sum planck functions
            wfunc_x = np.linspace(numin, numax, 10000)
            wfunc_y = np.ones_like(wfunc_x) * 1e-10
            for t, w in BANDS_TMPS:
                wfunc_y_this = utils.normalise_01(phys.planck(wfunc_x, t)) * w
                ax.plot(wfunc_x, wfunc_y_this, color='k', lw=0.5, alpha=0.5)
                wfunc_y += wfunc_y_this
            wfunc_y = utils.normalise_01(wfunc_y)

            # cumulative distribution
            wfunc_cumsum = np.cumsum(wfunc_y)
            wfunc_cumsum = utils.normalise_01(wfunc_cumsum)

            #    plot the planck function to check that the density is correct
            ax.plot(wfunc_x, wfunc_y, color='k', ls='dashed', lw=1.5)
            ax.set_ylabel('Co-added planck functions')
            ax.set_xlim(left=numax, right=numin)

            axr = ax.twinx()
            axr.plot(wfunc_x, wfunc_cumsum, color='r', lw=1.5, alpha=0.8)
            axr.set_ylabel('Cumulative Distribution', color='r')
            axr.tick_params(axis='y', colors='r')
            axr.set_xlim(left=numax, right=numin)
            fig.savefig(os.path.join(utils.dirs["output"], f"{alias}plot_planck_density.pdf"), 
                        dpi=300, bbox_inches='tight')

            #    ensure min/max bands included
            bands = np.array([numin, numax])

            # calculate other bands by finding the points where the cumulative sum 
            # of the planck function is equal to a fraction of the total, so that 
            # the bands are distributed according to the spectral density
            for i in range(1, nband):
                target = i / nband
                idx = np.argmin(np.abs(wfunc_cumsum - target))
                bands = np.append(bands, wfunc_x[idx])
            bands = np.sort(bands)

            # ensure length
            if len(bands) != nedges:
                raise Exception("Band edges could not be determined for method=5")

        case 9:
            # legacy spectral file (nband must be set to 318)
            if nband != 318:
                raise Exception("When method=9 (legacy), you must set nband=318")
            bands = np.concatenate((np.arange(0.0,3000,25),np.arange(3000,11000,50),np.arange(11000,30500,500)))
            bands[0] = 1.0
            numin = bands[0]
            numax = bands[-1]
        case _:
            raise Exception("Invalid band selection method (%d)"%method)

    # For each target band, find closest nu value
    bands_out = []
    dist_last = 9e99
    set_band = 0
    for i,nu in enumerate(nu_arr):      # iterate over all nu
        dist = abs(nu-bands[set_band])  # distance between this nu and target band edge
        if dist > dist_last:            # further from the edge than before => were closest to it during the previous iter
            bands_out.append(nu_arr[i-1])  # store band edge
            set_band += 1                  # target nu set to next edge
            dist_last = 9e99
            lw_sw_flag = ""
            if utils.wn2wl(bands_out[-1]) > BANDS_LONG_WL_SWITCH:
                lw_sw_flag = "(LW)"
            elif utils.wn2wl(bands_out[-1]) < BANDS_SHORT_WL_SWITCH:
                lw_sw_flag = "(SW)"
            if set_band > 1:
                log.info("    band %3d : %10.3f - %10.3f cm-1     %10.2f - %10.2f nm    %s",
                            set_band-1,
                            bands_out[-2], bands_out[-1],
                            utils.wn2wl(bands_out[-2]), utils.wn2wl(bands_out[-1]),
                            lw_sw_flag)
        else:
            dist_last = dist
        if (method==9) and (set_band == nband+1):
            break
    bands_out = np.array(bands_out, dtype=float)

    suggest = "Try a different method, choose fewer bands, or increase the source resolution"
    if not utils.is_unique(bands_out):
        raise Exception("Best band edges are not unique! "+suggest)
    if not utils.is_ascending(bands_out):
        raise Exception("Best band edges are not ascending! "+suggest)

    log.info("    done")
    return bands_out


def get_cia_pair(fA:str, fB:str):
    """Get the valid CIA pairing.

    If the two absorber names fA,fB form a valid CIA pair, returns that pair as
    as list with two elements. Otherwise returns an empty list.

    Parameters
    ----------
    fA : str
        formula A
    fB : str
        formula B

    Returns
    -------
    list
        CIA pairing
    """

    p_in  = [fA,fB]
    for p_check in utils.cia_pairs:  # For each possible pairing
        # Is valid
        if p_in == p_check:
            return p_in
        # Is valid, but swapped
        if [p_in[1], p_in[0]] == p_check:
            return [p_in[1], p_in[0]]
    return []


def read_band_edges(sfpath:str) -> list:
    """Read the band edges from a spectral file

    Parameters
    ----------
    sfpath : str
        Path to file

    Returns
    -------
    list
        Band edges, ascending in units of [metres]
    """

    with open(sfpath,'r') as hdl:
        lines = hdl.readlines()
    nband = int(  str(lines[2]).split("=")[1].strip()  )
    band_edgesm = []
    block_idx:int = -999999999
    for l in lines:
        # We want block 1 data
        if "Band        Lower limit         Upper limit" in l:
            block_idx = 0
        if (block_idx > 0) and ("*END" in l):
            break

        # Read bands
        if (block_idx > 0):
            s = [float(ss.strip()) for ss in l.split()[1:]]
            # First edge
            if block_idx == 1:
                band_edgesm.append(s[0])  # Note that these are in units of [metres]
            # Upper edges
            band_edgesm.append(s[1])  # [metres]

        # Block index
        block_idx += 1

    if len(band_edgesm)-1 != nband:
        raise Exception("Band edges could not be read from spectral file")

    return band_edgesm

def read_ckd_range(ckdpath:str) -> list:
    """Read the wavenumber range covered by an MT_CKD continuum table

    Parameters
    ----------
    ckdpath : str
        Path to MT_CKD continuum file: a text table, or the reference netCDF file

    Returns
    -------
    list
        Start and end of table, in units of [cm-1]
    """

    if ckdpath.endswith(".nc"):
        with Dataset(ckdpath, "r") as ds:
            nu = np.array(ds.variables["wavenumbers"][:], dtype=float)
        return [float(nu[0]), float(nu[-1])]

    nu_start = None
    nu_end   = None
    with open(ckdpath,'r') as hdl:
        for l in hdl.readlines():
            if "Start of table" in l:
                nu_start = float(l.split("=")[1].split()[0])
            if "End of table" in l:
                nu_end = float(l.split("=")[1].split()[0])

    if (nu_start is None) or (nu_end is None):
        raise Exception("Table range could not be read from continuum file '%s'"%ckdpath)

    return [nu_start, nu_end]


def write_cia_fixed(path_in:str, path_out:str) -> int:
    """Rewrite a HITRAN CIA file in the fixed columns that Ccorr_k reads.

    Ccorr_k reads each CIA header as (a20,2f10.4,i7,f7.2,...) and each data line as
    (f10.4,1x,e10.3). Several HITRAN files do not follow these columns: some write the
    wavenumber limits and temperature as integers, which an F edit descriptor reads with
    an implied decimal point (e.g. 296 becomes 2.96 K); some write five-digit mantissas,
    which lose the last digit of the exponent; and some have left-aligned columns. Here
    each line is split on whitespace and written back in the expected columns. Fields of
    the header after the temperature are not used by Ccorr_k and are left blank.

    Parameters
    ----------
    path_in : str
        Path to the HITRAN CIA file
    path_out : str
        Path to the rewritten file

    Returns
    -------
    int
        Number of data sets written
    """

    with open(path_in,'r') as hdl:
        lines = [l.strip() for l in hdl.readlines()]

    out  = []
    nset = 0
    i = 0
    while i < len(lines):
        if lines[i] == "":
            i += 1
            continue

        # header: name, wavenumber min and max [cm-1], number of points, temperature [K], ...
        tok  = lines[i].split()
        npts = int(tok[3])
        line = "%20s%10.4f%10.4f%7d%7.2f" % (tok[0][:20], float(tok[1]), float(tok[2]), npts, float(tok[4]))
        if len(line) != 54:
            raise Exception("CIA header does not fit Ccorr_k's columns in '%s': '%s'"%(path_in, lines[i]))
        out.append(line)

        # data: wavenumber [cm-1], cross-section [cm5 molecule-2]
        for l in lines[i+1:i+1+npts]:
            nu, xs = l.split()[:2]
            line = "%10.4f %10.3E" % (float(nu), float(xs))
            if len(line) != 21:
                raise Exception("CIA value does not fit Ccorr_k's columns in '%s': '%s'"%(path_in, l))
            out.append(line)

        i += npts + 1
        nset += 1

    with open(path_out,'w') as hdl:
        hdl.write("\n".join(out) + "\n")

    return nset


def create_skeleton(alias:str, p_points:np.ndarray, t_points:np.ndarray, 
                    volatile_list:list, band_edges:list, 
                    dry:bool=False):
    """Create skeleton spectral file.

    Creates a spectral file with meta-data. Does not calculate k-terms or other physical properties.

    Parameters
    ----------
    alias : str
        alias of spectral file
    p_points : np.ndarray
        Pressure values [bar]
    t_points : np.ndarray
        Temperature values [K]
    volatile_list : list
        List of absorber names
    band_edges : list
        List of band edges (length = nbands+1) [cm-1]

    dry : bool
        Dry run?

    Returns
    -------
    str
        Path to skeleton spectral file
    """

    log.info("Creating skeleton spectral file '%s'", alias)
    skel_path = os.path.join(utils.dirs["output"], alias+"_skel.sf")
    utils.rmsafe(skel_path)

    # Sanitise bands
    if not utils.is_ascending(band_edges):
        raise Exception("Band edges must be strictly ascending")
    numin = band_edges[0]
    numax = band_edges[-1]
    nband = len(band_edges)-1
    log.info("    number of bands: %d", nband)
    log.info("    numin , numax: %.2f , %.2f cm-1", numin, numax)

    # Sanitise volatiles
    volatile_list_inp = [str(v) for v in volatile_list]
    volatile_list = []
    for v in volatile_list_inp:
        v = str(v).strip()
        if v not in list(utils.absorber_id.keys()):
            raise Exception("Volatile %s is not supported by SOCRATES"%v)
        if v in volatile_list:
            log.warning("    duplicate volatile %s", v)
        else:
            volatile_list.append(v)
    nvols = len(volatile_list)
    log.info("    included volatiles (n=%d): " %len(volatile_list) + utils.get_arr_as_str(volatile_list))
    log.info("    most significant absorber: %s", volatile_list[0])

    # P-T grids for LbL and CIA data
    pt_lbl = os.path.join(utils.dirs["output"], "%s_pt_lbl.dat"%alias); utils.rmsafe(pt_lbl)
    pt_cia = os.path.join(utils.dirs["output"], "%s_pt_cia.dat"%alias); utils.rmsafe(pt_cia)

    # File name of bash execution script to be written
    exec_file_name = os.path.join(utils.dirs["output"],"%s_make_skel.sh"%alias)
    utils.rmsafe(exec_file_name)

    p_write = np.round(p_points * 1.0e5, 3)
    t_write = np.round(t_points, 3)

    log.info("    number of p,t points: %d", len(t_write))
    log.info("    unique p values [Pa]: " + utils.get_arr_as_str(np.unique(p_write), fmt="%.2e"))
    log.info("    unique t values [K] : " + utils.get_arr_as_str(np.unique(t_write), fmt="%.2f"))

    # Generate P-T files to be read by Ccorr_k script
    pt_lbl_file = open(pt_lbl, "w+")
    pt_lbl_file.write('*PTVAL' + '\n')
    for prs in np.unique(p_write):
        line = ""
        line += "%.4f"%prs
        for t in np.unique(t_write):
            line +=" %.4f"%t
        line += "\n"
        pt_lbl_file.write(line)
    pt_lbl_file.write('*END' + '\n')
    pt_lbl_file.close()

    ref_pres_cia = utils.get_closest(1.0e5, p_write) # set reference pressure to ~1 bar
    t_write_cia = np.unique(t_write)
    if "H2O" in volatile_list:
        # Planck weighting underflows for MT_CKD at low temperatures, giving NaN k-terms.
        #    All CIA pairs share this grid. SOCRATES clamps colder layers to the lowest value.
        t_drop = t_write_cia[t_write_cia < CIA_TMIN_H2O]
        if len(t_drop) > 0:
            log.warning("    dropping CIA temperatures below %.1f K: " % CIA_TMIN_H2O
                        + utils.get_arr_as_str(t_drop, fmt="%.2f"))
        t_write_cia = t_write_cia[t_write_cia >= CIA_TMIN_H2O]
        if len(t_write_cia) == 0:
            raise Exception("No CIA temperatures at or above %.1f K" % CIA_TMIN_H2O)
    pt_cia_file = open(pt_cia, "w+")
    pt_cia_file.write('*PTVAL \n')
    line = "%.4f"%ref_pres_cia
    for t in t_write_cia:
        line +=" %.4f"%t
    pt_cia_file.write(line + " \n")
    pt_cia_file.write('*END \n')
    pt_cia_file.close()

    # Open file to produce bash script
    f = open(exec_file_name, "w+")

    # Write skeleton spectral file using prep_spec utility
    f.write('prep_spec <<EOF\n')
    f.write(skel_path + '\n')

    # Set number of bands
    f.write("%d \n"%nband)

    # Set total number of absorbers
    # (both LbL- and CIA-only ones, count all uncommented, individual molecules below)
    f.write("%d \n"%nvols)
    abs_ids = []
    for v in volatile_list:
        absid = utils.absorber_id[v]
        abs_ids.append(absid)
        f.write(absid +" \n")

    # Count total number of continua (self and foreign)
    active_pairs = []
    for i,p in enumerate(utils.cia_pairs):
        if ((p[0] in volatile_list) and (p[1] in volatile_list)) or (  (p[1] in volatile_list) and  (p[0] in volatile_list) ):
            active_pairs.append(i)
    f.write("%d \n"%len(active_pairs))
    log.info("    number of continua: %d", len(active_pairs))

    # Set CIA pairs
    for i in active_pairs:
        p = utils.cia_pairs[i]
        f.write("%s %s \n"%(utils.absorber_id[p[0]],utils.absorber_id[p[1]]))

    # Set number of aerosols
    f.write("0 \n")

    # Set bands manually (in reverse order, since they'll be converted to wavelength)
    f.write("c \n")
    for i in range(nband,0,-1):
        f.write("%.3f %.3f \n"%(band_edges[i], band_edges[i-1]))

    # Set absorbers in each band to zero for now
    f.write("0*%d\n"%nband)

    # Set continua in each band to zero for now
    f.write("0*%d\n"%nband)

    # Exclude no regions
    f.write("n \n")

    # Close prep_spec
    f.write("-1 \n")
    f.write("EOF\n")
    f.write(" \n ")
    f.close()
    os.chmod(exec_file_name,0o777)

    logfile = os.path.join(utils.dirs["output"], "%s_skel.log"%alias); utils.rmsafe(logfile)
    if not dry:
        with open(logfile,'w') as hdl:
            sp = subprocess.run(["bash",exec_file_name], stdout=hdl, stderr=hdl, timeout=10.0)
        sp.check_returncode()

    time.sleep(1.0)
    log.info("    done writing to '%s'", skel_path)
    return skel_path

def calc_kcoeff_lbl(alias:str, formula:str, nc_xsc_path:str, dry:bool=False, maxpath:float=None):
    """Calculate k-coefficients for line absorption

    Takes netCDF file containing cross-sections as input. Outputs k-terms at given p,t points and bands specified in the skeleton file

    Parameters
    ----------
    alias : str
        Alias of spectral file
    formula : str
        Formula of absorber
    nc_xsc_path : str
        Input netCDF file containing cross-section data for range of p,t,nu, and for a range of gas fractions
        if it has the variable gas_frac

    dry : bool
        Dry run?
    maxpath : float
        Maximum absorptive pathlength [kg/m2] for this gas. Uses CCORRK_MAXPATH if None.

    Returns
    ----------
    str
        Path to file containing the new k-coefficients
    """

    # <EXAMPLE>
    #
    # Ccorr_k -F ${GAS_DATA_DIR}/${PT_FILE} \
    #   -R 1 400 -l 1 ${COL_MASS_K_H2O} -b 5.0e-4 \
    #   -s $skelfile +p -lk \
    #   -o $sp_dir/h2o_lwf_l -m $sp_dir/h2o_lwf_lm \
    #   -L $H2O_LBL_LWF \
    #   -sm $sp_dir/h2o_lwf_l_map.nc \
    #    > $sp_dir/h2o_lwf_log
    #
    # </EXAMPLE>

    log.info("Calculating k-coefficients for '%s' line absorption for '%s'...", formula, alias)

    # Check that files exist
    skel_path   = os.path.join(utils.dirs["output"], alias+"_skel.sf")
    pt_lbl      = os.path.join(utils.dirs["output"], "%s_pt_lbl.dat"%alias)
    for f in [nc_xsc_path, skel_path, pt_lbl]:
        if not os.path.exists(f):
            raise Exception("File not found: '%s'"%f)

    formula = formula.strip()
    absid = utils.absorber_id[formula]
    if maxpath is None:
        maxpath = CCORRK_MAXPATH
    log.info("    maxpath: %.2e kg/m2", maxpath)

    kcoeff_path  = os.path.join(utils.dirs["output"],"%s_%s_lbl.sf_k"%(alias,formula)); utils.rmsafe(kcoeff_path); utils.rmsafe(kcoeff_path+".nc")
    monitor_path = os.path.join(utils.dirs["output"],"%s_%s_mon.log"%(alias,formula)); utils.rmsafe(monitor_path)
    mapping_path = os.path.join(utils.dirs["output"],"%s_%s_map.nc"% (alias,formula)); utils.rmsafe(mapping_path)
    logging_path = os.path.join(utils.dirs["output"],"%s_%s.log"%    (alias,formula)); utils.rmsafe(logging_path)

    # Check wavelength range for this volatile
    with netcdf.LOCK:
        nc_nu = netcdf.read_netcdf_nu(nc_xsc_path)
        gas_fractions = netcdf.read_gas_fractions(nc_xsc_path)
    vol_wlmin = utils.wn2wl(nc_nu[-1]) * 1.0e-9 # convert nm to m
    vol_wlmax = utils.wn2wl(nc_nu[0])  * 1.0e-9 # convert nm to m

    # Read band edges [m]
    band_edgesm = read_band_edges(skel_path)
    nband = len(band_edgesm)-1

    # Get band range for this volatile
    vol_bands = []  # list of allowed bands
    for i in range(0,nband):
        b_lo = band_edgesm[i]      # short WL edge
        b_hi = band_edgesm[i+1]    # long WL edge
        if (vol_wlmin <= b_lo) and (vol_wlmax >= b_hi):  # if this band is entirely within volatile's domain
            vol_bands.append(i+1)
    iband = [ min(vol_bands) , max(vol_bands)]
    iband_revrev = [ nband-iband[1]+1 , nband-iband[0]+1 ]
    log.info("    band limits: " + str(iband_revrev))

    # Open executable file for writing
    exec_file_name = os.path.join(utils.dirs["output"],"%s_make_%s.sh"%(alias,formula)); utils.rmsafe(exec_file_name)
    f = open(exec_file_name, 'w+')

    f.write("Ccorr_k")
    f.write(" -F %s"%pt_lbl)                  # (Input) Pathname of file containing pressures and temperatures at which to calculate coefficients.
    f.write(" -R %d %d"%(iband[0],iband[1]))  # The range of spectral bands to be used
    f.write(" -l %s %.3e"%(absid, maxpath))  # Generate line absorption data. gas is the type number (identifier) of the gas to be considered. max−path is the maximum absorptive pathlength (kg/m2) for the gas
    f.write(" -tt %.3e"%CCORRK_TRANSPARENT_TOL)  # Threshold below which a band is treated as transparent

    match CCORRK_LBL_TOLTYPE:
        case 'n': f.write(f" -n {CCORRK_N_TERMS:d}")         # Use this many k-terms
        case 't': f.write(f" -t {CCORRK_T_RMSERR:.1e}")     # Calculate k-terms needed to keep RMS error in the transmission below this value
        case 'b': f.write(f" -b {CCORRK_B_MAXERR:.1e}")     # Calculate k-terms according to where absorption scaling peaks, keeping the maximum transmission error below this value
        case _: raise Exception("Invalid CCORRK_LBL_TOLTYPE: '%s'"%CCORRK_LBL_TOLTYPE)
    f.write(" -ns %d"%CCORRK_N_DIV_MAX)  # Maximum number of sub-bands per band allowed when fitting k-terms

    f.write(" -s %s"%skel_path)         # (Input) Path to skeleton spectral file (used to provide the spectral bands - will not be overwritten)
    f.write(" +p")                      # Planckian Weighting
    f.write(" -lk")                     # A look-up table will be used for the pressure/temperature scaling
    f.write(" -k")                      # Adjust for continuua
    if gas_fractions is not None:       # Mole fractions of the gas at which its lines are tabulated
        gf_path = os.path.join(utils.dirs["output"], "%s_%s_gf.dat"%(alias,formula))
        with open(gf_path, "w") as hdl:
            hdl.write("*BEGIN_DATA\n" + "".join("%.8e\n"%x for x in gas_fractions) + "*END\n")
        f.write(" -sb %s"%gf_path)
    f.write(" -o %s"%kcoeff_path)       # Output file, holding the correlated-k terms for each pressure/temperature
    f.write(" -m %s"%monitor_path)      # (Output) Pathname of monitoring file.
    f.write(" -L %s"%nc_xsc_path)       # (Input) Pathname of input netCDF file containing the absorption coefficients for each pressure/temperature pair
    f.write(" -sm %s"%mapping_path)     # (Output) Mapping from wavenumber- to g-space and corresponding k-term weights
    f.write(" -np %s"%CCORRK_NPROC)            # Doesn't seem to work for LbL calculation
    f.write(" \n ")

    f.close()
    os.chmod(exec_file_name,0o777)

    # Run
    log.info("    start")
    if not dry:
        with open(logging_path,'w') as hdl:  # execute using script so that the exact command is stored for posterity
            log.info("    please wait...")
            cmd = ["bash",exec_file_name]
            log.debug("    running: %s", " ".join(cmd))
            sp = subprocess.run(cmd, stdout=hdl, stderr=hdl)
        sp.check_returncode()

    time.sleep(1.0)
    log.info("    done writing to '%s'", kcoeff_path)

    # Check logfile
    with open(logging_path,'r') as hdl:
        logstr = str(hdl.read())
    if ("Execution ends" not in logstr) or ("Failure to converge in" in logstr):
        log.warning("-------------------------------------------")
        log.warning("An error may have occurred! Check logfile.")
        log.warning("-------------------------------------------")
        raise Exception("Ccorr_k reported an error while calculating LBL k-coefficients for '%s' - check logfile '%s'" % (formula, logging_path))

    return kcoeff_path

def calc_kcoeff_cia(alias:str, formula_A:str, formula_B:str, dnu:float, dry:bool=False,
                    continuum_path:str=None):
    """Calculate k-coefficients for continuum absorption

    Takes netCDF file containing cross-sections as input. Outputs k-terms at the required p,t,nu ranges.

    Parameters
    ----------
    alias : str
        Alias of spectral file
    formula_A : str
        Formula of absorber A
    formula_B : str
        Formula of absorber B
    dnu : float
        Wavenumber integration step [m-1]. MUST MATCH LBL FILE.

    dry : bool
        Dry run?
    continuum_path : str
        netCDF file with the self continuum of H2O. Uses the MT_CKD tables if None.

    Returns
    ----------
    str
        Path to file containing the new k-coefficients
    """

    # Re-order pair and check if valid
    p_in = [formula_A.strip(),formula_B.strip()]
    pair = get_cia_pair(p_in[0], p_in[1])
    if len(pair) == 0:
        return

    pair_ids = [utils.absorber_id[p] for p in pair]
    pair_str = "%s-%s"%(pair[0],pair[1])
    both_water = bool( (pair[0]=="H2O") and (pair[1]=="H2O"))
    log.info("Calculating k-coefficients for '%s' CIA for '%s'...", pair_str, alias)

    # Setup file (read) paths
    pt_cia       = os.path.join(utils.dirs["output"], "%s_pt_cia.dat"%alias)
    skel_path    = os.path.join(utils.dirs["output"], alias+"_skel.sf")
    check_files = [skel_path, pt_cia]

    if both_water:
        lbl_map_path  = os.path.join(utils.dirs["output"],"%s_H2O_map.nc"% alias)
        if MT_CKD_VERSION not in MT_CKD_FILES:
            raise Exception("Invalid MT_CKD_VERSION: '%s'"%MT_CKD_VERSION)
        mt_ckd_296    = os.path.join( utils.dirs["socrates"], "data", "continua", MT_CKD_FILES[MT_CKD_VERSION][0])
        mt_ckd_260    = os.path.join( utils.dirs["socrates"], "data", "continua", MT_CKD_FILES[MT_CKD_VERSION][1])
        check_files.append(lbl_map_path)
        check_files.extend([mt_ckd_260, mt_ckd_296] if continuum_path is None else [continuum_path])
    else:
        db_cia = os.path.join(utils.dirs["cia"], pair_str+".cia")
        check_files.extend([db_cia])

    for f in check_files:
        if not os.path.exists(f):
            raise Exception("File not found: '%s'"%f)

    # Read skeleton file for bands...
    band_edgesm = read_band_edges(skel_path)
    nband = len(band_edgesm)-1

    # Band range
    iband = [1, nband]

    # Setup file (write) paths
    kcoeff_path    = os.path.join(utils.dirs["output"],"%s_%s_cia.sf_k"%(alias,pair_str)); utils.rmsafe(kcoeff_path); utils.rmsafe(kcoeff_path+".nc")
    monitor_path   = os.path.join(utils.dirs["output"],"%s_%s_mon.log"%(alias, pair_str)); utils.rmsafe(monitor_path)
    mapping_path   = os.path.join(utils.dirs["output"],"%s_%s_map.nc"% (alias, pair_str)); utils.rmsafe(mapping_path)
    logging_path   = os.path.join(utils.dirs["output"],"%s_%s.log"%    (alias, pair_str)); utils.rmsafe(logging_path)

    # Open executable file for writing
    exec_file_name = os.path.join(utils.dirs["output"],"%s_make_%s.sh"%(alias,pair_str)); utils.rmsafe(exec_file_name)
    f = open(exec_file_name, 'w+')

    #    Handle water self-broadening as a special case
    if both_water:

        # Limit band range for MT_CKD case.
        #    Bands outside this range get no H2O-H2O continuum, but are still
        #    included in the spectral file for line absorption and other gases.
        if continuum_path is None:
            range_296 = read_ckd_range(mt_ckd_296)
            range_260 = read_ckd_range(mt_ckd_260)
            ckd_nurange = [ max(range_296[0], range_260[0]), min(range_296[1], range_260[1]) ]  # [cm-1]
        else:
            ckd_nurange = netcdf.read_netcdf_nu(continuum_path)[[0, -1]]
        ckd_bands = []  # list of allowed bands
        ckd_wlrange = [ 0.01/ckd_nurange[1] , 0.01/max(ckd_nurange[0], 1.0) ]  # Domain of the table or file, in metres
        for i in range(0,nband):
            b_lo = band_edgesm[i]      # short WL edge
            b_hi = band_edgesm[i+1]    # long WL edge
            # If this band is entirely within the domain; the skeleton holds 10 digits of each edge
            if (ckd_wlrange[0]*(1-1e-6) <= b_lo) and (ckd_wlrange[1]*(1+1e-6) >= b_hi):
                ckd_bands.append(i+1)

        if len(ckd_bands) == 0:
            log.warning("    No bands lie within the MT_CKD domain; skipping H2O-H2O continuum")
            f.close()
            utils.rmsafe(exec_file_name)
            return

        iband = [ min(ckd_bands) , max(ckd_bands)]
        iband_revrev = [ nband-iband[1]+1 , nband-iband[0]+1 ]  # doubly reversed (so it is printed the same as best_bands)

        log.info("    Using MT_CKD for '%s' (%g to %g cm-1) in bands %s"%(pair_str, ckd_nurange[0], ckd_nurange[1], iband_revrev))

        f.write("Ccorr_k")
        f.write(" -F %s"%pt_cia)
        f.write(" -R %d %d"%(iband[0], iband[1]))
        f.write(" -c %.3f"%CCORRK_CIA_CUTOFF)
        f.write(" -i %.3f"%dnu)
        f.write(" -ct %s %s %.3e"%(pair_ids[0], pair_ids[1], CCORRK_MAXPATH))
        f.write(" -tt %.3e"%CCORRK_TRANSPARENT_TOL)  # Threshold below which a band is treated as transparent

        match CCORRK_CIA_TOLTYPE:
            case 'n': f.write(f" -n {CCORRK_N_TERMS:d}")         # Use this many k-terms
            case 't': f.write(f" -t {CCORRK_T_RMSERR:.1e}")     # Calculate k-terms needed to keep RMS error in the transmission below this value
            case 'b': f.write(f" -b {CCORRK_B_MAXERR:1e}")     # Calculate k-terms according to where absorption scaling peaks, keeping the maximum transmission error below this value
            case _: raise Exception("Invalid CCORRK_CIA_TOLTYPE: '%s'"%CCORRK_CIA_TOLTYPE)
        f.write(" -ns %d"%CCORRK_N_DIV_MAX)  # Maximum number of sub-bands per band allowed when fitting k-terms

        if continuum_path is None:
            f.write(" -e %s %s"%(mt_ckd_296, mt_ckd_260))
        f.write(" -s %s"%skel_path)
        f.write(" +p")
        f.write(" -lk")
        f.write(" -o %s"%kcoeff_path)
        f.write(" -m %s"%monitor_path)
        f.write(" -L %s"%(continuum_path or mapping_path))  # Output with -e, input without
        f.write(" -lm %s"%lbl_map_path)
        f.write(" -np %s"%CCORRK_NPROC)
        f.write(" \n ")

        #   Ccorr_k -F $CONT_PT_FILE \
        # -R 1 400 -i 0.1 -ct 1 1 ${COL_H2OC} -t 5.0e-4 \
        # -e $CONT_H2O_S296 $CONT_H2O_S260 \
        # -s $skelfile +p -lk \
        # -o $sp_dir/h2o-h2o_lw_c -m $sp_dir/h2o-h2o_lw_cm \
        # -L $sp_dir/h2o-h2o_lw_clbl.nc \
        # -lw $sp_dir/h2o_lwf_l_map.nc \
        # > $sp_dir/h2o-h2o_lw_clog

    #    All other cases
    else:
        db_cia = os.path.join(utils.dirs["cia"], pair_str+".cia")

        log.info("    Using HITRAN CIA database for '%s'"%pair_str)

        # Copy of the database in the columns that Ccorr_k reads
        db_fixed = os.path.join(utils.dirs["output"],"%s_%s.cia"%(alias,pair_str)); utils.rmsafe(db_fixed)
        nset = write_cia_fixed(db_cia, db_fixed)
        log.info("    rewrote %d data sets to '%s'", nset, db_fixed)

        f.write("Ccorr_k")
        f.write(" -F %s"%pt_cia)
        f.write(" -CIA %s"%db_fixed)
        f.write(" -R %d %d"%(iband[0], iband[1]))
        f.write(" -i %.3f"%dnu)
        f.write(" -ct %s %s %.3e"%(pair_ids[0], pair_ids[1], CCORRK_MAXPATH))

        match CCORRK_CIA_TOLTYPE:
            case 'n': f.write(f" -n {CCORRK_N_TERMS:d}") # this many k-terms
            case 't': f.write(f" -t {CCORRK_T_RMSERR:.1e}") # calculate k-terms needed to keep RMS error in the transmission below this value
            case 'b': f.write(f" -b {CCORRK_B_MAXERR:1e}") # calculate k-terms according to where absorption scaling peaks, keeping the maximum transmission error below this value
            case _: raise Exception("Invalid CCORRK_CIA_TOLTYPE: '%s'"%CCORRK_CIA_TOLTYPE)

        f.write(" -s %s"%skel_path)
        f.write(" +p")
        f.write(" -lk")
        f.write(" -o %s"%kcoeff_path)
        f.write(" -m %s"%monitor_path)
        f.write(" -L %s"%mapping_path)
        f.write(" -np %d"%CCORRK_NPROC)
        f.write(" \n ")

    f.close()
    os.chmod(exec_file_name,0o777)

    log.info("    start")
    if not dry:
        with open(logging_path,'w') as hdl:  # execute using script so that the exact command is stored for posterity
            log.info("    please wait...")
            cmd = ["bash",exec_file_name]
            log.debug("    running: %s", " ".join(cmd))
            sp = subprocess.run(cmd, stdout=hdl, stderr=hdl)
        sp.check_returncode()

    time.sleep(1.0)
    log.info("    done writing to '%s'", kcoeff_path)

    # Check logfile
    with open(logging_path,'r') as hdl:
        logstr = str(hdl.read())
    if ("Execution ends" not in logstr) or ("Failure to converge in" in logstr):
        log.warning("-------------------------------------------")
        log.warning("An error may have occurred! Check logfile.")
        log.warning("-------------------------------------------")
        raise Exception("Ccorr_k reported an error while calculating CIA k-coefficients for '%s'-'%s' - check logfile '%s'" % (formula_A, formula_B, logging_path))

    return kcoeff_path


def calc_waterdroplets(alias:str, dry:bool=False):
    """Calculate water droplet scattering properties.

    Adapted from the SOCRATES tutorial and other code written by Ryan Boukrouche.

    Parameters
    ----------
    alias : str
        Alias of spectral file
    dry : bool
        Dry run?

    Returns
    ----------
    str
        Path to scattering properties fit
    """

    # Check that input files exist
    skel_path    = os.path.join(utils.dirs["output"], alias+"_skel.sf")
    drop_data    = os.path.join(utils.dirs["socrates"], "data", "cloud", "scatter_drop_type5")
    check_files = [skel_path]
    for f in check_files:
        if not os.path.exists(f):
            raise Exception("File not found: '%s'"%f)

    log.info("Calculating water droplet optical properties for '%s'...", alias)

    # Output paths
    fit_path       = os.path.join(utils.dirs["output"],"%s_droplet.sct"%     alias); utils.rmsafe(fit_path)
    monitor_path   = os.path.join(utils.dirs["output"],"%s_droplet_mon.log"% alias); utils.rmsafe(monitor_path)
    logging_path   = os.path.join(utils.dirs["output"],"%s_droplet.log"%     alias); utils.rmsafe(logging_path)
    exec_file_name = os.path.join(utils.dirs["output"],"%s_make_droplet.sh"% alias); utils.rmsafe(exec_file_name)

    # Write command
    f = open(exec_file_name, 'w+')

    f.write("Cscatter_average ")
    f.write(" -s %s"%skel_path) # Skeleton spectral file
    f.write(" -P 1")            # Moments to be calculated
    f.write(" -t")              # Method for thick averaging
    f.write(" -p %.2f"%PADE_TEMPERATURE)               # Planckian weighting, temperature [K]
    f.write(" -f 5 %s %s 1.e3"%(fit_path,monitor_path))     # Fit type (pade=5), output fit file, monitor file, density of material [kg m-3]
    f.write(" %s"%drop_data)    # (Input) Droplet scattering data
    f.write(" \n")

    f.close()
    os.chmod(exec_file_name,0o777)

    log.info("    start")
    if not dry:
        with open(logging_path,'w') as hdl:  # execute using script so that the exact command is stored for posterity
            log.info("    please wait...")
            cmd = ["bash",exec_file_name]
            log.debug("    running: %s", " ".join(cmd))
            sp = subprocess.run(cmd, stdout=hdl, stderr=hdl)
        sp.check_returncode()

    time.sleep(1.0)
    log.info("    done writing to '%s'", fit_path)

    return fit_path


def _fmt_e13(x:float) -> str:
    """Format a value like Fortran 1PE13.6, as read back by read_spectrum."""
    s = "%.6E" % x
    m, e = s.split("E")
    if len(e) > 3:
        # Fortran Ew.d drops the 'E' for exponents beyond two digits
        s = m + e
    return "%13s" % s

def _parse_fortran_float(tok:str) -> float:
    """Parse a number written with Fortran E editing, including the form 1.0-120."""
    try:
        return float(tok)
    except ValueError:
        return float(re.sub(r"(?<=[0-9.])([+-][0-9]+)$", r"E\1", tok))

def _parse_fortran_line(line:str) -> np.ndarray:
    """Parse all numbers on a line of Fortran E-edited values."""
    return np.array([_parse_fortran_float(t) for t in line.split()], dtype=float)

def _read_lookup_numbers(lines:list, i:int, n:int):
    """Read n whitespace-separated numbers starting at line i. Returns (values, next line)."""
    vals = []
    while len(vals) < n:
        vals += list(_parse_fortran_line(lines[i]))
        i += 1
    if len(vals) != n:
        raise Exception("Unexpected number of values in lookup table near line %d" % i)
    return np.array(vals, dtype=float), i

def _is_numeric_line(line:str) -> bool:
    """Whether a line is non-empty and holds only numbers (including NaN)."""
    if len(line.split()) == 0:
        return False
    try:
        _parse_fortran_line(line)
    except ValueError:
        return False
    return True

def fill_nan_lookup(kpath:str) -> tuple:
    """Fill NaN values in the k-coefficient lookup tables of an assembled spectral file.

    Ccorr_k can give NaN k-terms where its Planck weights underflow at low temperature
    (exp(-hc*nu/kT) < ~1e-308, e.g. T=25 K for nu > ~12300 cm-1). Each NaN is replaced
    by linear interpolation in temperature along its row of the table (same band, gas,
    k-term, pressure), with constant extrapolation beyond the outermost valid values.
    This matches how SOCRATES interpolates the table, and clamps temperatures to its
    range, so a layer colder than the lowest valid point sees that point's value.
    Rows with no valid values at all are set to zero.

    Parameters
    ----------
    kpath : str
        Path to the k-coefficient file (.sf_k) written by prep_spec

    Returns
    ----------
    tuple
        Number of values interpolated, number of values set to zero
    """

    with open(kpath,'r') as hdl:
        lines = hdl.readlines()

    block_types = {"k-table":"gas", "continuum k-table":"cont", "temperature k-tables":"tgas"}
    block  = None   # type of the current lookup block
    t_grid = None   # temperatures of each row, indexed by pressure [n_pre, n_tmp]
    t_gas  = {}     # temperatures per gas, for the temperature k-tables
    n_fill = 0
    n_zero = 0

    i = 0
    while i < len(lines):
        s = lines[i].strip()

        if s.startswith("*BLOCK"):
            block = block_types.get(s.split(":",1)[1].strip(), None)
            i += 1
            continue
        if (block is None) or (s == ""):
            i += 1
            continue

        if s.startswith("Lookup table:") and ("pressures" in s):
            # pressure-temperature grid: each row is p followed by its temperatures
            n_pre = int(s.split(":")[1].split()[0])
            n_tmp = int(s.split(",")[1].split()[0])
            vals, i = _read_lookup_numbers(lines, i+1, n_pre*(n_tmp+1))
            t_grid = vals.reshape(n_pre, n_tmp+1)[:,1:]
            continue
        if s.startswith("Lookup table:") and s.endswith("temperatures."):
            # continuum temperature grid
            n_tmp = int(s.split(":")[1].split()[0])
            vals, i = _read_lookup_numbers(lines, i+1, n_tmp)
            t_grid = vals.reshape(1, n_tmp)
            continue
        if s.startswith("Lookup table for gas"):
            igas  = int(s.split("gas")[1].split(":")[0])
            n_tmp = int(s.split(":")[1].split()[0])
            t_gas[igas], i = _read_lookup_numbers(lines, i+1, n_tmp)
            continue

        if s.startswith("Band:"):
            if block == "tgas":
                igas   = int(s.split("gas:")[1].split(",")[0])
                t_grid = t_gas[igas].reshape(1, -1)
            if t_grid is None:
                raise Exception("Lookup table data before its grid in '%s'" % kpath)
            n_pre, n_tmp = t_grid.shape

            # Data lines run until the next blank or header line
            j = i+1
            while (j < len(lines)) and _is_numeric_line(lines[j]):
                j += 1

            # Each row of n_tmp values starts on a new line, six values per line
            lpr = (n_tmp + 5) // 6
            if (j-i-1) % lpr != 0:
                raise Exception("Malformed lookup table at line %d of '%s'" % (i+1, kpath))
            for r, l0 in enumerate(range(i+1, j, lpr)):
                if "NaN" not in "".join(lines[l0:l0+lpr]):
                    continue
                row = _parse_fortran_line("".join(lines[l0:l0+lpr]))
                bad = np.isnan(row)
                if np.all(bad):
                    row[:] = 0.0
                    n_zero += n_tmp
                else:
                    # rows are ordered with pressure as the fastest-varying index
                    t = t_grid[r % n_pre]
                    row[bad] = np.interp(t[bad], t[~bad], row[~bad])
                    n_fill += np.count_nonzero(bad)
                for k in range(lpr):
                    lines[l0+k] = "".join(_fmt_e13(v) for v in row[6*k:6*k+6]) + "\n"
            i = j
            continue

        i += 1

    with open(kpath,'w') as hdl:
        hdl.writelines(lines)

    return n_fill, n_zero

def assemble(alias:str, volatile_list:list, dry:bool=False):
    """Assemble final spectral file.

    Takes in skeleton spectral file and k-coefficients. Adds:
     - line absorption
     - continuum absorption
     - water droplet scattering properties

    Does not add thermal emission, Rayleigh scattering, aerosols.

    Parameters
    ----------
    alias : str
        Alias of spectral file
    volatile_list : str
        List of volatiles

    dry : bool
        Dry run?

    Returns
    ----------
    str
        Path to file
    """


    # <EXAMPLE>
    #
    # echo 'Constructing spectral file'
    # prep_spec << EOF > ${specfile}_log 2>&1
    # $skelfile                 # skeleton file
    # n                         # don't overwrite
    # $specfile                 # output file
    # 6                         # add thermal emission
    # n                         #     no filter
    # t                         #     tabulated planck function
    # 60 540                    #     table range
    # 500                       #     table npoints
    # 5                         # add k-terms
    # $sp_dir/h2o_lwf_l         #     path to esft data
    # 5                         # add k-terms
    # y                         #     append
    # $sp_dir/co2_lw_l          #     path to esft data
    # 5                         # add k-terms
    # y                         #     append
    # $sp_dir/so2_lw_l          #     path to esft data
    # 19                        # add CIA
    # $sp_dir/h2o-h2o_lw_c      #     path to esft data
    # 19                        # add CIA
    # y                         #     append
    # $sp_dir/co2-co2_lw_c      #     path to esft data
    # 10                        # add droplet parameters in each band.
    # 5                         #     droplet type
    # $sp_dir/fit_lw_drop5      #     path to fit file
    # 1.50000E-06 5.00000E-05   #     droplet parameters
    # 11                        # add aerosol parameters in each band
    # $sp_dir/sulphuric_lw.avg  #     ?
    # 12                        # add ice crystal parameters in each band
    # 8                         #     ?
    # $sp_dir/fit_lw_ice8       #     ?
    # -1                        # done
    # EOF
    #
    # </EXAMPLE>

    # Check that files exist
    skel_path   = os.path.join(utils.dirs["output"], alias+"_skel.sf")
    for f in [skel_path]:
        if not os.path.exists(f):
            raise Exception("File not found: '%s'"%f)

    # Write script
    log.info("Assembling final spectral file for '%s'...", alias)
    spec_path = os.path.join(utils.dirs["output"], alias+".sf"); utils.rmsafe(spec_path)
    logging_path   = os.path.join(utils.dirs["output"],"%s_assemble.log"%    alias); utils.rmsafe(logging_path)
    exec_file_name = os.path.join(utils.dirs["output"],"%s_make_assemble.sh"%alias); utils.rmsafe(exec_file_name)
    f = open(exec_file_name,'w+')

    #    point to input/output spectral files
    f.write("prep_spec <<EOF\n")
    f.write(skel_path + "\n")
    f.write("n \n")
    f.write("%s \n" % spec_path)

    #    add line absorption
    lblcount = 0
    lbl_included = []
    for i,v in enumerate(volatile_list):
        lbl_path = os.path.join(utils.dirs["output"], "%s_%s_lbl.sf_k"%(alias, v))
        if os.path.exists(lbl_path):
            lbl_included.append(v)
            f.write("5 \n")
            if lblcount > 0:
                f.write("y \n")
            f.write("%s \n"%lbl_path)
            lblcount += 1
    log.info("    line absorption: " + (" ".join(lbl_included) if lbl_included else "(none)"))

    #    add CIA
    cia_count = 0
    cia_included = []
    for i,p in enumerate(utils.cia_pairs):
        if ((p[0] in volatile_list) and (p[1] in volatile_list)):

            pair_str = p[0]+"-"+p[1]
            cia_path = os.path.join(utils.dirs["output"],"%s_%s_cia.sf_k"%(alias,pair_str))

            if os.path.exists(cia_path):

                cia_included.append(pair_str)

                f.write("19 \n")
                if cia_count > 0:
                    f.write("y \n")
                f.write("%s \n"%cia_path)

                cia_count += 1
    log.info("    CIA: " + (" ".join(cia_included) if cia_included else "(none)"))

    #    add water droplets
    droplet_path = os.path.join(utils.dirs["output"],"%s_droplet.sct"%alias)
    if os.path.exists(droplet_path):

        f.write("10 \n")                        # Block 10
        f.write("5 \n")                         # Droplet type
        f.write("%s \n"%droplet_path)           # Fit data
        f.write(f"{PADE_FIT_MIN} {PADE_FIT_MAX} \n")   # Pade fits

        log.info("    water droplets: yes")
    else:
        log.info("    water droplets: no")

    #    add aerosols
    log.info("    aerosols: (none)")

    #    add ice
    log.info("    ice: (none)")

    #    done
    f.write("-1 \n")
    f.write("EOF\n")
    f.write(" \n ")
    f.close()
    os.chmod(exec_file_name,0o777)

    # Execute script
    log.info("    start")
    if not dry:
        with open(logging_path,'w') as hdl:
            log.info("    please wait...")
            cmd = ["bash",exec_file_name]
            log.debug("    running: %s", " ".join(cmd))
            sp = subprocess.run(cmd, stdout=hdl, stderr=hdl)
        sp.check_returncode()

    log.info("    done writing to '%s'", spec_path)

    # Check for NaN values
    for ext in ("","_k"):
        check_path = spec_path + ext
        contains_nan = False
        with open(check_path,'r') as hdl:
            if "NaN" in hdl.read():
                contains_nan = True
                log.error("-------------------------------------------")
                log.error("Assembled spectral file '%s' contains NaN values" % check_path)
                log.error("-------------------------------------------")

        # Fill NaNs in the lookup tables from valid neighbours in temperature
        if REPLACE_NAN and contains_nan and (ext == "_k"):
            n_fill, n_zero = fill_nan_lookup(check_path)
            log.warning("Filled %d NaN values in '%s' by interpolation in temperature" % (n_fill, check_path))
            if n_zero > 0:
                log.warning("Set %d NaN values to zero in '%s' (rows with no valid values)" % (n_zero, check_path))
            with open(check_path,'r') as hdl:
                contains_nan = "NaN" in hdl.read()

        # Replace any remaining NaNs with zeros
        if REPLACE_NAN and contains_nan:
            log.warning("Replacing NaN value in '%s'" % check_path)
            with open(check_path,'r') as hdl:
                lines = hdl.readlines()
            with open(check_path,'w') as hdl:
                for line in lines:
                    if "NaN" in line:
                        line = line.replace("         NaN","0.000000E+00")
                    hdl.write(line)


    # Calculate checksum
    # spectral file
    chk_path = os.path.join(utils.dirs["output"], alias+".chk"); utils.rmsafe(chk_path)
    with open(chk_path,'w') as hdl:
        hdl.write("%s \n" % utils.checksum(spec_path))

    # lookup table
    chk_path = os.path.join(utils.dirs["output"], alias+".chk_k"); utils.rmsafe(chk_path)
    with open(chk_path,'w') as hdl:
        hdl.write("%s \n" % utils.checksum(spec_path+"_k"))

    return spec_path
