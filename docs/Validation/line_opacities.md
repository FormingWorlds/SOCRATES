# Validation of the line opacities

## What this page checks

The programs of `spectraltools` turn line lists into the opacity of a hot, dense gas. This page checks the shape that they give to a line, above all far from its centre. The far wings close the clear windows between the absorption bands, so they decide how much heat a thick atmosphere loses.

Validation means here: we run the programs on the real line list of a gas, for the conditions of a laboratory experiment, and compare the result with the measured spectrum. [From line lists to opacities](../Explanations/line_opacities.md) explains the physics.

Each case says why it exists, what it tests, how we know the right answer, and how to read its plot.

---

## Edges of a CO band at 70 bar

**Why this check exists.** At high pressure the far wings of thousands of lines add up and move the edges of a band. With wings that are cut the band is too narrow, and the gas lets too much heat through. With plain Lorentz wings the band has no edge at all.

**What it tests.** The transmission is the part of the light that passes through the gas. The test calculates it for 7.1 cm of pure CO at 70 bar, at 297 K and 691 K, from all 609,470 lines of the ExoMol list 4thplus. It then finds the wavenumbers where the transmission is 0.2, 0.4, 0.5, 0.6 and 0.8 on both sides of the band.

**How we know the right answer.** Brodbeck et al. (1994)[^cite-brodbeck1994] measured both spectra (their Fig. 6). We read the points from the figure twice, independently; the reads differ by at most 2.1 cm<sup>-1</sup>. The factor for the far wing of CO comes from the same paper and was fitted at 292 K, so the 691 K spectrum is the stronger test.

**Why it matters.** CO is a main gas of hot atmospheres above a magma ocean with little oxygen. Its bands are far apart, so the heat leaves through the windows between them.

![Transmission of 7.1 cm of CO at 70 bar and at 297 K and 691 K: measured points, the new law and lines cut at 40 cm-1](../assets/validation/co_band_edges.svg#only-light)
![Transmission of 7.1 cm of CO at 70 bar and at 297 K and 691 K: measured points, the new law and lines cut at 40 cm-1](../assets/validation/co_band_edges_dark.svg#only-dark)

**How to read the plot.** The horizontal axis is the wavenumber, the vertical axis the transmission. The dots are measured. The solid line is the shape of the programs. The dashed line has one width of 0.07 cm<sup>-1</sup> bar<sup>-1</sup> for each gas and wings that end at 40 cm<sup>-1</sup>, as in the Proudspire files. A pass means that the solid line runs through the dots within 8 cm<sup>-1</sup>.

**Known limit.** The two upper dots on the right side at 297 K are not part of the test. The authors had to take off the absorption of CO<sub>2</sub> there, and they name this correction as uncertain; their own calculated curve misses these dots too.

??? info "Test details"
    - Reference: Brodbeck et al. (1994), Fig. 6a and 6b; data in `spectraltools/tests/data/brodbeck1994_fig6.csv`
    - Tolerance: 8 cm<sup>-1</sup> at 18 points. The dashed law misses it, by up to 15 cm<sup>-1</sup>.
    - Test id: `spectraltools/tests/test_validation.py::test_band_edges_of_dense_co`
    - Command: `python -m pytest spectraltools/tests/test_validation.py -m reference_pinned -k dense_co`

[^cite-brodbeck1994]: C. Brodbeck, J. P. Bouanich, Nguyen Van-Thanh, J. M. Hartmann, B. Khalil, R. Le Doucen, *[Absorption of radiation by gases from low to high pressures. II. Measurements and calculations of CO infrared spectra](https://doi.org/10.1051/jp2:1994249)*, Journal de Physique II, 4, 2101-2118, 1994. [SciX](https://scixplorer.org/abs/1994JPhy2...4.2101B/abstract).
