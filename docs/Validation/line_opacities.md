# Validation of the line opacities

## What this page checks

The programs of `spectraltools` turn line lists into the opacity of a hot, dense gas. This page checks the shape that they give to a line, above all far from its centre. The far wings close the clear windows between the absorption bands, so they decide how much heat a thick atmosphere loses.

Validation means here: we run the programs on the real line list of a gas, for the conditions of a laboratory experiment, and compare the result with the measured spectrum. [From line lists to opacities](../Explanations/line_opacities.md) explains the physics.

Each case says why it exists, what it tests, how we know the right answer, and how to read its plot.

---

## Strength of each gas at all pressures

**Why this check exists.** A molecule absorbs a fixed amount of light when we add up all wavenumbers. Pressure spreads this strength over a wider range, but takes none of it away. A table whose lines end too early loses strength: at 1000 bar about a third or more, at 10,000 bar about nine tenths.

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
    - Calculation: 0 to 52,000 cm<sup>-1</sup>; all 14 gases, each with a file `output/<gas>_sums.npz`
    - Test id: `spectraltools/tests/test_validation.py::test_table_keeps_the_strength_of_the_lines`
    - Command, for each gas, in the folder `spectraltools`: `python Tsum_lines.py CO output/CO_sums.npz`
    - Command, in the folder of SOCRATES: `python -m pytest spectraltools/tests/test_validation.py::test_table_keeps_the_strength_of_the_lines -m reference_pinned`

---

## Eight gases against the ExoMolOP tables

**Why this check exists.** A wrong unit, a dropped file of a line list or a wrong partition function changes the strength of a gas in every spectral file. The comparisons with measured spectra use only CO, CO<sub>2</sub> and H<sub>2</sub>O and cannot show a fault in another gas.

**What it tests.** The test compares the mean cross-section in 40 bands from 200 to 33,000 cm<sup>-1</sup>, at 1 bar and at 1000, 2000 and 3000 K, for H<sub>2</sub>O, CO<sub>2</sub>, SO<sub>2</sub>, OCS, H<sub>2</sub>S, NH<sub>3</sub>, HCN and CH<sub>4</sub>. At 1 bar the mean over a band hardly depends on the shape of the lines, so this is a test of the line sums.

**How we know the right answer.** Chubb et al. (2021)[^cite-chubb2021] published the ExoMolOP tables. They used the same line lists but another program, ExoCross. For CH<sub>4</sub> the test takes the sum of the list MM alone. The partition function of SO<sub>2</sub> in ExoMol ends at 2000 K, so 3000 K also tests how the programs continue it.

**Why it matters.** Without the lines whose position is uncertain, SO<sub>2</sub> has 12 % of its strength at 2000 K and OCS 10 %. With the Proudspire file of 64 bands, 10 bar of SO<sub>2</sub> above ground at 1200 K lose 2.5 times as much heat as line by line. That file also has other widths, wings and k-terms, so the factor is not the effect of the missing lines alone.

