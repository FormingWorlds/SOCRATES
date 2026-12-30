# From line lists to opacities

How does a list of billions of spectral lines tell us how much heat a hot, dense atmosphere lets through?

Each line has a strength, which depends only on the temperature, and a shape, which depends on pressure and temperature. Together they say how strongly the gas absorbs light of each wavenumber, its opacity. `spectraltools` first sums the strengths of all lines on a fine wavenumber grid, also of lines with an uncertain position. Then it gives the sums their shape. For all gases but O<sub>3</sub> and cold steam, a line keeps its strength at every pressure.

This page explains the physics of the programs `Tsum_lines.py`, `Tmake_crosssections.py` and `Tmake_spectralfile_lines.py`. [Building spectral files](spectraltools_pipeline.md) describes the pipeline around them.

---

## The strength of a line

How much does one line absorb in total?

A molecule absorbs light when it moves from a lower level $l$ to an upper level $u$. The more molecules are in the lower level, the stronger is the line. Yurchenko et al. (2018)[^cite-yurchenko2018] give the strength in cm per molecule as

$$
S = \frac{g_u A}{8 \pi c \nu^2 Q(T)}\, e^{-c_2 E_l / T} \left(1 - e^{-c_2 \nu / T}\right).
$$

- $\nu$ is the wavenumber of the line [cm$^{-1}$] and $T$ the temperature [K].
- $g_u$ is the degeneracy of the upper level, the number of states with this energy.
- $A$ is the Einstein coefficient, the rate at which the upper level emits [s$^{-1}$].
- $E_l$ is the energy of the lower level [cm$^{-1}$].
- $c$ is the speed of light [cm s$^{-1}$], and $c_2 = hc/k_\mathrm{B} = 1.4388$ cm K, with the Planck constant $h$ and the Boltzmann constant $k_\mathrm{B}$.
- $Q(T)$ is the partition function, the sum of $g\, e^{-c_2 E/T}$ over all levels. It says over how many levels the molecules spread.

