# Validation of the line opacities

## What this page checks

The programs of `spectraltools` turn line lists into the opacity of a hot, dense gas. This page checks the shape that they give to a line, above all far from its centre. The far wings close the clear windows between the absorption bands, so they decide how much heat a thick atmosphere loses.

Validation means here: we run the programs on the real line list of a gas, for the conditions of a laboratory experiment, and compare the result with the measured spectrum. [From line lists to opacities](../Explanations/line_opacities.md) explains the physics.

Each case says why it exists, what it tests, how we know the right answer, and how to read its plot.

---

## Strength of each gas at all pressures

**Why this check exists.** A molecule absorbs a fixed amount of light when we add up all wavenumbers. Pressure spreads this strength over a wider range, but takes none of it away. A table whose lines end too early loses strength: at 1000 bar a third or more, at 10,000 bar about nine tenths.

**What it tests.** The test makes the cross-sections of each gas at 10 pressures from 10<sup>-5</sup> to 10<sup>4</sup> bar and at 300, 1000, 2000 and 3000 K, and adds them up over all wavenumbers. It divides the result by the sum of the strengths in the line list. It also compares the strength in each of 64 bands.

**How we know the right answer.** The right value is 1 at each pressure. For the lines that end at 40 cm<sup>-1</sup> the loss follows from the Lorentz shape: a line with the half width $y$ keeps the part $(2/\pi)\arctan(40\,\mathrm{cm^{-1}}/y)$. The test asserts that its own sum gives this value too, so it finds a loss when there is one.

**Why it matters.** At the surface of a magma ocean the pressure can be hundreds or thousands of bars. A gas with too little strength lets too much heat through.

