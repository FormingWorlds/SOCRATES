# Line opacity programs and files

Which options, data and files do the programs for line lists have? This page lists them. [From line lists to opacities](../Explanations/line_opacities.md) explains the physics, and [Opacity of a gas from its line list](../Tutorials/line_opacities.md) is a worked run.

---

## Programs

Run the programs in the folder `spectraltools/`, after `. ./set_rad_env`. Each one has `--help`.

| Program | Arguments | Options |
|---|---|---|
| `Tsum_lines.py` | gas; result (`.npz`) | `--processes`: files of the list that are read at the same time (default 4). `--hitran <par> <q>`: line file in the HITRAN format, plain or `.bz2`, and partition function; needed for O<sub>3</sub> and CH<sub>4</sub> only |
| `Tmake_crosssections.py` | gas; line sums (`.npz`); result (`output/<alias>_<gas>.nc`) | `--threads`: temperatures that are done at the same time (default 4). `--length`: another length of the wing [cm<sup>-1</sup>], for H<sub>2</sub>O and the gases with $e^{-d/40}$ |
| `Tmake_spectralfile_lines.py` | alias; number of bands | `--gases`: gases, the most important one first (default: the 14 gases below). `--jobs`: fits at the same time (default 4); each one uses 1 CPU and at least 2.5 MB of memory for each band (H2O: 4.9 MB), which is 5.0 GB (H2O: 10.1 GB) for 2,048 bands. The program refuses a folder whose paths have more than 132 characters |

For the pressures and temperatures of the Earth's atmosphere, make a file with 64 bands or more: 32 bands are [too few for thin air](../Validation/line_opacities.md#heat-radiation-of-the-air-in-the-tropics).