`Tsum_lines.py` adds the strengths of all lines of an [ExoMol](https://www.exomol.com) list in bins of 0.0125 cm$^{-1}$, at 57 temperatures from 25 to 5000 K. Two choices matter for hot gas:

- **Lines with an uncertain position count.** At high temperature many levels are populated, and most of their lines were calculated, not measured. The position of such a line is uncertain, but its strength is needed. At 2000 K, transitions for which either energy level has a reported uncertainty above 0.1 cm$^{-1}$ carry 88 % of the strength of SO<sub>2</sub>.
- **The partition function continues above its table.** Above the last temperature of the table, the program sums over the levels of the list. It stops if this sum and the table differ by more than 1 % at the last temperature.

**Where this is checked.** The [tables of ExoMolOP](../Validation/line_opacities.md#eight-gases-against-the-exomolop-tables) come from the same lists and another program.

---

## The shape near the centre

What makes a line wide?

The motion of the molecules shifts the wavenumber that each one sees. This makes a Gaussian, the Doppler shape. Collisions disturb the molecules while they absorb. This makes a Lorentz line,

$$
f(d) = \frac{1}{\pi} \frac{y}{d^2 + y^2}, \qquad y = \gamma\, p \left(\frac{296\,\mathrm{K}}{T}\right)^{n},
$$

with the distance $d$ from the centre and the half width $y$, both in cm$^{-1}$, and the pressure $p$ in atm. The coefficient $\gamma$ is the half width at 1 atm and 296 K [cm$^{-1}$ atm$^{-1}$], and the exponent $n$ says how the width changes with temperature. Each gas has one pair of values, the mean over its strong lines; H<sub>2</sub>O has a second coefficient for collisions with other gases. The [reference page](../Reference/line_opacity_reference.md#gases) lists them.

At 1 bar and 300 K a CO<sub>2</sub> line has a half width of about 0.1 cm$^{-1}$; at 1000 bar it is about 90 cm$^{-1}$, as wide as a whole band of lines in cold gas.

---

## The far wing

How much does a line absorb far from its centre?

It absorbs less than a Lorentz line, because a collision lasts for a finite time, which the Lorentz shape ignores. The wing factor $\chi$, which multiplies the Lorentz line, is about 1 near the centre and small far away.

If a line is simply multiplied by $\chi$, or cut at a fixed distance, it loses strength. At 10,000 bar almost all of its strength would be gone. The programs put the lost part back near the centre, as Brodbeck et al. (1994)[^cite-brodbeck1994] did for CO:

$$
F(d) = f(d)\, \chi(d)\, \zeta(d), \qquad \zeta(d) = 1 + a\, \frac{y^2}{d^2 + y^2}.
$$

For each width $y$ and wing factor $\chi$ the programs choose $a$ so the full line sums to 1. At fixed temperature the absorption per molecule in the far wing grows nearly in proportion to pressure for narrow lines. This requires $y$ to be small compared with both $d$ and the decay length of $\chi$. [Broad lines](#far-wings-and-line-centres) depart from this rule.

The [wing factors](../Reference/line_opacity_reference.md#far-wings) depend on the gas.

- CO<sub>2</sub> and CO use fits to measurements.
- CH<sub>4</sub> in every gas uses a fit for CH<sub>4</sub> in CO<sub>2</sub>. The fit uses calculations of line mixing, the transfer of strength between lines by collisions. Measurements test those calculations.
- Most other gases have no fit to measurements. The programs assume $\chi = e^{-d/L}$ with $L$ = 40 cm$^{-1}$.
- Hot steam has $L$ = 600 cm$^{-1}$. Beside its bands, from 575 to 875 K, the wing typically differs from the measured absorption by a factor of 1.51, just above the target of 1.5. The largest error is at 2142 cm$^{-1}$ and 775 K, where the wing is 3.2 times too strong.
- A line of O<sub>3</sub> ends at 40 cm$^{-1}$.

**Where this is checked.** The [strength of each gas](../Validation/line_opacities.md#strength-of-each-gas-at-all-pressures) is the sum of its lines. The [edges of a CO band](../Validation/line_opacities.md#edges-of-a-co-band-at-70-bar), the [spectra of hot CO<sub>2</sub>](../Validation/line_opacities.md#co2-at-5-to-40-bar-and-770-to-1280-k), the [far wings of steam](../Validation/line_opacities.md#far-wings-of-steam-at-575-to-875-k) and a [band of dense steam](../Validation/line_opacities.md#steam-at-673-k-and-70-to-400-bar) compare the wings with measurements.

---

## Steam: lines and continuum

Which part of the absorption of steam belongs to its lines, and which part to its continuum?

Steam also absorbs between its lines. The MT_CKD continuum describes this absorption for cool, moist air. Its definition fixes the part of the lines, as Mlawer et al. (2023)[^cite-mlawer2023] describe: each line ends at 25 cm$^{-1}$, and the value that it has there is taken off everywhere inside. The continuum holds the rest.

The continuum grows with the density without a limit. At 1000 bar and 673 K it would be five times stronger than all lines together. The programs therefore use two rules:

- **Up to 400 K:** lines as MT_CKD defines them, plus the continuum.
- **From 500 K:** lines with full wings, and no continuum.

At 450 K each rule has half the weight, and SOCRATES interpolates between the temperatures of the file. The [limit of the heat loss of steam](../Validation/line_opacities.md#limit-of-the-heat-loss-of-steam) stays in its published range, so no large part is counted twice.

The spectral file holds only the self continuum, from collisions between two water molecules. MT_CKD has a second table for collisions with air, which the file does not use. A line of cold steam in another gas therefore keeps the part of its value at 25 cm$^{-1}$ that comes from collisions with that gas.

---

## Steam in a mixture

How do other gases change the lines of steam?

In pure steam a line is about four times wider than in H<sub>2</sub> or N<sub>2</sub>. The spectral file therefore holds the lines of H<sub>2</sub>O for three mole fractions, 0, 0.1 and 1. SOCRATES finds the mole fraction in each layer from the masses of all absorbing gases, and takes a straight line between the three. Mass that belongs to none of these gases counts as air, so give SOCRATES each main gas of the atmosphere, also a transparent one. Compared with lines that are calculated for the mixture itself, the transmission of a band is off by at most 0.015. This holds for 64 bands, 300 to 1500 K, and pressures of 0.01 to 100 bar below saturation.

---

## The fit

How does a spectral file describe a band with thousands of lines?

`Ccorr_k` sorts the opacity in each band and replaces it by a few representative values, the k-terms (see [Spectral files](spectral_files.md)). It chooses them so that the transmission is right up to a largest mass of gas. The programs set this mass to 10$^6$ kg m$^{-2}$, which is the gas above the 100 bar level at a gravity of 10 m s$^{-2}$. For the absorption by pairs of molecules, the largest path is 10$^3$ kg$^2$ m$^{-5}$, the density of one gas [kg m$^{-3}$] times the mass of the other above a unit area [kg m$^{-2}$].

**Where this is checked.** The [heat loss of a column](../Validation/line_opacities.md#heat-loss-of-a-column-of-gas) compares a spectral file with the lines themselves.

---

## Lines that are missing in hot gas

Does the line list hold all lines of a hot gas?

A list holds only the lines that start from levels below a chosen energy, and the molecules of hot gas also fill the levels above it. For the gases in this table, the strength of all lines per molecule stays constant within about 10 % when no line is missing, so a larger fall shows the loss. The heat losses in this section come from separate runs, not from the tests of the repository.

Strength of all lines per molecule, divided by its value at 300 K:

| Gas | 1000 K | 1500 K | 2000 K | 2500 K | 3000 K |
|---|---|---|---|---|---|
| H<sub>2</sub>O | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| CO<sub>2</sub> | 0.99 | 0.97 | 0.96 | 0.91 | 0.84 |
| H<sub>2</sub>S | 1.01 | 1.02 | 0.98 | 0.89 | 0.76 |
| NH<sub>3</sub> | 1.04 | 1.06 | 0.96 | 0.77 | 0.57 |
| OCS | 0.99 | 0.96 | 0.86 | 0.71 | 0.55 |
| SO<sub>2</sub> | 0.99 | 0.92 | 0.76 | 0.58 | 0.44 |
| CH<sub>4</sub>, 2 lists | 1.04 | 1.10 | 0.99 | 0.75 | 0.55 |

The heat loss of a deep, dry column of one gas hardly feels this loss, because the heat leaves from the cooler layers above. If the strength of SO<sub>2</sub> is divided by the numbers in the table, 100 bar above ground at 2000 K lose 2 % less heat, and 6 % less at 3000 K (light below 8000 cm$^{-1}$).

### Methane: two lists

A mixture can feel the missing lines more, when a little CH<sub>4</sub> closes the clear windows of the other gases. The programs therefore join two lists of CH<sub>4</sub>:

- **MM** (Yurchenko et al. 2024)[^cite-yurchenko2024] has 50 billion lines up to 12,000 cm$^{-1}$, but it misses lines of hot gas.
- **HITEMP2020** (Hargreaves et al. 2020)[^cite-hargreaves2020] has 32 million lines up to 13,400 cm$^{-1}$. It packs the many weak lines of hot gas from Rey et al. (2017)[^cite-rey2017] into fewer, stronger ones. At 1900 and 2000 K its authors call it complete up to 6600 cm$^{-1}$ only.

At 1000 K the main bands of both lists agree within 10 %. At 2000 K MM has 79 % of the strength of HITEMP2020. The clear windows between the bands lose more than the average: between 3375 and 3704 cm$^{-1}$ MM has 15 %. The programs take each list where it has more lines:

| Temperature | below 6600 cm$^{-1}$ | 6800 to 12,000 cm$^{-1}$ | above 12,000 cm$^{-1}$ |
|---|---|---|---|
| up to 1200 K | MM | MM | HITEMP2020 |
| from 1500 K | HITEMP2020 | MM | HITEMP2020 |

Between the borders the weight moves from one list to the other in a straight line. Both lists use the partition function of MM, so only the lines change.

Two planets show what MM alone would do. AGNI calculates the outgoing heat of each with a file of both lists and with a file of MM alone. The temperatures are the same for both files. The gases also scatter light, but the coefficient of CO is 0 in the files that AGNI uses here:

| Planet | Outgoing heat with MM alone, against both lists |
|---|---|
| 0.8 % CH<sub>4</sub> in CO, 59,000 bar, ground near 1900 K | +0.8 % |
| 0.2 % CH<sub>4</sub> in CO, steam and CO<sub>2</sub>, 86,000 bar, ground near 2900 K | +0.2 % |

In a real planet the temperatures then change until the same net heat passes through each layer. The net heat loss is the outgoing heat minus the absorbed starlight, and it sets how fast the planet cools. For the first planet, AGNI finds a net heat loss of 22 W m$^{-2}$ with both lists and 28 W m$^{-2}$ with MM alone, above ground of the same temperature. With MM alone this planet cools too fast.

**Where this is checked.** [The two lists of methane](../Validation/line_opacities.md#the-two-lists-of-methane) compares them.

---

## Limits

Where is the result not reliable?

The measurements that test the line shapes end at 40 bar for CO<sub>2</sub> spectra, 70 bar for the edges of a CO band and 400 bar for the strength of a steam band. The file extrapolates the width of steam lines above 1305 K.

### Far wings and line centres

- **The CO<sub>2</sub> wing factor is symmetric.** Eq. 11 of Chaverot et al. (2025)[^cite-chaverot2025] includes a quantum correction and a ratio of radiation terms. The programs omit both factors, which weaken the wing below the line centre and strengthen it above.

    Applied after $\zeta$, the factors slightly increase the root mean square error in transmission in all 8 [hot gas spectra](../Validation/line_opacities.md#co2-at-5-to-40-bar-and-770-to-1280-k). Over all points the error rises from 0.01667 to 0.01703. Without $\zeta$ it rises from 0.01756 to 0.01791. These spectra favour the symmetric factor. They do not test gas below 770 K.

    In 3 fixed atmospheres rich in CO<sub>2</sub>, the factors lower the outgoing thermal flux by at most 0.025 %. Surface pressures span 26,500 to 105,800 bar and surface temperatures 2671 to 3472 K, far outside the measurements. Without scattering, only the surface reflects light (10 %). So little reaches it that both laws give the same total absorption of starlight to numerical precision.

    **Where this is checked.** The [hot spectra](../Validation/line_opacities.md#co2-at-5-to-40-bar-and-770-to-1280-k) test the symmetric wing factor. Separate runs, not tests of the repository, compare it with the two omitted factors.

- **The approximation for a narrow line fails at high pressure.** The file does not use it: the programs calculate the full shape at each pressure. At 1000 K and 100 cm$^{-1}$ from an SO<sub>2</sub> line centre, absorption per bar stays within 1 % of its value in thin gas (the dilute value) up to 100 bar. At 1000 bar the half width is 145 cm$^{-1}$ and absorption per bar reaches 1.57 times its dilute value. It falls to 0.27 times at 10,000 bar. A pressure increase by a factor of 100 from 100 bar raises absorption per molecule by a factor of 27.
- **No measured profile here tests the centre of a broad line.** The programs restore strength near the centre. At 1000 bar the peak of an SO<sub>2</sub> line is 6.7 times the Lorentz peak at 1000 K and 16 times at 300 K.
- **Line mixing** is only in the wing factors of CO<sub>2</sub>, CO and CH<sub>4</sub>.

### Line widths

- **Each gas except H<sub>2</sub>O has one width.** A line is wider when the molecules collide with their own kind: 4 times for SO<sub>2</sub>, 5 times for NH<sub>3</sub> and 9 times for HCN, compared with air. The file has the width in air for O<sub>3</sub>, NH<sub>3</sub> and HCN, and that of the pure gas for the others. So a trace of SO<sub>2</sub>, H<sub>2</sub>S or OCS in cold gas absorbs too much: at 500 K it acts like up to 1.7 times more gas. An atmosphere made of NH<sub>3</sub> or HCN absorbs too little.

    NH<sub>3</sub> in steam also absorbs too little with the width in air. Tan et al. (2019)[^cite-tan2019] give widths for individual lines. This example assumes lines 3.6 times wider in steam than in air: with 0.1 % NH<sub>3</sub> in 10 bar of steam above ground at 1500 K, the air width gives up to 8 % too much outgoing heat.

- **The width of steam above 1305 K is extrapolated.** It matters: with the narrow width of the DACE database, columns of steam above ground at 1500 to 3500 K lose 3 to 45 % more heat, see [hot steam against DACE](../Validation/line_opacities.md#hot-steam-against-dace).
- **S<sub>2</sub> has no measured width,** and H<sub>2</sub>S has the exponent of its lines in air.

### Steam

- **The table of pure steam has a dip at 450 K.** The [two rules](#steam-lines-and-continuum) have equal weight here. From 2327 to 2554 cm$^{-1}$ the mean absorption per unit mass, with lines and continuum, is lower than the average of its values at 400 and 500 K: by 33 % at 10 bar and 36 % at 100 bar. These entries exclude condensation, so they describe a hypothetical gas and not a column where the steam condenses.
- **Cold steam in H<sub>2</sub>, N<sub>2</sub> or CO<sub>2</sub> absorbs too little between its lines.** The file has this absorption only in the pairs N<sub>2</sub>-H<sub>2</sub>O and CO<sub>2</sub>-H<sub>2</sub>O, in small ranges. The air continuum of MT_CKD shows the size of the missing part: 30 kg m$^{-2}$ of steam in dry air at 300 K and 1 bar let 33 % of the thermal radiation through, and 31 % with the air continuum.

### Pairs of molecules

A collision between two molecules can absorb light. A record gives the absorption of a pair at one temperature over a range of wavenumbers.

- **Most collision records end at or below 800 K.** This holds for 13 of the 14 base pairs from HITRAN. The HITRAN H<sub>2</sub>-H<sub>2</sub> records reach 3000 K. The 64-band file also uses 2 more source tables: H<sub>2</sub>-H<sub>2</sub> above 10,000 cm$^{-1}$, to 7000 K, and H<sub>2</sub>-He, to 9900 K. The file stores all pairs at 56 temperatures from 100 to 5000 K. Above the last record `Ccorr_k` normally repeats the last value at each wavenumber.
- **`Ccorr_k` can select the wrong temperatures** when records cover different wavenumber ranges. A fit with all valid records changes 13 of 64 bands for CO<sub>2</sub>-CO<sub>2</sub>, N<sub>2</sub>-N<sub>2</sub>, O<sub>2</sub>-N<sub>2</sub> or O<sub>2</sub>-O<sub>2</sub>. In band 51 (437 to 479 cm$^{-1}$) at 1500 K the stored N<sub>2</sub>-N<sub>2</sub> coefficient is 43 % below the fit with all valid records. The total flux depends on all absorbers in all bands.

    In the 7 planet columns that I tested, replacing the stored fits changes the outgoing thermal flux by at most 0.05 % and total absorbed starlight by at most 0.10 %. Surface pressures range from 2015 to 169,669 bar and surface temperatures from 2016 to 3943 K. Temperatures and gas abundances stay fixed. The calculation includes gas scattering and a grey surface of albedo 0.1. It omits clouds.

    The largest rise in outgoing thermal flux in 13 pure CO<sub>2</sub> tests is 2.0 %, at 100 bar and a surface temperature of 1000 K. Separate runs, not tests of the repository, compare the two choices of collision records.

### Missing lines and absorbers

- **Most line lists miss lines in hot gas,** as the section above shows. CH<sub>4</sub> misses them above about 2000 K, and between 1000 and 1200 K the clearest windows of MM have up to a quarter less strength than those of HITEMP2020.
- **No line list covers the blue and ultraviolet range of H<sub>2</sub>O, CO<sub>2</sub> and SO<sub>2</sub> for gas above about 2000 K.** The gas is too transparent there. The lines of CH<sub>4</sub> end at 13,400 cm$^{-1}$. Above hot ground this light counts: 100 bar of CH<sub>4</sub> above ground at 2000 K lose 21 kW m$^{-2}$, and 11 of them are light above 13,400 cm$^{-1}$.
- **Other absorbers of visible light are missing:** sodium, potassium, SiO, free electrons, and pairs of CO molecules. Above 100 bar of hot gas they can decide how much heat a magma ocean loses, so the file probably gives too much heat loss there.
- **O<sub>3</sub> above 400 K is not reliable.** HITRAN holds the lines of cold gas only.
- **One isotopologue stands for the whole gas in the ExoMol lists.** All molecules count as the most common one, so with the isotopes of the Earth its lines are too strong by 1.4 % for CO, 1.6 % for CO<sub>2</sub> and 5.7 % for SO<sub>2</sub>, and the lines of the rare isotopologues are missing.

### Pressure and wavenumber grids

- **Above 10,000 bar SOCRATES holds the last value** in the pressure grid.
- **Below about 0.1 bar a line can be narrower than the grid.** The points of the cross-sections are 0.025 cm$^{-1}$ apart. Only the thermal motion keeps a line of hot, light gas wider at large wavenumbers, for CO of 2000 K above about 8000 cm$^{-1}$. The strength of a line is right, but a strong line absorbs in a range that is too wide: up to 1.8 times at 0.01 bar and up to 5 times at 0.001 bar for single lines of CO, CO<sub>2</sub> and H<sub>2</sub>O. This matters for the heating and cooling of the highest layers.
- **Between two pressures of the file SOCRATES takes too much absorption.** In a clear window the absorption grows in proportion to the pressure, but SOCRATES draws a straight line in the logarithm of the pressure. The pressures of the file are a factor of about 3 apart, so the value is up to 18 % too large. Between the first two, 10<sup>-5</sup> and 10<sup>-4</sup> bar, it is up to 86 %, but gas this thin lets the light of such windows through. A dry column of 10 bar of steam above ground at 1200 K loses 6 % too little heat, about half of it by this. Each spectral file has this error.

[^cite-brodbeck1994]: C. Brodbeck, J. P. Bouanich, Nguyen Van-Thanh, J. M. Hartmann, B. Khalil, R. Le Doucen, *[Absorption of radiation by gases from low to high pressures. II. Measurements and calculations of CO infrared spectra](https://doi.org/10.1051/jp2:1994249)*, Journal de Physique II, 4, 2101-2118, 1994. [SciX](https://scixplorer.org/abs/1994JPhy2...4.2101B/abstract).
[^cite-chaverot2025]: G. Chaverot, M. Turbet, H. Tran, J.-M. Hartmann, A. Campargue, D. Mondelain, E. Bolmont, *[SpeCT: A state-of-the-art tool to calculate correlated-k tables and continua of CO2-H2O-N2 gas mixtures](https://doi.org/10.1051/0004-6361/202555762)*, Astronomy & Astrophysics, 702, A137, 2025. [SciX](https://scixplorer.org/abs/2025A%26A...702A.137C/abstract).
[^cite-hargreaves2020]: R. J. Hargreaves, I. E. Gordon, M. Rey, A. V. Nikitin, V. G. Tyuterev, R. V. Kochanov, L. S. Rothman, *[An accurate, extensive, and practical line list of methane for the HITEMP database](https://doi.org/10.3847/1538-4365/ab7a1a)*, The Astrophysical Journal Supplement Series, 247, 55, 2020. Table 1. [SciX](https://scixplorer.org/abs/2020ApJS..247...55H/abstract).
[^cite-mlawer2023]: E. J. Mlawer, K. E. Cady-Pereira, J. Mascio, I. E. Gordon, *[The inclusion of the MT_CKD water vapor continuum model in the HITRAN molecular spectroscopic database](https://doi.org/10.1016/j.jqsrt.2023.108645)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 306, 108645, 2023. [SciX](https://scixplorer.org/abs/2023JQSRT.30608645M/abstract).
[^cite-rey2017]: M. Rey, A. V. Nikitin, V. G. Tyuterev, *[Accurate theoretical methane line lists in the infrared up to 3000 K and quasi-continuum absorption/emission modeling for astrophysical applications](https://doi.org/10.3847/1538-4357/aa8909)*, The Astrophysical Journal, 847, 105, 2017. [SciX](https://scixplorer.org/abs/2017ApJ...847..105R/abstract).
[^cite-tan2019]: Y. Tan, R. V. Kochanov, L. S. Rothman, I. E. Gordon, *[Introduction of water-vapor broadening parameters and their temperature-dependent exponents into the HITRAN database: Part I - CO2, N2O, CO, CH4, O2, NH3, and H2S](https://doi.org/10.1029/2019JD030929)*, Journal of Geophysical Research: Atmospheres, 124, 11580-11594, 2019. [SciX](https://scixplorer.org/abs/2019JGRD..12411580T/abstract).
[^cite-yurchenko2018]: S. N. Yurchenko, A. F. Al-Refaie, J. Tennyson, *[EXOCROSS: a general program for generating spectra from molecular line lists](https://doi.org/10.1051/0004-6361/201732531)*, Astronomy & Astrophysics, 614, A131, 2018. [SciX](https://scixplorer.org/abs/2018A%26A...614A.131Y/abstract).
[^cite-yurchenko2024]: S. N. Yurchenko, A. Owens, K. Kefala, J. Tennyson, *[ExoMol line lists - LVII. High accuracy ro-vibrational line list for methane (CH4)](https://doi.org/10.1093/mnras/stae148)*, Monthly Notices of the Royal Astronomical Society, 528, 3719-3729, 2024. [SciX](https://scixplorer.org/abs/2024MNRAS.528.3719Y/abstract).
