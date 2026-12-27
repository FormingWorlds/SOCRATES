# From line lists to opacities

How does a list of billions of spectral lines become the opacity of a hot, dense gas?

Each line has a strength, which depends only on the temperature, and a shape, which depends on pressure and temperature. `spectraltools` therefore sums the strengths of all lines first, on a fine wavenumber grid, and gives the sums their shape afterwards. No line is left out, and no line loses strength when the pressure rises.

This page explains the physics of the programs `Tsum_lines.py`, `Tmake_crosssections.py` and `Tmake_spectralfile_lines.py`. [Building spectral files](spectraltools_pipeline.md) describes the pipeline around them.

---

## The strength of a line

A molecule absorbs at the wavenumber $\nu$ [cm$^{-1}$] when it moves from a lower level $l$ to an upper level $u$. The strength of this line is large when many molecules are in the lower level. In cm per molecule it is (Yurchenko et al. 2018[^cite-yurchenko2018])

$$
S = \frac{g_u A}{8 \pi c \nu^2 Q(T)}\, e^{-c_2 E_l / T} \left(1 - e^{-c_2 \nu / T}\right),
$$

with the degeneracy $g_u$ of the upper level, the Einstein coefficient $A$ [s$^{-1}$], the energy $E_l$ of the lower level [cm$^{-1}$], the speed of light $c$, and $c_2 = hc/k_\mathrm{B} = 1.4388$ cm K. The partition function $Q(T)$ is the sum of $g\, e^{-c_2 E/T}$ over all levels: it says over how many levels the molecules spread.

