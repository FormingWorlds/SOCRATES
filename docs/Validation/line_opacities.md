# Validation of the line opacities

## What this page checks

The programs of `spectraltools` turn line lists into the opacity of a hot, dense gas. This page checks the shape that they give to a line, above all far from its centre. The far wings close the clear windows between the absorption bands, so they decide how much heat a thick atmosphere loses.

Validation means here: we run the programs on the real line list of a gas, for the conditions of a laboratory experiment, and compare the result with the measured spectrum. [From line lists to opacities](../Explanations/line_opacities.md) explains the physics.

Each case says why it exists, what it tests, how we know the right answer, and how to read its plot.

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

[^cite-brodbeck1994]: C. Brodbeck, J. P. Bouanich, Nguyen Van-Thanh, J. M. Hartmann, B. Khalil, R. Le Doucen, *[Absorption of radiation by gases from low to high pressures. II. Measurements and calculations of CO infrared spectra](https://doi.org/10.1051/jp2:1994249)*, Journal de Physique II, 4, 2101-2118, 1994. [SciX](https://scixplorer.org/abs/1994JPhy2...4.2101B/abstract).
[^cite-dammann2024]: M. Dammann, R. Weber, A. Fateev, S. Clausen, M. Alberti, T. Kolb, M. Mancini, *[Thermal radiation at high-temperature and high-pressure conditions: Validation of HITEMP-2010 for carbon dioxide](https://doi.org/10.1016/j.jqsrt.2024.109121)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 329, 109121, 2024. [SciX](https://scixplorer.org/abs/2024JQSRT.32909121D/abstract).