![Part of the line strength that the tables hold against the pressure: the new law for all gases, and lines cut at 40 cm-1 at 300 K and 3000 K](../assets/validation/strength_of_lines.svg#only-light)
![Part of the line strength that the tables hold against the pressure: the new law for all gases, and lines cut at 40 cm-1 at 300 K and 3000 K](../assets/validation/strength_of_lines_dark.svg#only-dark)

**How to read the plot.** The horizontal axis is the pressure, the vertical axis the part of the strength that the table holds. The solid line is the lowest value of all gases and temperatures with the shape of the programs. The dashed and the dotted line are the analytical loss of a line that ends at 40 cm<sup>-1</sup>, with the width of the Proudspire files; the dots on them are the sums of the test. A pass means that the solid line stays within 0.01 of 1.

**Known limit.** Two gases count only where their table is meant for them: water vapour at 300 K up to 0.01 bar, because it condenses at 0.035 bar, and O<sub>3</sub>, whose lines end at 40 cm<sup>-1</sup>, up to 1 bar.

??? info "Test details"
    - Reference: the sum of the strengths in the line lists, and the integral of the Lorentz shape
    - Tolerance: 0.01 of the strength at each pressure, and in each band a change of at most 0.01 of the total strength up to 1 bar. At higher pressure the wings move strength between the bands.
    - Calculation: 0 to 52,000 cm<sup>-1</sup>; each gas with a file `output/<gas>_sums.npz`, at least CO
    - Test id: `spectraltools/tests/test_validation.py::test_table_keeps_the_strength_of_the_lines`
    - Command, for each gas, in the folder `spectraltools`: `python Tsum_lines.py CO output/CO_sums.npz`
    - Command, in the folder of SOCRATES: `python -m pytest spectraltools/tests/test_validation.py::test_table_keeps_the_strength_of_the_lines -m reference_pinned`

---

## Edges of a CO band at 70 bar

**Why this check exists.** At high pressure the far wings of thousands of lines add up and move the edges of a band. With wings that are cut the band is too narrow, and the gas lets too much heat through. With plain Lorentz wings it is far too wide.

**What it tests.** The transmission is the part of the light that passes through the gas. The test calculates it for 7.1 cm of pure CO at 70 bar, at 297 K and 691 K, from all 609,470 lines of the ExoMol list 4thplus. It then finds the wavenumbers where the transmission is 0.2, 0.4, 0.5, 0.6 and 0.8 on both sides of the band.

**How we know the right answer.** Brodbeck et al. (1994)[^cite-brodbeck1994] measured both spectra (their Fig. 6). We read the points from the figure twice, independently; the reads differ by at most 2.1 cm<sup>-1</sup>. The factor for the far wing of CO comes from the same paper and was fitted at 292 K, so the 691 K spectrum is the stronger test.

**Why it matters.** CO is a main gas of hot atmospheres above a magma ocean with little oxygen. Its bands are far apart, so the heat leaves through the windows between them.

![Transmission of 7.1 cm of CO at 70 bar and at 297 K and 691 K: measured points, the new law and lines cut at 40 cm-1](../assets/validation/co_band_edges.svg#only-light)
![Transmission of 7.1 cm of CO at 70 bar and at 297 K and 691 K: measured points, the new law and lines cut at 40 cm-1](../assets/validation/co_band_edges_dark.svg#only-dark)

**How to read the plot.** The horizontal axis is the wavenumber, the vertical axis the transmission. The dots are measured, and their bars show the error of our reading from the figure. The solid line is the shape of the programs. The dashed line has one width of 0.07 cm<sup>-1</sup> bar<sup>-1</sup> for each gas and wings that end at 40 cm<sup>-1</sup>, as in the Proudspire files. A pass means that the solid line reaches the transmission of each tested dot less than 8 cm<sup>-1</sup> away from it.

**Known limit.** The two upper dots on the right side at 297 K are not part of the test. The authors had to take off the absorption of CO<sub>2</sub> there, and they name this correction as uncertain; their own calculated curve misses these dots too.

??? info "Test details"
    - Reference: Brodbeck et al. (1994), Fig. 6a and 6b; data in `spectraltools/tests/data/brodbeck1994_fig6.csv`
    - Tolerance: 8 cm<sup>-1</sup> at 18 points. The dashed law is up to 15 cm<sup>-1</sup> off, and the test asserts that it fails.
    - Calculation: lines up to 6000 cm<sup>-1</sup>; the transmission is a running mean over 5 cm<sup>-1</sup>
    - Test id: `spectraltools/tests/test_validation.py::test_band_edges_of_dense_co`
    - Command, in the folder of SOCRATES: `python -m pytest spectraltools/tests/test_validation.py::test_band_edges_of_dense_co -m reference_pinned`

---

## CO<sub>2</sub> at 5 to 40 bar and 770 to 1280 K

**Why this check exists.** The measurements behind the far-wing factor of CO<sub>2</sub> end at 750 K for the band at 4.3 µm, and at lower temperatures for the other bands. In hotter gas the programs keep the factor of 750 K. An atmosphere above a magma ocean is hotter, so this case tests that step.

**What it tests.** The test calculates the transmission of pure CO<sub>2</sub> from the 3.2 billion lines of the ExoMol list Dozen, for 8 conditions: 5, 10, 20 and 40 bar, at about 775 K (1900 to 6800 cm<sup>-1</sup>) and 1275 K (1900 to 6600 cm<sup>-1</sup>). The shape of the lines is not adjusted to these spectra.

**How we know the right answer.** Dammann et al. (2024)[^cite-dammann2024] measured the 8 spectra and published them as tables. The paper gives a path of 30.28 cm through the gas, but the spectra themselves need a tenth of it. The band at 2.0 µm shows this: it is weak, so its area is the number of molecules in the path times the well-known strength of its lines. The density follows from pressure and temperature, and the path from the area: 3.0 to 3.3 cm in all 8 spectra. The test uses 3.028 cm.

**Why it matters.** CO<sub>2</sub> is the main greenhouse gas of many hot atmospheres. The wings on the blue side of its band at 4.3 µm close a window through which the surface would lose heat.

![Transmission of 3 cm of CO2 at 40 bar and 776 K near the blue edge of the band at 4.3 micrometres: measured, the new law and lines cut at 40 cm-1](../assets/validation/co2_dense_spectra.svg#only-light)
![Transmission of 3 cm of CO2 at 40 bar and 776 K near the blue edge of the band at 4.3 micrometres: measured, the new law and lines cut at 40 cm-1](../assets/validation/co2_dense_spectra_dark.svg#only-dark)

**How to read the plot.** The plot shows the edge of the band at 4.3 µm at 40 bar and 776 K, where the laws differ most. On the left the gas is opaque, on the right it is clear. The dashed line, with wings that end at 40 cm<sup>-1</sup>, becomes clear too early. The new law, the second solid line, follows the measurement. A pass means that the root mean square difference from the measurement is below 0.025 in each of the 8 complete spectra.

**Known limit.** The path of 3.028 cm is our conclusion from the spectra, not a statement of the authors. This case therefore checks the shape of the lines, and not the total strength of the list.

??? info "Test details"
    - Reference: Dammann et al. (2024), supplement, spectra 15 to 18 and 20 to 23. The test downloads them, because their licence (CC BY-NC-ND) differs from that of this repository.
    - Tolerance: the root mean square difference of the transmission is below 0.025 for each spectrum, and the band at 2.0 µm gives the path within 10 %. The new law gives 0.007 to 0.021. The dashed law gives up to 0.034, and the test asserts that it fails.
    - Calculation: lines up to 9000 cm<sup>-1</sup>, strengths interpolated in 1/temperature; the transmission is a running mean over 1 cm<sup>-1</sup>
    - Test id: `spectraltools/tests/test_validation.py::test_spectra_of_hot_dense_co2`
    - Command, once, in the folder `spectraltools`: `python Tsum_lines.py CO2 output/CO2_sums.npz --processes 8` (about 20 minutes)
    - Command, in the folder of SOCRATES: `python -m pytest spectraltools/tests/test_validation.py::test_spectra_of_hot_dense_co2 -m reference_pinned`

---

## Steam at 673 K and 70 to 400 bar

**Why this check exists.** Few measurements show how a line of water vapour absorbs far from its centre in hot, dense gas. The programs use one factor for all temperatures above 500 K. This case tests the total strength of a band of dense steam, which falls when the wings carry strength out of the band.

**What it tests.** The strength of a band is the area below its absorption cross-section. The test calculates it for the band of H<sub>2</sub>O at 1.4 µm (6200 to 7800 cm<sup>-1</sup>), at 673 K and 34 pressures from 70 to 400 bar. As in the experiment, only the absorption above the value at 7800 cm<sup>-1</sup> counts, so strength that the wings carry away is lost. The test divides each strength by the strength at 70 bar.

**How we know the right answer.** Jin and Ikawa (2003)[^cite-jin2003] measured the band in a heated cell of high pressure (their Fig. 4). We read the points from the figure twice, independently; the reads agree within 0.2 %.

**Why it matters.** The atmosphere of a planet with a magma ocean can hold hundreds of bars of steam. The windows between the bands of H<sub>2</sub>O are its last way to lose heat.

![Strength of the band of H2O at 1.4 micrometres at 673 K against the pressure, relative to 70 bar: measured, the new law and lines cut at 25 cm-1](../assets/validation/h2o_dense_band.svg#only-light)
![Strength of the band of H2O at 1.4 micrometres at 673 K against the pressure, relative to 70 bar: measured, the new law and lines cut at 25 cm-1](../assets/validation/h2o_dense_band_dark.svg#only-dark)

**How to read the plot.** The horizontal axis is the pressure, the vertical axis the strength of the band relative to 70 bar. The dots are measured, the solid line is the shape of the programs. The dashed line has one width of 0.07 cm<sup>-1</sup> bar<sup>-1</sup> and wings that end at 25 cm<sup>-1</sup>, as in the Proudspire files; it loses strength because each line is cut. A pass means that the solid line stays within 0.12 of each dot.

**Known limit.** This is a weak test of the shape. Hydrogen bonds between the molecules also weaken the band, and the programs do not contain them, so the solid line must lie above the dots. A Lorentz line without a factor comes closer to the dots (0.04), but that agreement does not show that it is right, because it leaves no room for the hydrogen bonds.

??? info "Test details"
    - Reference: Jin and Ikawa (2003), Fig. 4, filled circles; data in `spectraltools/tests/data/jin2003_fig4.csv`
    - Tolerance: 0.12 of the strength at 70 bar, at 34 pressures. The new law is up to 0.11 off. The dashed law is up to 0.19 off, and the test asserts that it fails.
    - Calculation: strengths of the ExoMol list POKAZATEL, interpolated in 1/temperature; the shape for pure H<sub>2</sub>O
    - Test id: `spectraltools/tests/test_validation.py::test_band_strength_of_dense_steam`
    - Command, once, in the folder `spectraltools`: `python Tsum_lines.py H2O output/H2O_sums.npz --processes 8`
    - Command, in the folder of SOCRATES: `python -m pytest spectraltools/tests/test_validation.py::test_band_strength_of_dense_steam -m reference_pinned`

[^cite-brodbeck1994]: C. Brodbeck, J. P. Bouanich, Nguyen Van-Thanh, J. M. Hartmann, B. Khalil, R. Le Doucen, *[Absorption of radiation by gases from low to high pressures. II. Measurements and calculations of CO infrared spectra](https://doi.org/10.1051/jp2:1994249)*, Journal de Physique II, 4, 2101-2118, 1994. [SciX](https://scixplorer.org/abs/1994JPhy2...4.2101B/abstract).
[^cite-dammann2024]: M. Dammann, R. Weber, A. Fateev, S. Clausen, M. Alberti, T. Kolb, M. Mancini, *[Thermal radiation at high-temperature and high-pressure conditions: Validation of HITEMP-2010 for carbon dioxide](https://doi.org/10.1016/j.jqsrt.2024.109121)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 329, 109121, 2024. [SciX](https://scixplorer.org/abs/2024JQSRT.32909121D/abstract).
[^cite-jin2003]: Y. Jin, S. Ikawa, *[Near-infrared spectroscopic study of water at high temperatures and pressures](https://doi.org/10.1063/1.1628667)*, The Journal of Chemical Physics, 119, 12432-12438, 2003. [SciX](https://scixplorer.org/abs/2003JChPh.11912432J/abstract).