`Tsum_lines.py` adds the strengths of all lines of an [ExoMol](https://www.exomol.com) list in bins of 0.0125 cm$^{-1}$, at 57 temperatures from 25 to 5000 K. Two choices matter for hot gas:

- **Lines with an uncertain position count.** At high temperature many levels are populated, and most of their lines were calculated, not measured. Their position can be wrong by more than 0.1 cm$^{-1}$, but their strength is needed. At 2000 K they carry 88 % of the strength of SO<sub>2</sub>.
- **The partition function continues above its table.** Where the table of a list ends, the program sums over the levels of the list. It stops if this sum differs from the last value of the table by more than 1 %.

---

## The shape near the centre

Two effects give a line its width. The motion of the molecules shifts the wavenumber of each one, which makes a Gaussian (the Doppler shape). Collisions disturb the molecules while they absorb, which makes a Lorentz line,

$$
f(d) = \frac{1}{\pi} \frac{y}{d^2 + y^2}, \qquad y = \gamma\, p \left(\frac{296\,\mathrm{K}}{T}\right)^{n},
$$

with the distance $d$ from the centre and the half width $y$ [cm$^{-1}$]. The width grows with the pressure $p$. Every gas has one coefficient $\gamma$ and one exponent $n$, the mean over its strong lines. They are in the table `GASES` of `src/wings.py`, with their sources.

At 1 bar and 300 K a CO<sub>2</sub> line has a half width of about 0.1 cm$^{-1}$; at 1000 bar it is about 90 cm$^{-1}$, as wide as a whole band of lines in cold gas.

---

## The far wing

Far from its centre a real line absorbs less than a Lorentz line. The reason is that a collision lasts for a finite time, which the Lorentz shape ignores. Measurements give the ratio of the two as a factor $\chi(d) \le 1$.

If a line is simply multiplied by $\chi$, or cut at a fixed distance, it loses strength. At 10,000 bar almost all of its strength would be gone. The programs put the lost part back near the centre, as Brodbeck et al. (1994)[^cite-brodbeck1994] did for CO:

$$
F(d) = f(d)\, \chi(d)\, \zeta(d), \qquad \zeta(d) = 1 + A\, \frac{y^2}{d^2 + y^2}.
$$

The number $A$ follows from the condition that the sum of $F$ is 1. The far wing is then still proportional to the pressure, as it must be for collisions of two molecules.

| Gas | Factor $\chi$ | Source |
|---|---|---|
| CO<sub>2</sub> | measured in CO<sub>2</sub>, 200 to 750 K | Chaverot et al. (2025)[^cite-chaverot2025], Tables 1 to 3 |
| CO | measured in CO, 292 K | Brodbeck et al. (1994), Table I |
| CH<sub>4</sub> | measured in CO<sub>2</sub>, 200 to 400 K | Tran et al. (2022)[^cite-tran2022], Eq. 5 |
| H<sub>2</sub>O above 500 K | $e^{-d/600\,\mathrm{cm}^{-1}}$ | weak test on steam at 673 K |
| O<sub>3</sub> | none: lines end at 40 cm$^{-1}$ | only for cold, thin gas |
| other gases | $e^{-d/40\,\mathrm{cm}^{-1}}$ | no measurement; close to CO, CO<sub>2</sub> and CH<sub>4</sub> |

Outside the temperatures of a measurement the factor keeps its value at the limit.

---

## Steam: lines and continuum

Steam also absorbs between its lines. The MT_CKD continuum describes this absorption for cool, moist air. Its definition fixes which part belongs to the lines: each line ends at 25 cm$^{-1}$, without its value at that distance (Mlawer et al. 2023[^cite-mlawer2023]). The table grows with the density without a limit. At 1000 bar and 673 K it would be five times stronger than all lines together.

The programs therefore use two rules:

- **Up to 400 K:** lines as MT_CKD defines them, plus the continuum.
- **From 500 K:** lines with full wings, and no continuum.

Between 400 and 500 K the weight moves from the first rule to the second in a straight line. Nothing is counted twice.

The spectral file holds only the self continuum, from collisions between two water molecules. MT_CKD has a second table for collisions with air, which the file does not use. A line of cold steam in another gas therefore keeps the part of its value at 25 cm$^{-1}$ that comes from collisions with that gas.

The width of a steam line also depends on the other gas. In pure steam it is about four times larger than in H<sub>2</sub> or N<sub>2</sub>. The spectral file therefore holds the lines of H<sub>2</sub>O for three mole fractions, 0, 0.1 and 1. SOCRATES finds the mole fraction of each layer from the masses of all absorbing gases, and interpolates. This changes the transmission of a band by at most 0.015, in a test with 64 bands between 300 and 1500 K at pressures of 0.01 to 100 bar below saturation.

---

## The fit

`Ccorr_k` sorts the opacity in each band and replaces it by a few representative values, the k-terms (see [Spectral files](spectral_files.md)). It chooses them so that the transmission is right up to a largest mass of gas. The programs set this mass to 10$^6$ kg m$^{-2}$, which is the gas above the 100 bar level at a gravity of 10 m s$^{-2}$. The pairs of gases keep 10$^3$.

---

## Limits

- **Below about 0.1 bar a line is narrower than the grid.** The points of the cross-sections are 0.025 cm$^{-1}$ apart. The strength of a line is right, but a strong line absorbs in a range that is too wide: up to 1.8 times at 0.01 bar and up to 5 times at 0.001 bar for single lines of CO, CO<sub>2</sub> and H<sub>2</sub>O. This matters for the heating and cooling of the highest layers.
- **Absorption of cold steam beyond 25 cm$^{-1}$ in H<sub>2</sub>, N<sub>2</sub> or CO<sub>2</sub>** is only in the pairs N<sub>2</sub>-H<sub>2</sub>O and CO<sub>2</sub>-H<sub>2</sub>O, and there only in small ranges. The air continuum of MT_CKD shows the size of the missing part: 30 kg m$^{-2}$ of steam in dry air at 300 K and 1 bar let 0.31 of the thermal radiation through with it, and 0.33 without it. With 2 % of steam in the air these numbers are 0.20 and 0.21.

- **No line list covers the blue and ultraviolet range of H<sub>2</sub>O, CO<sub>2</sub> and SO<sub>2</sub> for gas above about 2000 K.** The gas is too transparent there.
- **Above 1000 bar there is no measurement.** The law is extrapolated, and above 10,000 bar SOCRATES holds the last value.
- **O<sub>3</sub> above 400 K is not reliable.** HITRAN holds the lines of cold gas only.
- **S<sub>2</sub> has no measured width,** and H<sub>2</sub>S has the exponent of its lines in air.
- **Line mixing** (collisions that move strength between lines) is only in the measured factors of CO<sub>2</sub>, CO and CH<sub>4</sub>.

**Where this is checked.** [Validation of the line opacities](../Validation/line_opacities.md) compares the shapes with measured spectra.

[^cite-brodbeck1994]: C. Brodbeck, J. P. Bouanich, Nguyen Van-Thanh, J. M. Hartmann, B. Khalil, R. Le Doucen, *[Absorption of radiation by gases from low to high pressures. II. Measurements and calculations of CO infrared spectra](https://doi.org/10.1051/jp2:1994249)*, Journal de Physique II, 4, 2101-2118, 1994. [SciX](https://scixplorer.org/abs/1994JPhy2...4.2101B/abstract).
[^cite-chaverot2025]: G. Chaverot, M. Turbet, H. Tran, J.-M. Hartmann, A. Campargue, D. Mondelain, E. Bolmont, *[SpeCT: A state-of-the-art tool to calculate correlated-k tables and continua of CO2-H2O-N2 gas mixtures](https://doi.org/10.1051/0004-6361/202555762)*, Astronomy & Astrophysics, 702, A137, 2025. [SciX](https://scixplorer.org/abs/2025A%26A...702A.137C/abstract).
[^cite-mlawer2023]: E. J. Mlawer, K. E. Cady-Pereira, J. Mascio, I. E. Gordon, *[The inclusion of the MT_CKD water vapor continuum model in the HITRAN molecular spectroscopic database](https://doi.org/10.1016/j.jqsrt.2023.108645)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 306, 108645, 2023. [SciX](https://scixplorer.org/abs/2023JQSRT.30608645M/abstract).
[^cite-tran2022]: H. Tran, J. Vander Auwera, T. Bertin, W. Fakhardji, O. Pirali, J.-M. Hartmann, *[Absorption of methane broadened by carbon dioxide in the 3.3 um spectral region: From line centers to the far wings](https://doi.org/10.1016/j.icarus.2022.115093)*, Icarus, 384, 115093, 2022. [SciX](https://scixplorer.org/abs/2022Icar..38415093T/abstract).
[^cite-yurchenko2018]: S. N. Yurchenko, A. F. Al-Refaie, J. Tennyson, *[EXOCROSS: a general program for generating spectra from molecular line lists](https://doi.org/10.1051/0004-6361/201732531)*, Astronomy & Astrophysics, 614, A131, 2018. [SciX](https://scixplorer.org/abs/2018A%26A...614A.131Y/abstract).