![Mean cross-sections of SO2 and OCS at 2000 K and 1 bar against the wavenumber: these programs and the ExoMolOP tables](../assets/validation/exomolop_band_means.svg#only-light)
![Mean cross-sections of SO2 and OCS at 2000 K and 1 bar against the wavenumber: these programs and the ExoMolOP tables](../assets/validation/exomolop_band_means_dark.svg#only-dark)

**How to read the plot.** The horizontal axis is the wavenumber, the vertical axis the mean cross-section of a molecule in each band, both logarithmic. The line is the result of the programs, the dots are the ExoMolOP tables. A pass means that the sum over all bands agrees within 2 % for each gas at 2000 and 3000 K, and within 4 % at 1000 K.

**Known limit.** The ExoMolOP tables give the cross-section at points that are 1/15,000 of the wavenumber apart. In cooler gas many lines are narrower than this distance. The points then hit some lines and miss others, and their sum comes out too high or too low. This is the reason for the 4 % at 1000 K. CO<sub>2</sub> shows it most, because one band at 2300 cm<sup>-1</sup> holds more than 80 % of its strength: there ExoMolOP lies 4.4 % above the sum of the lines. The spectrum of these programs gives the same excess, 4.5 %, when it is read at the points of ExoMolOP with narrow lines (half width 0.016 cm<sup>-1</sup>). O<sub>2</sub> is left out, because its lines are few and narrow, and the points miss up to 27 % of their strength.

??? info "Test details"
    - Reference: ExoMolOP tables of [ExoMol](https://www.exomol.com/data/data-types/opacity) with a resolution of 15,000; band means in `spectraltools/tests/data/exomolop_band_means.csv`
    - Tolerance: 0.02 (2000 and 3000 K) and 0.04 (1000 K) for the sum over all bands; 0.01 for the median over the bands that hold more than 0.001 of the strength. The largest difference is 0.035 (CO<sub>2</sub>, 1000 K); SO<sub>2</sub>, OCS, H<sub>2</sub>S and NH<sub>3</sub> agree within 0.003.
    - Calculation: the shape for the pure gas; all 8 gases, each with a file `output/<gas>_sums.npz`, for CH<sub>4</sub> `output/CH4_sums_MM.npz`. The list of CH<sub>4</sub> has 50 billion lines, and its sum takes 27 core hours; the other lists take minutes to hours.
    - Test id: `spectraltools/tests/test_validation.py::test_tables_of_another_program`
    - Command, for each gas, in the folder `spectraltools`: `python Tsum_lines.py SO2 output/SO2_sums.npz --processes 8`
    - Command, in the folder of SOCRATES: `python -m pytest spectraltools/tests/test_validation.py::test_tables_of_another_program -m reference_pinned`

---

## The two lists of methane

**Why this check exists.** The strength of CH<sub>4</sub> comes from two line lists: MM in cooler gas, and HITEMP2020 in hot gas below 6600 cm<sup>-1</sup>. The two files have different formats and units, and a jump from one list to the other would look like physics.

**What it tests.** The test compares the sum of all lines of HITEMP2020 with the published sum, from 300 to 2000 K. It then compares the two lists with each other, in steps of 200 cm<sup>-1</sup>.

**How we know the right answer.** Hargreaves et al. (2020)[^cite-hargreaves2020] made HITEMP2020 and give the strength of all its lines at 18 temperatures (their Table 2). The two lists come from independent calculations of the CH<sub>4</sub> molecule, so where neither misses lines they must agree.

**Why it matters.** Between its bands CH<sub>4</sub> is almost clear. A planet with a little CH<sub>4</sub> in its atmosphere loses its heat through these windows, and a list with too few lines leaves them too open.

![Strength of methane at 1300 K between two bands in both lists, and the ratio of the lists against the wavenumber at 1000, 1300 and 2000 K](../assets/validation/ch4_line_lists.svg#only-light)
![Strength of methane at 1300 K between two bands in both lists, and the ratio of the lists against the wavenumber at 1000, 1300 and 2000 K](../assets/validation/ch4_line_lists_dark.svg#only-dark)

**How to read the plot.** The upper panel shows the strength per cm<sup>-1</sup> in the weak range between two bands at 1300 K. The lower panel shows the strength of HITEMP2020 divided by that of MM. A value above 1 means that MM misses lines. A pass means that the dotted line, 1000 K, lies within 0.1 of 1 in the main bands, and that the solid line, 2000 K, lies mostly above 1.3 below 6600 cm<sup>-1</sup> and mostly below 0.9 above it.

**Known limit.** HITEMP2020 uses another partition function, TIPS-2017. A separate calculation with that one, for the main isotopologue alone as in the paper, gives the published sums within 0.1 % from 800 to 2000 K. With the partition function of MM, which the programs use, that sum is 3.6 % higher at 2000 K. The test counts all isotopologues, which adds 1.1 %.

??? info "Test details"
    - Reference: Hargreaves et al. (2020), Table 2, up to the wavenumber limits of their Table 1; data in `spectraltools/tests/data/hargreaves2020_table2.csv`
    - Tolerance: 0.05 for each sum. For the two lists: 0.1 at 1000 K in each range of 200 cm<sup>-1</sup> that holds more than 0.001 of the strength; at 2000 K a median ratio above 1.3 below 6600 cm<sup>-1</sup>, and below 0.9 from there to 12,000 cm<sup>-1</sup>
    - Test id: `spectraltools/tests/test_validation.py::test_two_lists_of_methane`
    - Command, once, in the folder `spectraltools`: `python Tsum_lines.py CH4 output/CH4_sums.npz --processes 8 --hitran 06_HITEMP2020.par.bz2 12C-1H4__MM.pf` (27 core hours for MM, 3 minutes for HITEMP2020)
    - Command, in the folder of SOCRATES: `python -m pytest spectraltools/tests/test_validation.py::test_two_lists_of_methane -m reference_pinned`

---

## Edges of a CO band at 70 bar

**Why this check exists.** At high pressure the far wings of thousands of lines add up and move the edges of a band. With wings that are cut the band is too narrow, and the gas lets too much heat through. With plain Lorentz wings it is far too wide.

**What it tests.** The transmission is the part of the light that passes through the gas. The test calculates it for 7.1 cm of pure CO at 70 bar, at 297 K and 691 K, from all 609,470 lines of the ExoMol list 4thplus. It then finds the wavenumbers where the transmission is 0.2, 0.4, 0.5, 0.6 and 0.8 on both sides of the band.

**How we know the right answer.** Brodbeck et al. (1994)[^cite-brodbeck1994] measured both spectra (their Fig. 6). We read the points from the figure twice, independently; the reads differ by at most 2.1 cm<sup>-1</sup>. The factor for the far wing of CO comes from the same paper and was fitted at 292 K, so the 691 K spectrum is the stronger test.

**Why it matters.** CO is a main gas of hot atmospheres above a magma ocean with little oxygen. Its bands are far apart, so the heat leaves through the windows between them.

![Transmission of 7.1 cm of CO at 70 bar and at 297 K and 691 K: measured points, the new law and lines cut at 40 cm-1](../assets/validation/co_band_edges.svg#only-light)
![Transmission of 7.1 cm of CO at 70 bar and at 297 K and 691 K: measured points, the new law and lines cut at 40 cm-1](../assets/validation/co_band_edges_dark.svg#only-dark)

**How to read the plot.** The horizontal axis is the wavenumber, the vertical axis the transmission. The dots are measured, and their bars show the error of our reading from the figure. The solid line is the shape of the programs. The dashed line has a width of 0.07 cm<sup>-1</sup> bar<sup>-1</sup>, the default value of the Proudspire build, and wings that end at 40 cm<sup>-1</sup>. A pass means that the solid line reaches the transmission of each tested dot less than 8 cm<sup>-1</sup> away from it.

**Known limit.** The two upper dots on the right side at 297 K are not part of the test. The authors had to take off the absorption of CO<sub>2</sub> there, and they name this correction as uncertain; their own calculated curve misses these dots too.

??? info "Test details"
    - Reference: Brodbeck et al. (1994), Fig. 6a and 6b; data in `spectraltools/tests/data/brodbeck1994_fig6.csv`
    - Tolerance: 8 cm<sup>-1</sup> at 18 points. The new law is at most 4.5 cm<sup>-1</sup> off at 17 of them, and 7.9 cm<sup>-1</sup> at the point next to the two that do not count. The dashed law is up to 14 cm<sup>-1</sup> off, and the test asserts that it fails.
    - Calculation: lines up to 6000 cm<sup>-1</sup>; the transmission is a running mean over 5 cm<sup>-1</sup>
    - Test id: `spectraltools/tests/test_validation.py::test_band_edges_of_dense_co`
    - Command, in the folder of SOCRATES: `python -m pytest spectraltools/tests/test_validation.py::test_band_edges_of_dense_co -m reference_pinned`

---

## CO<sub>2</sub> at 5 to 40 bar and 770 to 1280 K

**Why this check exists.** The measurements behind the far-wing factor of CO<sub>2</sub> end at 750 K for the band at 4.3 µm, and at lower temperatures for the other bands. In hotter gas the programs keep the factor of 750 K. An atmosphere above a magma ocean is hotter, so this case tests that step.

**What it tests.** The test calculates the transmission of pure CO<sub>2</sub> from the 3.2 billion lines of the ExoMol list Dozen, for 8 conditions: 5, 10, 20 and 40 bar, at about 775 K (1900 to 6800 cm<sup>-1</sup>) and 1275 K (1900 to 6600 cm<sup>-1</sup>). The shape of the lines is not adjusted to these spectra.

**How we know the right answer.** Dammann et al. (2024)[^cite-dammann2024] measured the 8 spectra and published them as tables. The paper gives a path of 30.28 cm through the gas. Westlye et al. (2022)[^cite-westlye2022] used the same cell and give 30.28 mm, and the spectra themselves agree with this shorter path. The band at 2.0 µm shows it: it is weak, so its area is the number of molecules in the path times the well-known strength of its lines. The density follows from pressure and temperature, and the path from the area: 3.0 to 3.2 cm in all 8 spectra. The test uses 3.028 cm.

**Why it matters.** CO<sub>2</sub> is the main greenhouse gas of many hot atmospheres. The wings on the blue side of its band at 4.3 µm close a window through which the surface would lose heat.

![Transmission of 3 cm of CO2 at 40 bar and 776 K near the blue edge of the band at 4.3 micrometres: measured, the new law and lines cut at 40 cm-1](../assets/validation/co2_dense_spectra.svg#only-light)
![Transmission of 3 cm of CO2 at 40 bar and 776 K near the blue edge of the band at 4.3 micrometres: measured, the new law and lines cut at 40 cm-1](../assets/validation/co2_dense_spectra_dark.svg#only-dark)

**How to read the plot.** The plot shows the edge of the band at 4.3 µm at 40 bar and 776 K, where the laws differ most. On the left the gas is opaque, on the right it is clear. The dashed line, with wings that end at 40 cm<sup>-1</sup>, becomes clear too early. The new law, the second solid line, follows the measurement. A pass means that the root mean square difference from the measurement is below 0.025 in each of the 8 complete spectra.

**Known limit.** The two papers disagree about the path, and the area of a band decides between them. This case therefore checks the shape of the lines, and not the total strength of the list.

??? info "Test details"
    - Reference: Dammann et al. (2024), supplement, spectra 15 to 18 and 20 to 23. The test downloads them, because their licence (CC BY-NC-ND) differs from that of this repository.
    - Tolerance: the root mean square difference of the transmission is below 0.025 for each spectrum, and the band at 2.0 µm gives the path within 10 %. The new law gives 0.007 to 0.021. The dashed law gives up to 0.034, and the test asserts that it fails.
    - Calculation: lines up to 9000 cm<sup>-1</sup>, strengths interpolated in 1/temperature; the transmission is a running mean over 1 cm<sup>-1</sup>
    - Test id: `spectraltools/tests/test_validation.py::test_spectra_of_hot_dense_co2`
    - Command, once, in the folder `spectraltools`: `python Tsum_lines.py CO2 output/CO2_sums.npz --processes 8` (about 20 minutes)
    - Command, in the folder of SOCRATES: `python -m pytest spectraltools/tests/test_validation.py::test_spectra_of_hot_dense_co2 -m reference_pinned`

---

## Far wings of steam at 575 to 875 K

**Why this check exists.** Between the absorption bands of steam most of the absorption comes from the far wings of lines that lie hundreds of cm<sup>-1</sup> away. Above 500 K the programs use one factor for these wings, $e^{-d/600}$, with the distance $d$ in cm<sup>-1</sup>. Few measurements exist for such hot steam, so the factor needs a test on each of them.

**What it tests.** The test calculates the absorption of pure steam at 31 wavenumbers beside the bands at 6.3 µm and 2.7 µm, at 575, 675, 775 and 875 K. It takes off the lines within 30 cm<sup>-1</sup>. The rest comes from the far wings. It grows with the square of the density, because an absorbing molecule needs a partner that collides with it, so the test divides it by this square.

**How we know the right answer.** Hartmann et al. (1993)[^cite-hartmann1993] measured steam up to 900 K and 70 atm and give 104 values in their Tables 1 to 3. The length of 600 cm<sup>-1</sup> was chosen with the band strength in the next case, not with these values.

**Why it matters.** A surface at 1000 K radiates strongly near 2500 cm<sup>-1</sup>, in the gap between these two bands. The far wings decide how much of this heat passes through the steam.

![Absorption by the far wings of steam at 675 K beside two bands: measured, the new law and a Lorentz line without a factor](../assets/validation/h2o_far_wings.svg#only-light)
![Absorption by the far wings of steam at 675 K beside two bands: measured, the new law and a Lorentz line without a factor](../assets/validation/h2o_far_wings_dark.svg#only-dark)

**How to read the plot.** The horizontal axis is the wavenumber, on the left above the band at 6.3 µm and on the right above the band at 2.7 µm. The vertical axis is the absorption by the far wings on a logarithmic scale, in cm<sup>-1</sup> for a gas of 1 amagat (the density at 273.15 K and 1 atm). The dots are measured at 675 K. The solid line is the law of the programs, the dashed line a Lorentz line without a factor. Lines cut at 25 cm<sup>-1</sup> would give 0. In the gap from 2400 to 2600 cm<sup>-1</sup> and beside the band at 2.7 µm, a pass means that the typical factor between the solid line and the dots of all temperatures is below 1.5.

**Known limit.** Over all 104 values the typical factor is 1.51, so the law just misses the limit of 1.5. The miss comes from the 32 values close to the band at 6.3 µm, where the typical factor is 1.77 and the law is up to 3.2 times too strong. The measured values are uncertain there too: the authors note that an error of 10 % in the nearby lines would change them by about 50 %. In the gap from 2400 to 2600 cm<sup>-1</sup> it is 14 % too strong on average, and beside the band at 2.7 µm 2 %.

??? info "Test details"
    - Reference: Hartmann et al. (1993), Tables 1 to 3; data in `spectraltools/tests/data/hartmann1993_tables.csv`
    - Tolerance: 1.5 for the typical factor, the exponential of the root mean square of ln(calculated / measured). This is the spread of published values: MT_CKD was about 50 % too strong at 2500 cm<sup>-1</sup> before measurements at room temperature corrected it (Mlawer et al. 2023[^cite-mlawer2023], section 3.1), and Hartmann et al. (p. 682) give 50 % for their own values near 2100 cm<sup>-1</sup>. No second experiment exists beside these two bands at 575 to 875 K.
    - Result: 1.21 from 2400 to 2600 cm<sup>-1</sup> (6 values), 1.38 from 4100 to 4580 cm<sup>-1</sup> (66 values), and 1.51 over all 104 values. The test asserts the limit in the first 2, and holds the third at 1.51 as a known miss. A Lorentz line without a factor gives 2.98, and the test asserts that it fails.
    - Calculation: 20 amagat; the shape for pure H<sub>2</sub>O; the pressure for the width from the ideal gas law
    - Test id: `spectraltools/tests/test_validation.py::test_far_wings_of_hot_steam`
    - Command, once, in the folder `spectraltools`: `python Tsum_lines.py H2O output/H2O_sums.npz --processes 8`
    - Command, in the folder of SOCRATES: `python -m pytest spectraltools/tests/test_validation.py::test_far_wings_of_hot_steam -m reference_pinned`

---

## Steam at 673 K and 70 to 400 bar

**Why this check exists.** The far wings carry strength out of a band. At 400 bar this is a measurable part of the whole band, so its total strength tests the same factor in much denser steam.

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

---

## Heat loss of a column of gas

**Why this check exists.** A spectral file replaces the thousands of lines in a band by a few k-terms. The other cases on this page test the lines. This case tests whether the file still gives the right heat loss after the fit.

**What it tests.** Ground at 1200 K radiates heat through 10 bar of pure CO. The test calculates how much of it leaves at the top in each band, with a spectral file and the program `Cl_run_cdf` of SOCRATES. If the file also holds SO<sub>2</sub> or CO<sub>2</sub>, the test does the same for them. It uses two ways in which SOCRATES can mix the gases of a file: random overlap with resorting, and equivalent extinction, the default of AGNI and PROTEUS.

**How we know the right answer.** A second calculation sends the heat through the same 79 layers, but with the absorption of all lines at 1.6 million wavenumbers. It has no bands and no k-terms. Both calculations use the same mean angle of the light, and neither contains the absorption by pairs of molecules.

**Why it matters.** The heat that leaves at the top of the atmosphere sets how fast a magma ocean cools.

![Heat loss of ground at 1200 K through 10 bar of CO against the wavenumber: line by line, with the spectral file, and black ground without gas](../assets/validation/heat_loss_of_columns.svg#only-light)
![Heat loss of ground at 1200 K through 10 bar of CO against the wavenumber: line by line, with the spectral file, and black ground without gas](../assets/validation/heat_loss_of_columns_dark.svg#only-dark)

**How to read the plot.** The horizontal axis is the wavenumber, the vertical axis the heat loss for each cm<sup>-1</sup>, as the mean of a band. The solid line is the calculation with all lines, the dashed line the one with the spectral file. The dotted curve is the heat that the ground radiates. Where the lines follow this curve, the gas is clear; where they fall to 0, it is opaque. For a file of 2048 bands, a pass means that the differences of all bands, each taken as a positive number, add up to less than 5 % of the heat loss. For a file with fewer bands the test only reports this sum.

Files with all 14 gases give these sums. The row of H<sub>2</sub>O is the same calculation for steam with its continuum; the test does not repeat it.

| Gas | 64 bands, random overlap with resorting | 64 bands, equivalent extinction | 2048 bands, resorting | 2048 bands, equivalent extinction |
|---|---|---|---|---|
| CO | 1.5 % | 2.3 % | 0.4 % | 0.5 % |
| SO<sub>2</sub> | 5.7 % | 4.9 % | 0.8 % | 0.8 % |
| CO<sub>2</sub> | 4.9 % | 5.8 % | 2.0 % | 2.1 % |
| H<sub>2</sub>O | 5.9 % | 5.9 % | | |

**Known limit.** Most of these differences come from the step that mixes the gases, also when only one gas is present. SOCRATES multiplies the k-terms of all gases in the file and sorts the products into as many groups as water vapour has k-terms. With 20 groups the sums are 0.7 % (CO), 1.9 % (SO<sub>2</sub>) and 2.5 % (CO<sub>2</sub>). The case does not show the error for a real mixture.

**Known limit for starlight.** This case has no sun. The width of each k-term follows from the heat radiation at 1400 K, not from starlight, so the absorption of starlight in cold water vapour is less exact. An example is light of a star of 5000 K in H<sub>2</sub>O at 300 K and 10 bar, with so much vapour that the lines let half of the light through (0.50). In the 4 bands from 10,296, 11,299, 12,400 and 13,608 cm<sup>-1</sup> on, the file with all lines lets 0.45, 0.70, 0.56 and 0.39 through, and the Proudspire file of 64 bands of [Zenodo record 23838157](https://zenodo.org/records/23838157) 0.45, 0.62, 0.06 and 0.29.

??? info "Test details"
    - Reference: the same column line by line, with the strengths of the ExoMol lists and the line shapes of the programs
    - Tolerance: 0.05 of the heat loss for the sum of the differences in all bands, for random overlap with resorting and at least 2048 bands. The file of the tutorial, with CO alone, gives 0.0035. The Proudspire file of 64 bands of [Zenodo record 23838157](https://zenodo.org/records/23838157) gives 0.052 for CO, 0.14 for CO<sub>2</sub> and 1.54 for SO<sub>2</sub>.
    - Calculation: dry adiabat, at least 200 K; no sun, no scattering; 0 to 20,000 cm<sup>-1</sup>
    - Plot: a file made with these programs. The test makes and compares the plot only for files with 64 bands and 14 gases.
    - Test id: `spectraltools/tests/test_columns.py::test_heat_loss_of_columns`
    - Before the test: steps 1, 4 and 5 of the [tutorial](../Tutorials/line_opacities.md), which make `output/Test.sf`
    - Command, in the folder of SOCRATES: `python -m pytest spectraltools/tests/test_columns.py -m reference_pinned`

---

## Limit of the heat loss of steam

**Why this check exists.** Below 400 K a spectral file takes the absorption of steam from two sources: the lines, each cut at 25 cm<sup>-1</sup>, and the continuum of MT_CKD, which stands for all that lies outside of the cut. A gap between the two, or a part that counts twice, changes the heat loss of every planet with water.

**What it tests.** An atmosphere of steam lies above water. At each height the steam is saturated, so its temperature follows the boiling curve of water. The test calculates the heat loss for water from 260 to 600 K, with a spectral file and with the sum over all lines.

**How we know the right answer.** When the water is warmer than about 300 K, its heat no longer gets through the steam. The heat loss then comes from the same high layers for each temperature of the water and stays constant. Published calculations give this limit: 282 W/m<sup>2</sup> by Goldblatt et al. (2013)[^cite-goldblatt2013] and 291 W/m<sup>2</sup> by Kopparapu et al. (2013)[^cite-kopparapu2013].

**Why it matters.** A planet that absorbs more sunlight than this limit heats up until its oceans are gone (runaway greenhouse).

![Heat loss of saturated steam against the temperature of the water: line by line, with the spectral file, the published limits, and a black ground without steam](../assets/validation/limit_of_steam.svg#only-light)
![Heat loss of saturated steam against the temperature of the water: line by line, with the spectral file, the published limits, and a black ground without steam](../assets/validation/limit_of_steam_dark.svg#only-dark)

**How to read the plot.** The horizontal axis is the temperature of the ground [K], here water, and the vertical axis the heat loss [W/m<sup>2</sup>]. The dotted curve is the heat that the water radiates. The solid line is the sum over all lines, the dots are the results with the spectral file, and the band holds the published limits. A pass means that the solid line lies in the band at 400 K, and that each dot lies within 2 % of the line.

**Known limit.** The two published values differ by 3 %. The limit depends on the version of the continuum and on the mean over the angle of the light: with the older MT_CKD 3.2 the same column loses 7 to 8 W/m<sup>2</sup> less. This program uses MT_CKD 4.3 and gives 290 W/m<sup>2</sup>, close to the upper end of the band.

??? info "Test details"
    - Reference: Goldblatt et al. (2013), Kopparapu et al. (2013); the same column line by line
    - Tolerance: 282 to 291 W/m<sup>2</sup> for the calculation line by line at 400 K (result 289.8); 0.02 for the file against this calculation at 260, 280, 320, 400 and 600 K. A file of 64 bands with 14 gases gives 243.1, 279.1, 287.7, 287.7 and 287.5 W/m<sup>2</sup>, at most 0.7 % below the calculation. The Proudspire file of 64 bands of [Zenodo record 23838157](https://zenodo.org/records/23838157) lies 1.5 to 2.1 % above the calculation and fails.
    - Calculation: saturation curve of IAPWS, at least 200 K; no sun, no scattering, no clouds; 0 to 4000 cm<sup>-1</sup>
    - Plot: a file made with these programs. The test makes and compares the plot only for files with 64 bands and 14 gases.
    - Test id: `spectraltools/tests/test_columns.py::test_limit_of_steam`
    - Before the test: `output/H2O_sums.npz` and `output/Test.sf`, a spectral file with H<sub>2</sub>O
    - Command, in the folder of SOCRATES: `python -m pytest spectraltools/tests/test_columns.py -m reference_pinned`

---

## Hot steam against DACE

This section compares two calculations. It is not a test of the repository, and neither side is a measurement.

[DACE](https://dace.unige.ch/opacityDatabase/) is a public database of cross-sections, made with the program HELIOS-K (Grimm et al. 2021[^cite-grimm2021]). For H<sub>2</sub>O it uses the same line list as these programs, POKAZATEL. We calculated the heat loss of six columns of pure steam line by line, once with the cross-sections of DACE and once with the shape of these programs. The ground is black. The temperature falls with height along a dry adiabat, but never below the boiling curve of water or 200 K:

| Ground | Pressure at the ground | Heat loss with DACE [W/m<sup>2</sup>] | These programs / DACE | These programs with the width of DACE / DACE |
|---|---|---|---|---|
| 1500 K | 1 bar | 12,943 | 0.72 | 1.04 |
| 1500 K | 100 bar | 388 | 0.94 | 1.09 |
| 2500 K | 1 bar | 68,414 | 0.86 | 1.02 |
| 2500 K | 100 bar | 4,510 | 0.73 | 1.05 |
| 3500 K | 1 bar | 535,070 | 0.98 | 1.00 |
| 3500 K | 100 bar | 43,335 | 0.89 | 0.99 |

**The cause is the width of the lines.** At 1200 K and 1 bar the half width is 0.15 cm<sup>-1</sup> here and 0.035 cm<sup>-1</sup> in DACE. Wider lines fill the clear gaps between them, so less heat gets out. The last column of the table changes only this width. Five of the six columns then agree with DACE to about 5 %; the column of 1500 K and 100 bar goes from 6 % below DACE to 9 % above. Two other differences matter less. In the columns of 1500 K and 1 bar and of 2500 K and 100 bar, wings that end at 100 cm<sup>-1</sup>, as in DACE, change the ratio from 0.72 and 0.73 to 0.73 and 0.75. Without the self continuum the ratio is 0.73 and 0.77. The columns with DACE take their continuum from a spectral file.

**What supports the wide lines.** In pure steam, water molecules collide with each other, and such collisions make a line about five times wider than collisions with air:

- **Size.** The mean over the lines of HITRAN2016, weighted with their strength at 296 K, is 0.44 cm<sup>-1</sup> atm<sup>-1</sup> in steam and 0.08 in air. The programs use 0.40.
- **Change with temperature.** Schroeder et al. (2018)[^cite-schroeder2018] measured lines of pure steam from 6801 to 7188 cm<sup>-1</sup>, at 296 to 1305 K and up to 0.02 bar. The mean exponent of 254 lines is 0.702. The programs use 0.70.
- **The narrow lines are a default.** The absorption of DACE between the lines fits a width of 0.07 cm<sup>-1</sup> bar<sup>-1</sup> with the exponent 0.5. These are the default values in the [ExoMol file of POKAZATEL](https://www.exomol.com/db/H2O/1H2-16O/POKAZATEL/1H2-16O__POKAZATEL.def), not values for steam.

**What is uncertain.** Above 1305 K the exponent is extrapolated. In hot gas the strong lines also start from higher levels, and these lines are narrower: with the strengths at 1500 K, the mean over the HITRAN2016 lines is 0.27 cm<sup>-1</sup> atm<sup>-1</sup>, but this list misses many lines of hot steam. With such a mean for each temperature, the column of 1500 K and 1 bar loses 3 % more heat, and the column of 2500 K and 100 bar 1.5 %.

The comparison with DACE alone does not decide which width is right; the measurements above favour the wide lines up to 1305 K.

---

## Heat radiation of the air in the tropics

**Why this check exists.** The other cases on this page test thick or hot gas. The upper layers of every atmosphere are thin and cold, and much of the heat of a planet leaves from there. In thin gas a line is narrow, so its width and the grid of the programs matter more than its far wings.

**What it tests.** A column of air above ground at 300 K, with H<sub>2</sub>O, CO<sub>2</sub>, O<sub>3</sub> and CH<sub>4</sub> as in the tropics today. The test calculates two fluxes: the heat that leaves at the top, and the heat that the air sends down to the ground. It does so with all lines and with a spectral file.

**How we know the right answer.** Hogan & Matricardi (2020)[^cite-hogan2020] describe CKDMIP, a project that compares programs for the heat radiation of gases. It published the fluxes of this column. They come from another program (LBLRTM) and another line list (mostly HITRAN 2012), at steps of 0.0002 to 0.005 cm<sup>-1</sup>. The line sums on this page have steps of 0.0125 cm<sup>-1</sup>.

**Why it matters.** A planet with a cold upper atmosphere cools through these layers, also when a magma ocean lies below.

![Heat flux of tropical air against the wavenumber, at the top and at the ground: published by CKDMIP, line by line with the new programs, and a black ground at 300 K](../assets/validation/fluxes_of_thin_air.svg#only-light)
![Heat flux of tropical air against the wavenumber, at the top and at the ground: published by CKDMIP, line by line with the new programs, and a black ground at 300 K](../assets/validation/fluxes_of_thin_air_dark.svg#only-dark)

**How to read the plot.** The horizontal axis is the wavenumber, the vertical axis the heat flux for each cm<sup>-1</sup>, as the mean of a band of CKDMIP. The left panel shows the heat that leaves at the top, the right panel the heat from the air to the ground. The solid line is the published flux, the dashed line the calculation with the new programs. The dotted curve is the heat of a black ground at 300 K. On the left, a flux below this curve means that the gas holds heat back; the deep gap near 670 cm<sup>-1</sup> is CO<sub>2</sub>. A pass means that the sum over all bands agrees within 1 % in both panels.

| | Heat out at the top [W/m<sup>2</sup>] | Heat from the air to the ground [W/m<sup>2</sup>] |
|---|---|---|
| CKDMIP | 268.6 | 406.9 |
| line by line | 266.7 | 403.8 |
| the same without N<sub>2</sub>O and the continuum of steam in air | 272.1 | 399.6 |
| spectral file with 64 bands | 270.8 | 401.4 |

**Known limit: 32 bands are too few for thin air.** For the pressures and temperatures of the Earth's atmosphere, use a file with 64 bands or more. The file with 32 bands lets 1.6 % too little heat out at the top when SOCRATES mixes the gases with resorting. With equivalent extinction, the default of AGNI and PROTEUS, it is 2.2 %. Both values miss the limit of 1 % of this case. The 4 files with more bands that were tested stay below it:

| Spectral file | Error at the top, resorting | Error at the top, equivalent extinction | Sum of the differences of all bands at the top, resorting |
|---|---|---|---|
| 32 bands | -1.6 % | -2.2 % | 2.0 % |
| 64 bands | -0.5 % | -0.98 % | 0.9 % |
| 128 bands | -0.5 % | -0.8 % | 0.9 % |
| 256 bands | -0.4 % | -0.9 % | 0.9 % |
| 2048 bands | -0.6 % | -0.9 % | 1.3 % |
| Proudspire, 32 bands | -0.3 % | -0.2 % | 2.7 % |

The last column takes the difference of each band as a positive number, so errors of opposite sign in two bands do not cancel. Inside a band they still do, so compare this column only between files with the same bands. It shows why the Proudspire file with 32 bands only looks better: its total is right because its errors cancel, but band by band it is further from the lines than the new file.

Nearly half of the missing heat, 2.0 of 4.4 W/m<sup>2</sup>, belongs to the band from 623 to 748 cm<sup>-1</sup>, which holds the middle of the CO<sub>2</sub> band and its edge. A wide band like this one holds both opaque and clear wavenumbers. The cause is only partly known. The width of each k-term follows from the heat radiation at 1400 K, not from that at the temperature of the air. The sum over all lines gives only 0.3 % less heat out when it takes the shape of the radiation at 1400 K inside each band. This does not test the widths of the k-terms themselves.

**Known limit: gases that are not in the files.** The spectral files have no N<sub>2</sub>O and no continuum of steam in air. So the test compares a file with the lines of the third row, not with CKDMIP. The two missing parts lower the heat out at the top by 5.4 W/m<sup>2</sup> in this column. CKDMIP uses the older continuum MT_CKD 3.2 and also has the absorption by pairs of O<sub>2</sub> and N<sub>2</sub>; this calculation uses MT_CKD 4.3 and leaves the pairs out.

??? info "Test details"
    - Reference: Hogan & Matricardi (2020), data set `evaluation1`, scenario `present`, column 25; without CFC-11 and CFC-12, by the published differences. Data in `spectraltools/tests/data/ckdmip_thin_air.json`
    - Tolerance, lines against CKDMIP: 0.01 for both fluxes (results -0.7 % and -0.8 %). A common width of 0.07 cm<sup>-1</sup> bar<sup>-1</sup> for every gas, with lines that end at 25 (H<sub>2</sub>O) or 40 cm<sup>-1</sup>, gives +1.05 % and -1.39 % and fails. This was a separate run, not a part of the test, and the Proudspire files do not treat each gas in this way.
    - Tolerance, file against lines: 0.01 for both fluxes. With 64 bands the errors at the top and at the ground are -0.48 % and +0.45 % with resorting, -0.98 % and +0.42 % with equivalent extinction. For a file with 32 bands the test expects an error above the limit (strict expected failure), so the Proudspire file with 32 bands, which stays below it, fails.
    - Tolerance, error of 32 bands: 0.0002 for each error of the file with all 14 gases, -1.61 % and +0.94 % with resorting, -2.18 % and +0.90 % with equivalent extinction.
    - Calculation: 54 layers and 1 mean angle of the light, as in the reference; 0 to 3260 cm<sup>-1</sup>. The comparison of a file with the lines takes the whole bands of the file in this range: up to 3227 cm<sup>-1</sup> with 32 bands, 3075 with 64, 3144 with 128, 3219 with 256 and 3251.5 with 2048. The part of N<sub>2</sub>O comes from the lines of HITRAN2016 and stands in the data file.
    - Test ids, in `spectraltools/tests/test_columns.py`: `test_fluxes_of_thin_air` (lines against CKDMIP), `test_thin_air_with_the_spectral_file` (file against lines), `test_error_of_32_bands_in_thin_air`
    - Before the test: `output/<gas>_sums.npz` of the 4 gases and `output/Test.sf`, a spectral file with these gases
    - Command, in the folder of SOCRATES: `python -m pytest spectraltools/tests/test_columns.py -m reference_pinned`

[^cite-chubb2021]: K. L. Chubb, M. Rocchetto, S. N. Yurchenko, M. Min, I. Waldmann, J. K. Barstow, P. Mollière, A. F. Al-Refaie, M. W. Phillips, J. Tennyson, *[The ExoMolOP database: Cross sections and k-tables for molecules of interest in high-temperature exoplanet atmospheres](https://doi.org/10.1051/0004-6361/202038350)*, Astronomy & Astrophysics, 646, A21, 2021. [SciX](https://scixplorer.org/abs/2021A%26A...646A..21C/abstract).
[^cite-hargreaves2020]: R. J. Hargreaves, I. E. Gordon, M. Rey, A. V. Nikitin, V. G. Tyuterev, R. V. Kochanov, L. S. Rothman, *[An accurate, extensive, and practical line list of methane for the HITEMP database](https://doi.org/10.3847/1538-4365/ab7a1a)*, The Astrophysical Journal Supplement Series, 247, 55, 2020. Tables 1 and 2. [SciX](https://scixplorer.org/abs/2020ApJS..247...55H/abstract).
[^cite-brodbeck1994]: C. Brodbeck, J. P. Bouanich, Nguyen Van-Thanh, J. M. Hartmann, B. Khalil, R. Le Doucen, *[Absorption of radiation by gases from low to high pressures. II. Measurements and calculations of CO infrared spectra](https://doi.org/10.1051/jp2:1994249)*, Journal de Physique II, 4, 2101-2118, 1994. [SciX](https://scixplorer.org/abs/1994JPhy2...4.2101B/abstract).
[^cite-dammann2024]: M. Dammann, R. Weber, A. Fateev, S. Clausen, M. Alberti, T. Kolb, M. Mancini, *[Thermal radiation at high-temperature and high-pressure conditions: Validation of HITEMP-2010 for carbon dioxide](https://doi.org/10.1016/j.jqsrt.2024.109121)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 329, 109121, 2024. [SciX](https://scixplorer.org/abs/2024JQSRT.32909121D/abstract).
[^cite-westlye2022]: F. R. Westlye, B. A. K. Hartz, A. Ivarsson, A. Fateev, S. Clausen, *[Evaluation of spectral radiative properties of gases in high-pressure combustion](https://doi.org/10.1016/j.jqsrt.2022.108089)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 280, 108089, 2022. [SciX](https://scixplorer.org/abs/2022JQSRT.28008089W/abstract).
[^cite-hartmann1993]: J. M. Hartmann, M. Y. Perrin, Q. Ma, R. H. Tipping, *[The infrared continuum of pure water vapor: Calculations and high-temperature measurements](https://doi.org/10.1016/0022-4073(93)90010-F)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 49, 675-691, 1993. [SciX](https://scixplorer.org/abs/1993JQSRT..49..675H/abstract).
[^cite-jin2003]: Y. Jin, S. Ikawa, *[Near-infrared spectroscopic study of water at high temperatures and pressures](https://doi.org/10.1063/1.1628667)*, The Journal of Chemical Physics, 119, 12432-12438, 2003. [SciX](https://scixplorer.org/abs/2003JChPh.11912432J/abstract).
[^cite-mlawer2023]: E. J. Mlawer, K. E. Cady-Pereira, J. Mascio, I. E. Gordon, *[The inclusion of the MT_CKD water vapor continuum model in the HITRAN molecular spectroscopic database](https://doi.org/10.1016/j.jqsrt.2023.108645)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 306, 108645, 2023. [SciX](https://scixplorer.org/abs/2023JQSRT.30608645M/abstract).
[^cite-grimm2021]: S. L. Grimm, M. Malik, D. Kitzmann, A. Guzmán-Mesa, H. J. Hoeijmakers, C. Fisher, J. M. Mendonça, S. N. Yurchenko, J. Tennyson, F. Alesina, N. Buchschacher, J. Burnier, D. Segransan, R. L. Kurucz, K. Heng, *[HELIOS-K 2.0 Opacity Calculator and Open-source Opacity Database for Exoplanetary Atmospheres](https://doi.org/10.3847/1538-4365/abd773)*, The Astrophysical Journal Supplement Series, 253, 30, 2021. [SciX](https://scixplorer.org/abs/2021ApJS..253...30G/abstract).
[^cite-schroeder2018]: P. J. Schroeder, M. J. Cich, J. Yang, F. R. Giorgetta, W. C. Swann, I. Coddington, N. R. Newbury, B. J. Drouin, G. B. Rieker, *[Speed-dependent Voigt lineshape parameter database from dual frequency comb measurements up to 1305 K. Part I: Pure H2O absorption, 6801-7188 cm-1](https://doi.org/10.1016/j.jqsrt.2018.02.025)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 210, 240-250, 2018. [SciX](https://scixplorer.org/abs/2018JQSRT.210..240S/abstract).
[^cite-goldblatt2013]: C. Goldblatt, T. D. Robinson, K. J. Zahnle, D. Crisp, *[Low simulated radiation limit for runaway greenhouse climates](https://doi.org/10.1038/ngeo1892)*, Nature Geoscience, 6, 661-667, 2013. [SciX](https://scixplorer.org/abs/2013NatGe...6..661G/abstract).
[^cite-kopparapu2013]: R. K. Kopparapu, R. Ramirez, J. F. Kasting, V. Eymet, T. D. Robinson, S. Mahadevan, R. C. Terrien, S. Domagal-Goldman, V. Meadows, R. Deshpande, *[Habitable zones around main-sequence stars: new estimates](https://doi.org/10.1088/0004-637X/765/2/131)*, The Astrophysical Journal, 765, 131, 2013. [SciX](https://scixplorer.org/abs/2013ApJ...765..131K/abstract).
[^cite-hogan2020]: R. J. Hogan, M. Matricardi, *[Evaluating and improving the treatment of gases in radiation schemes: the Correlated K-Distribution Model Intercomparison Project (CKDMIP)](https://doi.org/10.5194/gmd-13-6501-2020)*, Geoscientific Model Development, 13, 6501-6521, 2020. [SciX](https://scixplorer.org/abs/2020GMD....13.6501H/abstract).