The axes are fixed: 18 pressures from 10<sup>-5</sup> to 10<sup>4</sup> bar, 57 temperatures from 25 to 5000 K, and wavenumbers from 10 to 50,000 cm<sup>-1</sup> in steps of 0.025 cm<sup>-1</sup>. They are the axes of the [Proudspire](proteus_spectral_file_reference.md#proudspire) files.

---

## Gases

The half width $\gamma$ of a line at 1 atm and 296 K, in a gas of its own kind (for O<sub>3</sub>, NH<sub>3</sub> and HCN: in air), changes with temperature as $(296\,\mathrm{K}/T)^n$. "Wing" names the factor that the Lorentz shape gets at the distance $d$ from the line [cm<sup>-1</sup>].

| Gas | Line list | $\gamma$ [cm<sup>-1</sup> atm<sup>-1</sup>] | $n$ | Wing |
|---|---|---|---|---|
| H<sub>2</sub>O | POKAZATEL | 0.4 | 0.70 | above 500 K $e^{-d/600}$; below 400 K the line ends at 25 cm<sup>-1</sup> |
| H<sub>2</sub> | RACPPK | 0.002 | 0.90 | $e^{-d/40}$ |
| CO<sub>2</sub> | Dozen | 0.094 | 0.68 | measured, 3 ranges of wavenumber |
| CO | 4thplus | 0.067 | 0.73 | measured, two sides |
| O<sub>2</sub> | SWYT | 0.048 | 0.79 | $e^{-d/40}$ |
| O<sub>3</sub> | HITRAN | 0.076 | 0.74 | the line ends at 40 cm<sup>-1</sup> |
| CH<sub>4</sub> | MM, HITEMP2020 | 0.076 | 0.84 | measured in CO<sub>2</sub> |
| SO<sub>2</sub> | ExoAmes | 0.414 | 0.85 | $e^{-d/40}$ |
| OCS | OYT8 | 0.159 | 0.66 | $e^{-d/40}$ |
| S<sub>2</sub> | Gomez | 0.07 | 0.50 | $e^{-d/40}$ |
| H<sub>2</sub>S | AYT2 | 0.159 | 0.75 | $e^{-d/40}$ |
| N<sub>2</sub> | WCCRMT | 0.047 | 0.53 | $e^{-d/40}$ |
| NH<sub>3</sub> | CoYuTe | 0.09 | 0.72 | $e^{-d/40}$ |
| HCN | Harris | 0.107 | 0.80 | $e^{-d/40}$ |

- H<sub>2</sub>O has a second width of 0.1 cm<sup>-1</sup> atm<sup>-1</sup> for collisions with other gases.
- O<sub>3</sub>, NH<sub>3</sub> and HCN are trace gases in most atmospheres, so they have the width in air. Each other gas has one width, that of the pure gas: [Limits](../Explanations/line_opacities.md#limits) says what this does to a trace of SO<sub>2</sub>, H<sub>2</sub>S or OCS.
- The lists come from [ExoMol](https://www.exomol.com), that of O<sub>3</sub> from [HITRAN](https://hitran.org).
- CH<sub>4</sub> has two lists: [Methane: two lists](../Explanations/line_opacities.md#methane-two-lists) says which one counts where. The file `06_HITEMP2020.par.bz2` needs a free account at [HITEMP](https://hitran.org/hitemp/). Its partition function is that of MM, [`12C-1H4__MM.pf`](https://www.exomol.com/db/CH4/12C-1H4/MM/12C-1H4__MM.pf): the table of HITRAN ends at lower temperature. The program also keeps the sum of each list, in `<result>_MM.npz` and `<result>_HITEMP2020.npz`.
- `LISTS` in `src/lines.py` and `GASES` in `src/wings.py` hold these values, with the source of each width and exponent in a comment.

---

## Far wings

What is the source of each wing factor? Outside the temperatures in this table, a factor keeps its value at the limit. [The far wing](../Explanations/line_opacities.md#the-far-wing) explains what the factors do.

| Gas | Factor | Temperature | Source |
|---|---|---|---|
| CO<sub>2</sub> | measured in CO<sub>2</sub> | 200 to 750 K | Chaverot et al. (2025)[^cite-chaverot2025], Tables 1 to 3 |
| CO | measured in CO | 292 K | Brodbeck et al. (1994)[^cite-brodbeck1994], Table I |
| CH<sub>4</sub> | measured in CO<sub>2</sub> at room temperature | calculated for 200 to 400 K | Tran et al. (2022)[^cite-tran2022], Eq. 5 |
| H<sub>2</sub>O above 500 K | $e^{-d/600}$ | 575 to 875 K | tested on Hartmann et al. (1993)[^cite-hartmann1993], Tables 1 to 3: [far wings of steam](../Validation/line_opacities.md#far-wings-of-steam-at-575-to-875-k) |
| O<sub>3</sub> | none: a line ends at 40 cm<sup>-1</sup> | | only for cold, thin gas |
| other gases | $e^{-d/40}$ | | no measurement; close to CO, CO<sub>2</sub> and CH<sub>4</sub> |

---

## Line sums (`.npz`)

| Variable | Shape | Unit | Meaning |
|---|---|---|---|
| `strength` | 4,160,000 × 57 | cm per molecule | sum of the strengths of all lines in a bin of 0.0125 cm<sup>-1</sup>, from 0 to 52,000 cm<sup>-1</sup> |
| `temperatures` | 57 | K | temperatures |
| `n_lines` | scalar | | number of lines in the files of the list |
| `gas` | scalar | | formula of the gas |
| `source` | scalar | | names of the lists, for example `ExoMol-MM+HITEMP2020` |

The file has 0.95 GB. While the program runs, the folder `<name>_parts`, for CH<sub>4</sub> `<name>_MM_parts`, holds one file for each file of an ExoMol list. A second run after a stop uses them again.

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

The attribute `title` names the gas, `lists` the line lists, and `line_shape` holds the width, the exponent and the wing that made the file. A file has about 8 GB, that of H<sub>2</sub>O 25 GB. Keep the files on a local disk: for each band, `Ccorr_k` reads the 1026 pairs of pressure and temperature one by one. On a network disk that needs 0.03 s for a read, this takes half a minute for each band of a gas, and 3 times as long for H<sub>2</sub>O.

The self continuum of H<sub>2</sub>O, `<alias>_continuum.nc`, has the same variables without `gas_frac`. It holds 1 pressure, 1 bar, as the values do not depend on it, and the 56 temperatures from 100 K. Its `kabs` is per mass density of H<sub>2</sub>O squared, in m<sup>5</sup> kg<sup>-2</sup>. It is 0 from 500 K, and above 20,000 cm<sup>-1</sup>, where the table of MT_CKD ends.

---

## Spectral file

`Tmake_spectralfile_lines.py` writes `<alias>.sf` and `<alias>.sf_k`, their checksums, and a log with all settings and the line shape of each gas. The format is that of the other [PROTEUS spectral files](proteus_spectral_file_reference.md), with two additions:

- The k-table of H<sub>2</sub>O has an axis for the mole fraction.
- The k-terms fit columns of up to 10<sup>6</sup> kg m<sup>-2</sup> of a gas, the mass above a pressure of 100 bar at 10 m s<sup>-2</sup>. A file of 64 bands with all 14 gases has 3,449 k-terms for its gases, the Proudspire file 2,535.

The tables of all pairs of gases start at 100 K when the file has H<sub>2</sub>O. SOCRATES takes the value of 100 K for a colder layer.

---

## When a program stops

| Program | Reason |
|---|---|
| `Tsum_lines.py` | the server lists fewer files, or the files hold fewer lines, than ExoMol states; the files hold more than 1.1 times that number of lines; a download is too short after 6 attempts; a line names an unknown level, or has a coefficient or strength that is negative or not finite; an energy or a partition function is not finite; a temperature lies above the table of the partition function, and the sum over the levels differs from the end of this table by more than 1 %; parts of an earlier run belong to other temperatures, levels or partition function; `--hitran` is missing for O<sub>3</sub> or CH<sub>4</sub>, or given for another gas; a line of the HITRAN file does not have 160 characters, or belongs to another gas; HITEMP2020 has no line above 12,000 cm<sup>-1</sup>; the partition function given with `--hitran` belongs to another gas, does not increase in temperature, starts above 25 K, or ends below 5000 K (CH<sub>4</sub>) |
| `Tmake_crosssections.py` | the line sums belong to another gas; a strength is negative or not finite; the absorption is too large for a 32-bit number; between 0 and 52,000 cm<sup>-1</sup>, a spectrum has more than 1 % less or more strength than the shapes of its lines give. The parts of the lines of O<sub>3</sub> and cold steam that are cut on purpose do not count |
| `Tmake_spectralfile_lines.py` | a cross-section file is missing, or belongs to another gas, other line lists, other axes or other mole fractions; a fit does not converge |

[^cite-brodbeck1994]: C. Brodbeck, J. P. Bouanich, Nguyen Van-Thanh, J. M. Hartmann, B. Khalil, R. Le Doucen, *[Absorption of radiation by gases from low to high pressures. II. Measurements and calculations of CO infrared spectra](https://doi.org/10.1051/jp2:1994249)*, Journal de Physique II, 4, 2101-2118, 1994. [SciX](https://scixplorer.org/abs/1994JPhy2...4.2101B/abstract).
[^cite-chaverot2025]: G. Chaverot, M. Turbet, H. Tran, J.-M. Hartmann, A. Campargue, D. Mondelain, E. Bolmont, *[SpeCT: A state-of-the-art tool to calculate correlated-k tables and continua of CO2-H2O-N2 gas mixtures](https://doi.org/10.1051/0004-6361/202555762)*, Astronomy & Astrophysics, 702, A137, 2025. [SciX](https://scixplorer.org/abs/2025A%26A...702A.137C/abstract).
[^cite-hartmann1993]: J. M. Hartmann, M. Y. Perrin, Q. Ma, R. H. Tipping, *[The infrared continuum of pure water vapor: Calculations and high-temperature measurements](https://doi.org/10.1016/0022-4073(93)90010-F)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 49, 675-691, 1993. [SciX](https://scixplorer.org/abs/1993JQSRT..49..675H/abstract).
[^cite-tran2022]: H. Tran, J. Vander Auwera, T. Bertin, W. Fakhardji, O. Pirali, J.-M. Hartmann, *[Absorption of methane broadened by carbon dioxide in the 3.3 µm spectral region: From line centers to the far wings](https://doi.org/10.1016/j.icarus.2022.115093)*, Icarus, 384, 115093, 2022. [SciX](https://scixplorer.org/abs/2022Icar..38415093T/abstract).
