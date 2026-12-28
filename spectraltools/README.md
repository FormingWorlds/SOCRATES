# SpectralFile tools

This subdirectory is not part of the original SOCRATES repository. It is distributed under the 3-Clause BSD License.

### Overview

Computing k-coefficients from a line-list is very expensive because there can be a large number of transitions for a single molecule. To speed this up, it is useful to split the process into two steps:
1. Calculating cross-sections from a line-list (at line resolution).
2. Calculating k-coefficients from the cross-sections (at a lower resolution).

Step 1 is by far the slowest, so it is helpful to use pre-computed opacities. These tools aim to generalise the creation of SpectralFiles from pre-computed opacity tables by converting them into a common netCDF format. These netCDF files can then be read by SOCRATES when generating SpectralFiles with the required properties.

**You will need to download the source cross-sections yourself**. For a given database (`db`) and absorber (`ab`), the files should be placed in the directory `data/db/ab/`. All output files will be written to `output/`, which **you will also need to create yourself** or create a symbolic link called `output` which points to another extant location. The tools are primarily targeted at parsing cross-sections from DACE, with other databases partially supported for comparison purposes. It is recommended that you download cross-sections using the `Tinterpolate_dace.py` tool, and then generate spectral files using `Tmake_spectralfile.py`.

These tools all operate by storing the spectral absorption cross-section (versus wavenumber) of an absorber (at a given temperature and pressure) in an `xsec` Python object. This is defined in `src/cross.py`. The various sources can be loaded into this object, and then written as a netCDF, plotted, or otherwise manipulated as required.

**Ultraviolet range**. It is possible to enable the option that takes into consideration the ultraviolet opacities of gases when the compiling the spectral files. To do this, set `UV=True` in the script `Tmake_spectralfile.py`. As with the other data, you will need to obtain these cross-sections and wavenumbers (same file) for each molecule before running the `Tmake_spectralfile.py` script. The data should be placed inside the folder `spectraltools/data/moleculesUV/`. It's required to have a resolution of 0.01 cm-1. Take care to ensure that your UV files end where DACE starts (if there is a gap between the two datasets, near-zero cross-section values can be used to pad the UV data).

**Plotting**. For every molecule, a plot is created with wavelength in the x-axis and cross-section in the y-axis. It can be changed by modifying the xaxis (`Tmake_spectralfile.py`).

**Existing Spectral Files**. Read `INFOSpectralFiles.md` for details and how to download and use existing spectral files. Contains: number of bands, absorbers and continua used and sources. Honeyside is the suggested file for magma world simulations (common absorbers and up-to-date DACE opacities). For synthetic observations, high-resolution files are recommended (4096 resolution).

### Content

| Tool                     | Description   |
|--------------------------|---------------|
| `Tmake_spectralfile.py`  | Generate a spectral file for the specified absorbers and wavenumber/pressure/temperature range |
| `Tsum_lines.py`          | Sum all lines of an ExoMol list (O3: of a HITRAN file) on a fine wavenumber grid, at 57 temperatures |
| `Tmake_crosssections.py` | Give the summed lines their pressure, Doppler and far-wing shape, and write the netCDF file of the gas |
| `Tmake_spectralfile_lines.py` | Make a spectral file from these netCDF files, with the gases, bands and axes of Proudspire |
| `Tconvert_dace.py`       | Convert DACE binary files into the netCDF format for the specified absorber   |
| `Tdownload_cia.py`       | Download CIA databases from the HITRAN website into `data/cia/` |
| `Tplot_absorption.py`    | Plot absorption cross-section versus wavenumber  |
| `Tcalc_checksum.py`      | Calculate the BLAKE2b checksum of a file in order to verify its integrity  |
| `Tinterpolate_dace.py`   | Download interpolated cross-sections from DACE at the requested pressure/temperature values  |
| `Tclean_output.py`       | Clean output directory, retaining netCDF files for future use (use --help for info)  |


### From line lists to a spectral file

Three programs make a spectral file from the line lists, without cross-sections from another source. Run them in this folder, after `. ./set_rad_env`; each has `--help`. For a file with CO as its only gas:

```bash
python Tsum_lines.py CO output/CO_sums.npz --processes 4
python Tmake_crosssections.py CO output/CO_sums.npz output/Test_CO.nc --threads 4
python Tmake_spectralfile_lines.py Test 64 --gases CO --jobs 1
```

1. `Tsum_lines.py` reads the list from the ExoMol server as a stream and stores the strength of all lines in each bin of 0.0125 cm⁻¹, for each temperature. No list is kept on disk. A run that stopped continues with the files that are not done yet. ExoMol has no list of O3: `--hitran <file.par> <q16.txt>` names a line file of [HITRAN](https://hitran.org/lbl/) and the [partition function](https://hitran.org/data/Q/q16.txt) of <sup>16</sup>O<sub>3</sub>. CH4 needs `--hitran` too, with the lines of HITEMP2020 and the partition function of its ExoMol list.
2. `Tmake_crosssections.py` gives the lines of each gas one pressure width (the table `GASES` in `src/wings.py`), a Doppler width, and a far wing from measurements. A line keeps its full strength at every pressure; the program stops if a spectrum between 0 and 52,000 cm⁻¹ loses more than 1 %. Only the lines of O3 and of cold steam are cut on purpose. The netCDF file of a gas has about 8 GB, and that of H2O, with three mole fractions, 25 GB.
3. `Tmake_spectralfile_lines.py` fits the k-coefficients of all gases and pairs of gases. It needs the collision-induced absorption of `Tdownload_cia.py` for the pairs, and it refuses a netCDF file of another gas or grid.

The tests need `pytest` and `hypothesis`, and `gfortran` for the Fortran parts: `python -m pytest tests`. The comparison with measured spectra ([validation page](../docs/Validation/line_opacities.md)) needs `proteus-mpl` and the ExoMol server: `python -m pytest tests -m reference_pinned -rs`. Its case for CO2 reads `output/CO2_sums.npz` and is skipped without it; `python Tsum_lines.py CO2 output/CO2_sums.npz --processes 8` makes this file in about 20 minutes. [From line lists to opacities](../docs/Explanations/line_opacities.md) explains the physics.

### Requirements

* SOCRATES
   - Must have been compiled
   - Executables have been added to your `PATH` variable using `. ./set_rad_env`
* Python (version >= 3.11) and the following libraries
   - numpy
   - netcdf4
   - glob
   - shutil
   - requests
   - hashlib
   - matplotlib
   - dace-query
   - h5py
   - scipy and pandas (`Tsum_lines.py`, `Tmake_crosssections.py`)

### Online sources
* DACE (https://dace.unige.ch/opacityDatabase/)
* ExoMol (https://exomol.com/data/data-types/xsec/)
* HITRAN (https://hitran.org/xsc/)
* HITRAN CIA (https://hitran.org/cia/)
* MT_CKD H2O (https://github.com/AER-RC/MT_CKD_H2O)

