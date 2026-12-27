# Opacity of a gas from its line list

In this tutorial you turn the line list of carbon monoxide into a spectral file. CO has a short list of 609,470 lines, so the first three steps take a minute. The same commands work for the other gases of the [reference table](../Reference/line_opacity_reference.md#gases).

You need a compiled SOCRATES (see [Installation](../How-to/installation.md)), an internet connection, and the Python packages `numpy`, `scipy`, `pandas`, `netCDF4` and `matplotlib`. Start in the folder of SOCRATES:

```bash
. ./set_rad_env
cd spectraltools
mkdir -p output
```

---

## 1. Sum the lines

The strength of a line depends on the temperature only. The first program reads the list from the ExoMol server and adds the strengths of all lines in each bin of 0.0125 cm<sup>-1</sup>, for 57 temperatures:

```bash
python Tsum_lines.py CO output/CO_sums.npz
```

The last line of its output compares the number of lines with the number that ExoMol states:

```
LineList(molecule='CO', isotopologue='12C-16O', name='4thplus'): 609470 lines in 1 files, of 609470
```

---

## 2. Check the strength

Open Python in the same folder and add up the bins:

```python
import numpy as np

with np.load("output/CO_sums.npz") as f:
    strength, temperatures = f["strength"], f["temperatures"]

for t in (300, 1000, 3000):
    total = strength[:, temperatures == t].sum(dtype=float)
    print(f"{t} K: {total:.3e} cm per molecule")
```

```
300 K: 1.028e-17 cm per molecule
1000 K: 1.027e-17 cm per molecule
3000 K: 1.238e-17 cm per molecule
```

The lines of this isotopologue in the HITRAN2016 database add up to 1.042 × 10<sup>-17</sup> cm per molecule at 296 K, divided by its natural abundance. That is 1.4 % more. The total hardly changes up to 1000 K, but it moves to other wavenumbers, because the molecules fill higher levels.

---

## 3. See what pressure does

The pressure gives each line its width and its far wings. This block calculates the transmission of 1000 kg m<sup>-2</sup> of CO at 1000 K, the part of the light that passes through:

```python
import matplotlib.pyplot as plt

import src.phys as phys
import src.wings as wings
from src.lines import BIN

temperature = 1000.0                                # K
column = 1000.0                                     # kg m-2
gas, grid = wings.GASES["CO"], wings.Grid(len(strength))
lines = strength[:, temperatures == temperature][:, 0].astype(float)
transformed = wings.transform(lines, gas, temperature, grid)

fig, ax = plt.subplots(figsize=(7, 3.6), layout="constrained")
for pressure in (1.0, 10.0, 100.0):                 # bar
    shapes = wings.line_shapes("CO", gas, pressure, temperature, 1.0, grid)
    spectrum = wings.widen(transformed, shapes, grid)
    print(f"{pressure:g} bar: {spectrum.sum() / lines.sum():.4f} of the strength")
    kappa = spectrum / BIN * phys.N_av / gas.molar_mass * 0.1  # cm-1 per molecule cm-2 -> m2 kg-1
    transmission = np.exp(-kappa * column)
    mean = transmission[: 5000 * 80].reshape(-1, 400).mean(1)  # means over 5 cm-1
    ax.plot((np.arange(len(mean)) + 0.5) * 5, mean, label=f"{pressure:g} bar")
ax.set(xlabel="wavenumber [cm$^{-1}$]", ylabel="transmission")
fig.legend(loc="outside lower center", ncols=3)
fig.savefig("output/CO_transmission.png", dpi=150)
```

```
1 bar: 1.0000 of the strength
10 bar: 1.0000 of the strength
100 bar: 1.0000 of the strength
```

![Transmission of 1000 kg per square metre of CO at 1000 K and at 1, 10 and 100 bar](../assets/tutorials/co_transmission.svg#only-light)
![Transmission of 1000 kg per square metre of CO at 1000 K and at 1, 10 and 100 bar](../assets/tutorials/co_transmission_dark.svg#only-dark)

The gas is opaque in three ranges: its rotation lines below 250 cm<sup>-1</sup>, the main band near 2140 cm<sup>-1</sup> and the first overtone near 4260 cm<sup>-1</sup>. Between them it is clear. With more pressure the bands become wider, but the strength of the lines stays the same. [The far wing](../Explanations/line_opacities.md#the-far-wing) explains why the windows stay open.

---

## 4. Write the cross-sections

The second program does the same for 18 pressures and 57 temperatures, and writes the file that `Ccorr_k` reads. It has 8 GB:

```bash
python Tmake_crosssections.py CO output/CO_sums.npz output/Test_CO.nc --threads 4
```

The name of the file is the name of the new spectral file, here `Test`, and the gas.

---

## 5. Fit the spectral file

```bash
python Tmake_spectralfile_lines.py Test 64 --gases CO --jobs 1 --threads 4
```

This makes `output/Test.sf` and `output/Test.sf_k` with 64 bands. For a file of several gases, make the cross-sections of each one first, and name all of them after `--gases`. Pairs of gases need the files of `Tdownload_cia.py`.

---

## Another gas

A gas that is not in the reference table needs three entries:

1. its line list on ExoMol, in `LISTS` in `src/lines.py`;
2. its molar mass, width, exponent and wing, in `GASES` in `src/wings.py`, with the source of each value;
3. a number in SOCRATES, in `src/radiance_core/gas_list_pcf.F90`.

Without a measurement of the far wing, take the law `exp` with a length of 40 cm<sup>-1</sup>. It lies between the measured lengths of CO, CO<sub>2</sub> and CH<sub>4</sub>.

**Where this is checked.** [Validation of the line opacities](../Validation/line_opacities.md) compares the spectra of dense CO and CO<sub>2</sub> with measurements.
