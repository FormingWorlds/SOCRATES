# Line opacity programs and files

Which options, data and files do the programs for line lists have? This page lists them. [From line lists to opacities](../Explanations/line_opacities.md) explains the physics, and [Opacity of a gas from its line list](../Tutorials/line_opacities.md) is a worked run.

---

## Programs

Run the programs in the folder `spectraltools/`, after `. ./set_rad_env`. Each one has `--help`.

| Program | Arguments | Options |
|---|---|---|
| `Tsum_lines.py` | gas; result (`.npz`) | `--processes`: files of the list that are read at the same time (default 4). `--hitran <par> <q>`: line file and partition function of O<sub>3</sub>, needed for O<sub>3</sub> only |
| `Tmake_crosssections.py` | gas; line sums (`.npz`); result (`output/<alias>_<gas>.nc`) | `--threads`: temperatures that are done at the same time (default 4). `--length`: another length of an exponential wing [cm<sup>-1</sup>] |
| `Tmake_spectralfile_lines.py` | alias; number of bands | `--gases`: gases, the most important one first (default: the 14 gases below). `--jobs`: fits at the same time (default 4). `--threads`: threads of each fit (default 4) |

The axes are fixed: 18 pressures from 10<sup>-5</sup> to 10<sup>4</sup> bar, 57 temperatures from 25 to 5000 K, and wavenumbers from 10 to 50,000 cm<sup>-1</sup> in steps of 0.025 cm<sup>-1</sup>. They are the axes of the [Proudspire](proteus_spectral_file_reference.md#proudspire) files.

---

## Gases

The half width $\gamma$ of a line at 1 atm and 296 K, in a gas of its own kind, changes with temperature as $(296\,\mathrm{K}/T)^n$. "Wing" names the factor that the Lorentz shape gets at the distance $d$ from the line. The [Explanation](../Explanations/line_opacities.md#the-far-wing) gives the sources of these factors.

| Gas | Line list | $\gamma$ [cm<sup>-1</sup> atm<sup>-1</sup>] | $n$ | Wing |
|---|---|---|---|---|
| H<sub>2</sub>O | POKAZATEL | 0.4 | 0.70 | above 500 K $e^{-d/600}$; below 400 K the line ends at 25 cm<sup>-1</sup> |
| H<sub>2</sub> | RACPPK | 0.002 | 0.90 | $e^{-d/40}$ |
| CO<sub>2</sub> | Dozen | 0.094 | 0.68 | measured, 3 ranges of wavenumber |
| CO | 4thplus | 0.067 | 0.73 | measured, two sides |
| O<sub>2</sub> | SWYT | 0.048 | 0.79 | $e^{-d/40}$ |
| O<sub>3</sub> | HITRAN | 0.076 | 0.74 | the line ends at 40 cm<sup>-1</sup> |
| CH<sub>4</sub> | MM | 0.076 | 0.84 | measured in CO<sub>2</sub> |
| SO<sub>2</sub> | ExoAmes | 0.414 | 0.85 | $e^{-d/40}$ |
| OCS | OYT8 | 0.159 | 0.66 | $e^{-d/40}$ |
| S<sub>2</sub> | Gomez | 0.07 | 0.50 | $e^{-d/40}$ |
| H<sub>2</sub>S | AYT2 | 0.159 | 0.75 | $e^{-d/40}$ |
| N<sub>2</sub> | WCCRMT | 0.047 | 0.53 | $e^{-d/40}$ |
| NH<sub>3</sub> | CoYuTe | 0.443 | 1.00 | $e^{-d/40}$ |
| HCN | Harris | 0.916 | 0.32 | $e^{-d/40}$ |

- H<sub>2</sub>O has a second width of 0.1 cm<sup>-1</sup> atm<sup>-1</sup> for collisions with other gases. The width of O<sub>3</sub> is that in air.
- The lists come from [ExoMol](https://www.exomol.com), that of O<sub>3</sub> from [HITRAN](https://hitran.org).
- `LISTS` in `src/lines.py` and `GASES` in `src/wings.py` hold these values, with the source of each width and exponent in a comment.

---

## Line sums (`.npz`)

| Variable | Shape | Unit | Meaning |
|---|---|---|---|
| `strength` | 4,160,000 × 57 | cm per molecule | sum of the strengths of all lines in a bin of 0.0125 cm<sup>-1</sup>, from 0 to 52,000 cm<sup>-1</sup> |
| `temperatures` | 57 | K | temperatures |
| `n_lines` | 1 | | number of lines in the list |
| `gas` | 1 | | formula of the gas |

The file has 0.95 GB. While the program runs, the folder `<name>_parts` holds one file for each file of the list. A second run after a stop uses them again.

---

## Cross-sections (`.nc`)

`Ccorr_k` reads this file. The points of pressure and temperature are one list, `pt_pair`, in which the temperature changes fastest.

| Variable | Dimensions | Unit | Meaning |
|---|---|---|---|
| `p_calc` | `pt_pair` | Pa | pressure |
| `t_calc` | `pt_pair` | K | temperature |
| `nu` | `nu` | m<sup>-1</sup> | wavenumber |
| `gas_frac` | `gas_frac` | | mole fraction of the gas; only for H<sub>2</sub>O (0, 0.1 and 1) |
| `kabs` | (`gas_frac`,) `pt_pair`, `nu` | m<sup>2</sup> kg<sup>-1</sup> | absorption per mass of the gas |

The attribute `title` names the gas, and `line_shape` holds the width, the exponent and the wing that made the file. A file has about 8 GB, that of H<sub>2</sub>O 25 GB.

The self continuum of H<sub>2</sub>O, `<alias>_continuum.nc`, has the same form. Its `kabs` is per mass density of H<sub>2</sub>O squared, in m<sup>5</sup> kg<sup>-2</sup>.

---

## Spectral file

`Tmake_spectralfile_lines.py` writes `<alias>.sf` and `<alias>.sf_k`, their checksums, and a log with all settings and the line shape of each gas. The format is that of the other [PROTEUS spectral files](proteus_spectral_file_reference.md), with two additions:

- The k-table of H<sub>2</sub>O has an axis for the mole fraction.
- The k-terms fit columns of up to 10<sup>6</sup> kg m<sup>-2</sup> of a gas, the mass above a pressure of 100 bar at 10 m s<sup>-2</sup>.

---

## When a program stops

| Program | Reason |
|---|---|
| `Tsum_lines.py` | more than 1 % of the lines that ExoMol states are missing; a download is too short after 6 attempts; a line names an unknown level or has a negative coefficient; the sum over the levels and the partition function of the list differ by more than 1 % at the end of the table; parts of an earlier run belong to other temperatures or another partition function |
| `Tmake_crosssections.py` | the line sums belong to another gas; a strength is negative or not a number; a spectrum loses or gains more than 1 % of the strength of its lines |
| `Tmake_spectralfile_lines.py` | a cross-section file is missing, or belongs to another gas, other axes or other mole fractions; a fit does not converge |
