# PROTEUS spectral files

!!! note
    The spectral files described here have been generated specifically for use within the PROTEUS framework, covering atmospheric compositions relevant to exoplanet and planetary science applications. They are distinct from the [standard Met Office spectral files](spectral_file_reference.md) distributed with SOCRATES for Earth atmosphere modelling.

---

## Spectral file summary table

Each spectral file is identified by a codename and a band count; several codenames are available at multiple resolutions. All files are in the standard SOCRATES spectral file format. The Generation III files are made with the [`spectraltools`](https://github.com/FormingWorlds/SOCRATES/tree/main/spectraltools) scripts in this repository; [Building spectral files](../Explanations/spectraltools_pipeline.md) describes how.

A quick reference, with one row per codename. Click a codename for its details and data sources, or a band count for its record in the [PROTEUS Zenodo community](https://zenodo.org/communities/proteus_framework). Band counts without a link have no Zenodo record yet.

### Generation III

| Codename | Purpose | Bands | Gases |
|----------|---------|-------|-------|
| [Snowline](#snowline) | Water | [2048](https://zenodo.org/records/23806236 "Snowline 2048 on Zenodo"), [256](https://zenodo.org/records/23806212 "Snowline 256 on Zenodo"), [128](https://zenodo.org/records/23806166 "Snowline 128 on Zenodo"), [64](https://zenodo.org/records/23806186 "Snowline 64 on Zenodo"), [32](https://zenodo.org/records/23806138 "Snowline 32 on Zenodo") | H<sub>2</sub>O |
| [Breezehome](#breezehome) | Oxidised volatiles | [2048](https://zenodo.org/records/23808117 "Breezehome 2048 on Zenodo"), [256](https://zenodo.org/records/23808153 "Breezehome 256 on Zenodo"), [128](https://zenodo.org/records/23808184 "Breezehome 128 on Zenodo"), [64](https://zenodo.org/records/23808200 "Breezehome 64 on Zenodo"), [32](https://zenodo.org/records/23808218 "Breezehome 32 on Zenodo") | H<sub>2</sub>O, CO<sub>2</sub>, CO, O<sub>2</sub>, SO<sub>2</sub>, OCS, S<sub>2</sub> |
| [Cliffshade](#cliffshade) | Reduced volatiles | [2048](https://zenodo.org/records/23836979 "Cliffshade 2048 on Zenodo"), [256](https://zenodo.org/records/23837359 "Cliffshade 256 on Zenodo"), [128](https://zenodo.org/records/23837412 "Cliffshade 128 on Zenodo"), [64](https://zenodo.org/records/23836953 "Cliffshade 64 on Zenodo"), [32](https://zenodo.org/records/23836927 "Cliffshade 32 on Zenodo") | H<sub>2</sub>, CO, CH<sub>4</sub>, S<sub>2</sub>, H<sub>2</sub>S, N<sub>2</sub>, NH<sub>3</sub> |
| [Volenfell](#volenfell) | Rock vapours | [2048](https://zenodo.org/records/23808275 "Volenfell 2048 on Zenodo"), [256](https://zenodo.org/records/23808259 "Volenfell 256 on Zenodo"), [128](https://zenodo.org/records/23808253 "Volenfell 128 on Zenodo"), [64](https://zenodo.org/records/23808244 "Volenfell 64 on Zenodo"), [32](https://zenodo.org/records/23808230 "Volenfell 32 on Zenodo") | CO, O<sub>2</sub>, SiO, TiO, MgO, Na, K, Fe |
| [Proudspire](#proudspire) | Combined volatiles | [2048](https://zenodo.org/records/23838267 "Proudspire 2048 on Zenodo"), [256](https://zenodo.org/records/23838213 "Proudspire 256 on Zenodo"), [128](https://zenodo.org/records/23838187 "Proudspire 128 on Zenodo"), [64](https://zenodo.org/records/23838157 "Proudspire 64 on Zenodo"), [32](https://zenodo.org/records/23837929 "Proudspire 32 on Zenodo") | H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, O<sub>2</sub>, O<sub>3</sub>, CH<sub>4</sub>, SO<sub>2</sub>, OCS, S<sub>2</sub>, H<sub>2</sub>S, N<sub>2</sub>, NH<sub>3</sub>, HCN |
| [Skyborn](#skyborn) | Hot Jupiters | [2048](https://zenodo.org/records/23838562 "Skyborn 2048 on Zenodo"), [256](https://zenodo.org/records/23838507 "Skyborn 256 on Zenodo"), [128](https://zenodo.org/records/23838482 "Skyborn 128 on Zenodo"), [64](https://zenodo.org/records/23838469 "Skyborn 64 on Zenodo"), [32](https://zenodo.org/records/23838451 "Skyborn 32 on Zenodo") | H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, SiO, TiO, VO, MgO, Na, K, Fe |
| [Atmora](#atmora) | Rock vapours and volatiles (smaller set) | [2048](https://zenodo.org/records/23837640 "Atmora 2048 on Zenodo"), [256](https://zenodo.org/records/23837583 "Atmora 256 on Zenodo"), [128](https://zenodo.org/records/23837548 "Atmora 128 on Zenodo"), [64](https://zenodo.org/records/23837520 "Atmora 64 on Zenodo"), [32](https://zenodo.org/records/23837505 "Atmora 32 on Zenodo") | H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, O<sub>2</sub>, CH<sub>4</sub>, SO<sub>2</sub>, S<sub>2</sub>, H<sub>2</sub>S, NH<sub>3</sub>, SiO, TiO, Na, K |
| [Sovngarde](#sovngarde) | Rock vapours and volatiles (larger set) | [2048](https://zenodo.org/records/23839054 "Sovngarde 2048 on Zenodo"), [256](https://zenodo.org/records/23838984 "Sovngarde 256 on Zenodo"), [128](https://zenodo.org/records/23838924 "Sovngarde 128 on Zenodo"), [64](https://zenodo.org/records/23838886 "Sovngarde 64 on Zenodo"), [32](https://zenodo.org/records/23838860 "Sovngarde 32 on Zenodo") | H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, O<sub>2</sub>, O<sub>3</sub>, CH<sub>4</sub>, SO<sub>2</sub>, OCS, S<sub>2</sub>, H<sub>2</sub>S, N<sub>2</sub>, NH<sub>3</sub>, HCN, SiO, TiO, MgO, Na, K, Fe |

### Generation II

| Codename | Purpose | Bands | Gases |
|----------|---------|-------|-------|
| [Kynesgrove](#kynesgrove) | Validation of DACE O<sub>2</sub> cross-sections against SOCRATES line-by-line calculations | [318](https://zenodo.org/records/23190125 "Kynesgrove 318 on Zenodo") | O<sub>2</sub> |
| [Frostflow](#frostflow) | Water-dominated atmospheres (DACE) | [4096](https://zenodo.org/records/15799776 "Frostflow 4096 on Zenodo"), [256](https://zenodo.org/records/15799754 "Frostflow 256 on Zenodo"), [48](https://zenodo.org/records/15696415 "Frostflow 48 on Zenodo"), [16](https://zenodo.org/records/15799743 "Frostflow 16 on Zenodo") | H<sub>2</sub>O |
| [Dayspring](#dayspring) | Mixed volatiles, smaller set than Honeyside (DACE) | [4096](https://zenodo.org/records/15799495 "Dayspring 4096 on Zenodo"), [256](https://zenodo.org/records/15799474 "Dayspring 256 on Zenodo"), [48](https://zenodo.org/records/15721749 "Dayspring 48 on Zenodo"), [16](https://zenodo.org/records/15799318 "Dayspring 16 on Zenodo") | H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, CH<sub>4</sub>, N<sub>2</sub> |
| [Honeyside](#honeyside) | Mixed volatiles; suggested for magma-ocean planets (DACE) | [4096](https://zenodo.org/records/15696457 "Honeyside 4096 on Zenodo"), [256](https://zenodo.org/records/15799731 "Honeyside 256 on Zenodo"), [48](https://zenodo.org/records/15799652 "Honeyside 48 on Zenodo"), [16](https://zenodo.org/records/15799607 "Honeyside 16 on Zenodo") | H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, CH<sub>4</sub>, N<sub>2</sub>, NH<sub>3</sub>, SO<sub>2</sub>, N<sub>2</sub>O, O<sub>3</sub>, HCN, H<sub>2</sub>S |
| [Winterfell](#winterfell) | As Honeyside, with UV cross-sections | [4096](https://zenodo.org/records/18402082 "Winterfell 4096 on Zenodo"), [256](https://zenodo.org/records/18402159 "Winterfell 256 on Zenodo"), [48](https://zenodo.org/records/18402184 "Winterfell 48 on Zenodo"), [16](https://zenodo.org/records/18402217 "Winterfell 16 on Zenodo") | H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, CH<sub>4</sub>, N<sub>2</sub>, NH<sub>3</sub>, SO<sub>2</sub>, N<sub>2</sub>O, O<sub>3</sub>, HCN, H<sub>2</sub>S, O<sub>2</sub> |
| [Dragonstone](#dragonstone) | As Winterfell, without O<sub>2</sub> | [4096](https://zenodo.org/records/18922546 "Dragonstone 4096 on Zenodo"), [256](https://zenodo.org/records/18910878 "Dragonstone 256 on Zenodo"), [48](https://zenodo.org/records/18922528 "Dragonstone 48 on Zenodo"), [16](https://zenodo.org/records/18922335 "Dragonstone 16 on Zenodo") | H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, CH<sub>4</sub>, N<sub>2</sub>, NH<sub>3</sub>, SO<sub>2</sub>, N<sub>2</sub>O, O<sub>3</sub>, HCN, H<sub>2</sub>S |
| [Sunspear](#sunspear) | Reproducing Ranjan & Sasselov (2016)[^cite-ranjan2016]: UV for CO<sub>2</sub>, SO<sub>2</sub> and H<sub>2</sub>S only | 4096, 256, 48, 16 | H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, CH<sub>4</sub>, N<sub>2</sub>, NH<sub>3</sub>, SO<sub>2</sub>, N<sub>2</sub>O, O<sub>3</sub>, HCN, H<sub>2</sub>S, O<sub>2</sub> |

### Generation I

| Codename | Purpose | Bands | Gases |
|----------|---------|-------|-------|
| [Legacy](#legacy) | Legacy file used in Lichtenberg et al. (2021)[^cite-lichtenberg2021] | [318](https://zenodo.org/records/15806343 "Legacy 318 on Zenodo") | H<sub>2</sub>O, CO<sub>2</sub>, O<sub>3</sub>, N<sub>2</sub>O, CO, CH<sub>4</sub>, O<sub>2</sub>, NO, SO<sub>2</sub>, NO<sub>2</sub>, NH<sub>3</sub>, HNO<sub>3</sub>, N<sub>2</sub>, H<sub>2</sub>, He, OCS |
| [Oak](#oak) | Water only (HITRAN), for benchmarking | [318](https://zenodo.org/records/15743843 "Oak 318 on Zenodo") | H<sub>2</sub>O |
| [Idwal](#idwal) | Superseded by Oak (older SOCRATES version) | 318 | H<sub>2</sub>O |
| [Balmora](#balmora) | Superseded by Oak (built on macOS) | 318 | H<sub>2</sub>O |
| [Triangle](#triangle) | Test file | 318 | H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub> |
| [Mallard](#mallard) | Common opacities from HITRAN | [318](https://zenodo.org/records/23190131 "Mallard 318 on Zenodo") | H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, CH<sub>4</sub>, O<sub>2</sub>, N<sub>2</sub>, He |
| [Reach](#reach) | As Mallard, with more opacities | [318](https://zenodo.org/records/23190144 "Reach 318 on Zenodo") | H<sub>2</sub>O, CO<sub>2</sub>, O<sub>3</sub>, N<sub>2</sub>O, CO, CH<sub>4</sub>, O<sub>2</sub>, NO, SO<sub>2</sub>, NO<sub>2</sub>, NH<sub>3</sub>, HNO<sub>3</sub>, N<sub>2</sub>, H<sub>2</sub>, He, OCS |
| [Vivec](#vivec) | As Reach, built on macOS | 318 | H<sub>2</sub>O, CO<sub>2</sub>, O<sub>3</sub>, N<sub>2</sub>O, CO, CH<sub>4</sub>, O<sub>2</sub>, NO, SO<sub>2</sub>, NO<sub>2</sub>, NH<sub>3</sub>, HNO<sub>3</sub>, N<sub>2</sub>, H<sub>2</sub>, He, OCS |

---

## Choosing a spectral file

The appropriate spectral file depends on the atmospheric composition being modelled and the required spectral resolution:

- For **benchmarking or comparison with observations**, use a high- or very-high-resolution configuration (256–4096 bands).
- For **debugging**, use a low resolution spectral file with 16 bands.
- For **water-dominated atmospheres**, Frostflow or Oak are appropriate depending on the required resolution and data source.
- For **mixed volatile atmospheres** (H<sub>2</sub>O, CO<sub>2</sub>, CH<sub>4</sub>, H<sub>2</sub>, N<sub>2</sub> and more), Honeyside is the most complete option.
- The Generation III files are organised by composition: **Snowline** for water, **Breezehome** for oxidised volatiles, **Cliffshade** for reduced volatiles, **Volenfell** for rock vapours, **Proudspire** for combined volatiles, **Skyborn** for hot Jupiters, and **Atmora** and **Sovngarde** for rock vapours with volatiles (a smaller and a larger set of gases). Each has 32, 64, 128, 256 and 2048 bands.

---

## Spectral file details

One subsection per codename. **k-term tolerance** is the maximum RMS error in transmission allowed when choosing the number of k-terms (`Ccorr_k` option `-t` for Generation III). **Maximum absorber path** (Generation III) is the largest absorber amount for which `Ccorr_k` fits the k-terms to the line-by-line transmission (options `-l` for line absorption and `-ct` for continua); the build script sets 10³ kg m⁻² by default and 10 kg m⁻² for SiO, TiO, VO, MgO, Na, K and Fe (see [Building spectral files](../Explanations/spectraltools_pipeline.md)). The abbreviations used for data sources are listed under [Abbreviations](#abbreviations). A "?" marks a value that is not known.

### Legacy

- **Bands**: 318
- **Zenodo records**: [318](https://zenodo.org/records/15806343 "Legacy 318 on Zenodo")
- **Absorbers**: H<sub>2</sub>O, CO<sub>2</sub>, O<sub>3</sub>, N<sub>2</sub>O, CO, CH<sub>4</sub>, O<sub>2</sub>, NO, SO<sub>2</sub>, NO<sub>2</sub>, NH<sub>3</sub>, HNO<sub>3</sub>, N<sub>2</sub>, H<sub>2</sub>, He, OCS
- **Continua**: CO<sub>2</sub>, CH<sub>4</sub>, O<sub>2</sub>, N<sub>2</sub>, H<sub>2</sub>, He
- **UV cross-sections**: No
- **Sources**: HITRAN
- **k-term tolerance**: 1.00E-02
- **SOCRATES version**: 2002
- **Date**: 2021
- **Platform**: Linux Intel
- **Creator**: Tim Lichtenberg
- **Notes**: Legacy spectral file used in Lichtenberg et al. (2021)[^cite-lichtenberg2021]

### Oak

- **Bands**: 318
- **Zenodo records**: [318](https://zenodo.org/records/15743843 "Oak 318 on Zenodo")
- **Absorbers**: H<sub>2</sub>O
- **Continua**: H<sub>2</sub>O
- **UV cross-sections**: No
- **Sources**: HITRAN
- **k-term tolerance**: 1.00E-02
- **SOCRATES version**: 2306
- **Date**: 2023-07-10
- **Platform**: Linux Intel
- **Creator**: Harrison Nicholls
- **Notes**: Water-only spectral file from HITRAN. To be used for benchmarking.

### Idwal

- **Bands**: 318
- **Zenodo records**: no Zenodo record found
- **Absorbers**: H<sub>2</sub>O
- **Continua**: H<sub>2</sub>O
- **UV cross-sections**: No
- **Sources**: HITRAN
- **k-term tolerance**: 1.00E-02
- **SOCRATES version**: 2211
- **Date**: 2023-07-11
- **Platform**: Linux Intel
- **Creator**: Harrison Nicholls
- **Notes**: Made redundant by Oak. They only differ by SOCRATES version.

### Balmora

- **Bands**: 318
- **Zenodo records**: no Zenodo record found
- **Absorbers**: H<sub>2</sub>O
- **Continua**: H<sub>2</sub>O
- **UV cross-sections**: No
- **Sources**: HITRAN
- **k-term tolerance**: 1.00E-02
- **SOCRATES version**: 2306
- **Date**: 2023-07-19
- **Platform**: Mac ARM
- **Creator**: Tim Lichtenberg
- **Notes**: Made redundant by Oak. They only differ by creation platform.

### Triangle

- **Bands**: 318
- **Zenodo records**: no Zenodo record found
- **Absorbers**: H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>
- **Continua**: H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>
- **UV cross-sections**: No
- **Sources**: HITRAN
- **k-term tolerance**: 1.00E-02
- **SOCRATES version**: 2306
- **Date**: 2023-07-11
- **Platform**: Linux Intel
- **Creator**: Harrison Nicholls
- **Notes**: Test

### Mallard

- **Bands**: 318
- **Zenodo records**: [318](https://zenodo.org/records/23190131 "Mallard 318 on Zenodo")
- **Absorbers**: H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, CH<sub>4</sub>, O<sub>2</sub>, N<sub>2</sub>, He
- **Continua**: H<sub>2</sub>O, CO<sub>2</sub>, CH<sub>4</sub>, O<sub>2</sub>, N<sub>2</sub>, H<sub>2</sub>, He
- **UV cross-sections**: No
- **Sources**: HITRAN
- **k-term tolerance**: 1.00E-02
- **SOCRATES version**: 2306
- **Date**: 2023-07-13
- **Platform**: Linux Intel
- **Creator**: Harrison Nicholls
- **Notes**: HITRAN file with useful opacities

### Reach

- **Bands**: 318
- **Zenodo records**: [318](https://zenodo.org/records/23190144 "Reach 318 on Zenodo")
- **Absorbers**: H<sub>2</sub>O, CO<sub>2</sub>, O<sub>3</sub>, N<sub>2</sub>O, CO, CH<sub>4</sub>, O<sub>2</sub>, NO, SO<sub>2</sub>, NO<sub>2</sub>, NH<sub>3</sub>, HNO<sub>3</sub>, N<sub>2</sub>, H<sub>2</sub>, He, OCS
- **Continua**: H<sub>2</sub>O, CO<sub>2</sub>, CH<sub>4</sub>, O<sub>2</sub>, N<sub>2</sub>, H<sub>2</sub>, He
- **UV cross-sections**: No
- **Sources**: HITRAN
- **k-term tolerance**: 1.00E-02
- **SOCRATES version**: 2306
- **Date**: 2023-07-19
- **Platform**: Linux Intel
- **Creator**: Harrison Nicholls
- **Notes**: Same as above but with more opacities

### Vivec

- **Bands**: 318
- **Zenodo records**: no Zenodo record found
- **Absorbers**: H<sub>2</sub>O, CO<sub>2</sub>, O<sub>3</sub>, N<sub>2</sub>O, CO, CH<sub>4</sub>, O<sub>2</sub>, NO, SO<sub>2</sub>, NO<sub>2</sub>, NH<sub>3</sub>, HNO<sub>3</sub>, N<sub>2</sub>, H<sub>2</sub>, He, OCS
- **Continua**: H<sub>2</sub>O, CO<sub>2</sub>, CH<sub>4</sub>, O<sub>2</sub>, N<sub>2</sub>, H<sub>2</sub>, He
- **UV cross-sections**: No
- **Sources**: HITRAN
- **k-term tolerance**: 1.00E-02
- **SOCRATES version**: 2306
- **Date**: 2023-07-25
- **Platform**: Mac Intel
- **Creator**: Tim Lichtenberg
- **Notes**: Same as above, but compiled on MacOS

### Kynesgrove

- **Bands**: 318
- **Zenodo records**: [318](https://zenodo.org/records/23190125 "Kynesgrove 318 on Zenodo")
- **Absorbers**: O<sub>2</sub>
- **Continua**: O<sub>2</sub>-O<sub>2</sub>
- **UV cross-sections**: No
- **Sources**: DACE
- **k-term tolerance**: 5.00E-04
- **SOCRATES version**: 2403
- **Date**: 2024-03-14
- **Platform**: Linux Intel
- **Creator**: Harrison Nicholls
- **Notes**: Created for validation of DACE xsec data against SOCRATES' own LbL calculations used in Mallard.

### Frostflow

- **Bands**:
    - 4096: Very high resolution. Intended for benchmarking.
    - 256: High resolution.
    - 48: Medium resolution.
    - 16: Low resolution. Intended for debugging.
- **Zenodo records**: [4096](https://zenodo.org/records/15799776 "Frostflow 4096 on Zenodo"), [256](https://zenodo.org/records/15799754 "Frostflow 256 on Zenodo"), [48](https://zenodo.org/records/15696415 "Frostflow 48 on Zenodo"), [16](https://zenodo.org/records/15799743 "Frostflow 16 on Zenodo")
- **Absorbers**: H<sub>2</sub>O
- **Continua**: H<sub>2</sub>O
- **UV cross-sections**: No
- **Sources**: DACE
- **k-term tolerance**: 5.00E-03
- **SOCRATES version**: 2403
- **Date**: 2024-03-20
- **Platform**: Linux Intel
- **Creator**: Harrison Nicholls

### Dayspring

- **Bands**:
    - 4096: Very high resolution. Intended for benchmarking.
    - 256: High resolution.
    - 48: Medium resolution.
    - 16: Low resolution. Intended for debugging.
- **Zenodo records**: [4096](https://zenodo.org/records/15799495 "Dayspring 4096 on Zenodo"), [256](https://zenodo.org/records/15799474 "Dayspring 256 on Zenodo"), [48](https://zenodo.org/records/15721749 "Dayspring 48 on Zenodo"), [16](https://zenodo.org/records/15799318 "Dayspring 16 on Zenodo")
- **Absorbers**: H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, CH<sub>4</sub>, N<sub>2</sub>
- **Continua**: H<sub>2</sub>O-H<sub>2</sub>O, H<sub>2</sub>-CH<sub>4</sub>, H<sub>2</sub>-H<sub>2</sub>, N<sub>2</sub>-H<sub>2</sub>, N<sub>2</sub>-N<sub>2</sub>, N<sub>2</sub>-H<sub>2</sub>O, CO<sub>2</sub>-CO<sub>2</sub>, CO<sub>2</sub>-H<sub>2</sub>, CO<sub>2</sub>-CH<sub>4</sub>
- **UV cross-sections**: No
- **Sources**: DACE
- **k-term tolerance**: 1.00E-02
- **SOCRATES version**: 2403
- **Date**: 2024-04-30
- **Platform**: Linux Intel
- **Creator**: Harrison Nicholls

### Honeyside

- **Bands**:
    - 4096: Very high resolution. Intended for benchmarking.
    - 256: High resolution.
    - 48: Medium resolution.
    - 16: Low resolution. Intended for debugging.
- **Zenodo records**: [4096](https://zenodo.org/records/15696457 "Honeyside 4096 on Zenodo"), [256](https://zenodo.org/records/15799731 "Honeyside 256 on Zenodo"), [48](https://zenodo.org/records/15799652 "Honeyside 48 on Zenodo"), [16](https://zenodo.org/records/15799607 "Honeyside 16 on Zenodo")
- **Absorbers**: H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, CH<sub>4</sub>, N<sub>2</sub>, NH<sub>3</sub>, SO<sub>2</sub>, N<sub>2</sub>O, O<sub>3</sub>, HCN, H<sub>2</sub>S
- **Continua**: H<sub>2</sub>O-H<sub>2</sub>O, H<sub>2</sub>-CH<sub>4</sub>, H<sub>2</sub>-H<sub>2</sub>, H<sub>2</sub>-N<sub>2</sub>, N<sub>2</sub>-N<sub>2</sub>, N<sub>2</sub>-H<sub>2</sub>O, CO<sub>2</sub>-CO<sub>2</sub>, CO<sub>2</sub>-H<sub>2</sub>, CO<sub>2</sub>-CH<sub>4</sub>
- **UV cross-sections**: No
- **Sources**: DACE
- **k-term tolerance**: 1.00E-02
- **SOCRATES version**: 2403
- **Date**: 2024-07-07
- **Platform**: Linux Intel
- **Creator**: Harrison Nicholls

### Winterfell

- **Bands**:
    - 4096: Honeyside but with UV included for some molecules. Very high-resolution.
    - 256: High resolution.
    - 48: Medium resolution.
    - 16: Low-resolution.
- **Zenodo records**: [4096](https://zenodo.org/records/18402082 "Winterfell 4096 on Zenodo"), [256](https://zenodo.org/records/18402159 "Winterfell 256 on Zenodo"), [48](https://zenodo.org/records/18402184 "Winterfell 48 on Zenodo"), [16](https://zenodo.org/records/18402217 "Winterfell 16 on Zenodo")
- **Absorbers**: H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, CH<sub>4</sub>, N<sub>2</sub>, NH<sub>3</sub>, SO<sub>2</sub>, N<sub>2</sub>O, O<sub>3</sub>, HCN, H<sub>2</sub>S, O<sub>2</sub>
- **Continua**: H<sub>2</sub>O-H<sub>2</sub>O, H<sub>2</sub>-CH<sub>4</sub>, H<sub>2</sub>-H<sub>2</sub>, H<sub>2</sub>-N<sub>2</sub>, N<sub>2</sub>-N<sub>2</sub>, N<sub>2</sub>-H<sub>2</sub>O, CO<sub>2</sub>-CO<sub>2</sub>, CO<sub>2</sub>-H<sub>2</sub>, CO<sub>2</sub>-CH<sub>4</sub>
- **UV cross-sections**: CO<sub>2</sub>, H<sub>2</sub>O, H<sub>2</sub>S, N<sub>2</sub>, N<sub>2</sub>O, NH<sub>3</sub>, O<sub>3</sub>, SO<sub>2</sub> (see [UV cross-sections](#uv-cross-sections))
- **Sources**: DACE, MPI
- **k-term tolerance**: ?
- **SOCRATES version**: 2407.2
- **Date**: 2026-01-12
- **Platform**: Linux Intel
- **Creator**: Bruna Fena

### Dragonstone

- **Bands**:
    - 4096: Same as Lighthouse but no O<sub>2</sub> included. Very high-resolution.
    - 256: High resolution.
    - 48: Medium resolution.
    - 16: Low-resolution.
- **Zenodo records**: [4096](https://zenodo.org/records/18922546 "Dragonstone 4096 on Zenodo"), [256](https://zenodo.org/records/18910878 "Dragonstone 256 on Zenodo"), [48](https://zenodo.org/records/18922528 "Dragonstone 48 on Zenodo"), [16](https://zenodo.org/records/18922335 "Dragonstone 16 on Zenodo")
- **Absorbers**: H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, CH<sub>4</sub>, N<sub>2</sub>, NH<sub>3</sub>, SO<sub>2</sub>, N<sub>2</sub>O, O<sub>3</sub>, HCN, H<sub>2</sub>S
- **Continua**: H<sub>2</sub>O-H<sub>2</sub>O, H<sub>2</sub>-CH<sub>4</sub>, H<sub>2</sub>-H<sub>2</sub>, H<sub>2</sub>-N<sub>2</sub>, N<sub>2</sub>-N<sub>2</sub>, N<sub>2</sub>-H<sub>2</sub>O, CO<sub>2</sub>-CO<sub>2</sub>, CO<sub>2</sub>-H<sub>2</sub>, CO<sub>2</sub>-CH<sub>4</sub>
- **UV cross-sections**: CO<sub>2</sub>, H<sub>2</sub>O, H<sub>2</sub>S, N<sub>2</sub>, N<sub>2</sub>O, NH<sub>3</sub>, O<sub>3</sub>, SO<sub>2</sub> (see [UV cross-sections](#uv-cross-sections))
- **Sources**: DACE, MPI
- **k-term tolerance**: ?
- **SOCRATES version**: 2407.2
- **Date**: 2026-01-12
- **Platform**: Linux Intel
- **Creator**: Bruna Fena

### Sunspear

- **Bands**:
    - 4096: To simulate Ranjan & Sasselov (2016)[^cite-ranjan2016], only CO<sub>2</sub>, SO<sub>2</sub> and H<sub>2</sub>S have UV values. Very high-resolution.
    - 256: High resolution.
    - 48: Medium resolution.
    - 16: Low-resolution.
- **Zenodo records**: no Zenodo record found
- **Absorbers**: H<sub>2</sub>O, H<sub>2</sub>, CO<sub>2</sub>, CO, CH<sub>4</sub>, N<sub>2</sub>, NH<sub>3</sub>, SO<sub>2</sub>, N<sub>2</sub>O, O<sub>3</sub>, HCN, H<sub>2</sub>S, O<sub>2</sub>
- **Continua**: H<sub>2</sub>O-H<sub>2</sub>O, H<sub>2</sub>-CH<sub>4</sub>, H<sub>2</sub>-H<sub>2</sub>, H<sub>2</sub>-N<sub>2</sub>, N<sub>2</sub>-N<sub>2</sub>, N<sub>2</sub>-H<sub>2</sub>O, CO<sub>2</sub>-CO<sub>2</sub>, CO<sub>2</sub>-H<sub>2</sub>, CO<sub>2</sub>-CH<sub>4</sub>
- **UV cross-sections**: CO<sub>2</sub>, SO<sub>2</sub>, H<sub>2</sub>S (see [UV cross-sections](#uv-cross-sections))
- **Sources**: DACE, MPI
- **k-term tolerance**: ?
- **SOCRATES version**: 2407.2
- **Date**: 2026-01-12
- **Platform**: Linux Intel
- **Creator**: Bruna Fena

### Snowline

Water. Made with `spectraltools`; see [Building spectral files](../Explanations/spectraltools_pipeline.md).

- **Bands**:
    - 2048: Very high resolution. Intended for benchmarking.
    - 256: High resolution.
    - 128: Medium resolution.
    - 64: Low resolution.
    - 32: Low resolution.
- **Zenodo records**: [2048](https://zenodo.org/records/23806236 "Snowline 2048 on Zenodo"), [256](https://zenodo.org/records/23806212 "Snowline 256 on Zenodo"), [128](https://zenodo.org/records/23806166 "Snowline 128 on Zenodo"), [64](https://zenodo.org/records/23806186 "Snowline 64 on Zenodo"), [32](https://zenodo.org/records/23806138 "Snowline 32 on Zenodo")
- **Absorbers**: H<sub>2</sub>O
- **Continua**: H<sub>2</sub>O-H<sub>2</sub>O
- **UV cross-sections**: No
- **Sources**: EXOMOL, ExoCross, MT_CKD
- **k-term tolerance**: 5.00E-03
- **Maximum absorber path**: 10³ kg m⁻² (H<sub>2</sub>O); 10³ kg² m⁻⁵ for the continuum
- **SOCRATES version**: 2607.3
- **Date**: 2026-10-29
- **Platform**: Linux
- **Creator**: Harrison Nicholls
- Also contains water droplet scattering data (block 10).
- **References**: line list Polyansky et al. (2018)[^cite-polyansky2018]; MT_CKD Mlawer et al. (2012)[^cite-mlawer2012], Mlawer et al. (2023)[^cite-mlawer2023]. Also cite the ExoMol database references (Tennyson et al. 2024[^cite-tennyson2024]) and the ExoCross and PyExoCross references (Yurchenko et al. 2018[^cite-yurchenko2018]; Zhang et al. 2024[^cite-zhang2024]). Details and links are in [Opacity data and references](#opacity-data-and-references).

### Breezehome

Oxidised volatiles. Made with `spectraltools`; see [Building spectral files](../Explanations/spectraltools_pipeline.md).

- **Bands**:
    - 2048: Very high resolution. Intended for benchmarking.
    - 256: High resolution.
    - 128: Medium resolution.
    - 64: Low resolution.
    - 32: Low resolution.
- **Zenodo records**: [2048](https://zenodo.org/records/23808117 "Breezehome 2048 on Zenodo"), [256](https://zenodo.org/records/23808153 "Breezehome 256 on Zenodo"), [128](https://zenodo.org/records/23808184 "Breezehome 128 on Zenodo"), [64](https://zenodo.org/records/23808200 "Breezehome 64 on Zenodo"), [32](https://zenodo.org/records/23808218 "Breezehome 32 on Zenodo")
- **Absorbers**: H<sub>2</sub>O, CO<sub>2</sub>, CO, O<sub>2</sub>, SO<sub>2</sub>, OCS, S<sub>2</sub>
- **Continua**: H<sub>2</sub>O-H<sub>2</sub>O, O<sub>2</sub>-CO<sub>2</sub>, O<sub>2</sub>-O<sub>2</sub>, CO<sub>2</sub>-CO<sub>2</sub>, CO<sub>2</sub>-H<sub>2</sub>O
- **UV cross-sections**: No
- **Sources**: EXOMOL, ExoCross, HITRAN CIA, MT_CKD
- **k-term tolerance**: 5.00E-03
- **Maximum absorber path**: 10³ kg m⁻² for every gas; 10³ kg² m⁻⁵ for the continua
- **SOCRATES version**: 2607.4
- **Date**: 2026-10-29
- **Platform**: Linux
- **Creator**: Harrison Nicholls
- Also contains water droplet scattering data (block 10).
- **References**: line lists Polyansky et al. (2018)[^cite-polyansky2018], Yurchenko et al. (2026)[^cite-yurchenko2026], Tao et al. (2026)[^cite-tao2026], Somogyi et al. (2026)[^cite-somogyi2026], Underwood et al. (2016)[^cite-underwood2016], Tóbiás et al. (2018)[^cite-tobias2018], Owens et al. (2024)[^cite-owens2024], Gomez et al. (2024)[^cite-gomez2024]; the CIA references for O<sub>2</sub>-CO<sub>2</sub>, O<sub>2</sub>-O<sub>2</sub>, CO<sub>2</sub>-CO<sub>2</sub> and CO<sub>2</sub>-H<sub>2</sub>O; MT_CKD Mlawer et al. (2012)[^cite-mlawer2012], Mlawer et al. (2023)[^cite-mlawer2023]. Also cite the ExoMol database references (Tennyson et al. 2024[^cite-tennyson2024]), the ExoCross and PyExoCross references (Yurchenko et al. 2018[^cite-yurchenko2018]; Zhang et al. 2024[^cite-zhang2024]) and the three HITRAN CIA overview papers. Details and links are in [Opacity data and references](#opacity-data-and-references).

### Cliffshade

Reduced volatiles. Made with `spectraltools`; see [Building spectral files](../Explanations/spectraltools_pipeline.md).

- **Bands**:
    - 2048: Very high resolution. Intended for benchmarking.
    - 256: High resolution.
    - 128: Medium resolution.
    - 64: Low resolution.
    - 32: Low resolution.
- **Zenodo records**: [2048](https://zenodo.org/records/23836979 "Cliffshade 2048 on Zenodo"), [256](https://zenodo.org/records/23837359 "Cliffshade 256 on Zenodo"), [128](https://zenodo.org/records/23837412 "Cliffshade 128 on Zenodo"), [64](https://zenodo.org/records/23836953 "Cliffshade 64 on Zenodo"), [32](https://zenodo.org/records/23836927 "Cliffshade 32 on Zenodo")
- **Absorbers**: H<sub>2</sub>, CO, CH<sub>4</sub>, S<sub>2</sub>, H<sub>2</sub>S, N<sub>2</sub>, NH<sub>3</sub>
- **Continua**: H<sub>2</sub>-CH<sub>4</sub>, H<sub>2</sub>-H<sub>2</sub>, N<sub>2</sub>-H<sub>2</sub>, N<sub>2</sub>-N<sub>2</sub>, N<sub>2</sub>-CH<sub>4</sub>, CH<sub>4</sub>-CH<sub>4</sub>
- **UV cross-sections**: No
- **Sources**: EXOMOL, HITEMP, ExoCross, DACE, HITRAN CIA
- **k-term tolerance**: 5.00E-03
- **Maximum absorber path**: 10³ kg m⁻² for every gas; 10³ kg² m⁻⁵ for the continua
- **SOCRATES version**: 2607.4
- **Date**: 2026-10-30
- **Platform**: Linux
- **Creator**: Harrison Nicholls
- **References**: line lists Roueff et al. (2019a)[^cite-roueff2019a] (paper) and Roueff et al. (2019b)[^cite-roueff2019b] (data set), Tao et al. (2026)[^cite-tao2026], Hargreaves et al. (2020)[^cite-hargreaves2020], Gomez et al. (2024)[^cite-gomez2024], Azzam et al. (2016)[^cite-azzam2016], Chubb et al. (2018)[^cite-chubb2018], Western et al. (2018)[^cite-western2018], Western (2017)[^cite-western2017], Shemansky (1969)[^cite-shemansky1969], Jans (2024)[^cite-jans2024], NH<sub>3</sub> (Coles et al. 2019[^cite-coles2019]; Al Derzi et al. 2015[^cite-alderzi2015]); DACE (Grimm & Heng 2015[^cite-grimm2015], Grimm et al. 2021[^cite-grimm2021], HELIOS-K); HITEMP (Rothman et al. 2010[^cite-rothman2010]); the CIA references for H<sub>2</sub>-CH<sub>4</sub>, H<sub>2</sub>-H<sub>2</sub>, N<sub>2</sub>-H<sub>2</sub>, N<sub>2</sub>-N<sub>2</sub>, N<sub>2</sub>-CH<sub>4</sub> and CH<sub>4</sub>-CH<sub>4</sub>. Also cite the ExoMol database references (Tennyson et al. 2024[^cite-tennyson2024]), the ExoCross and PyExoCross references (Yurchenko et al. 2018[^cite-yurchenko2018]; Zhang et al. 2024[^cite-zhang2024]) and the three HITRAN CIA overview papers. Details and links are in [Opacity data and references](#opacity-data-and-references).

### Volenfell

Rock vapours. Made with `spectraltools`; see [Building spectral files](../Explanations/spectraltools_pipeline.md).

- **Bands**:
    - 2048: Very high resolution. Intended for benchmarking.
    - 256: High resolution.
    - 128: Medium resolution.
    - 64: Low resolution.
    - 32: Low resolution.
- **Zenodo records**: [2048](https://zenodo.org/records/23808275 "Volenfell 2048 on Zenodo"), [256](https://zenodo.org/records/23808259 "Volenfell 256 on Zenodo"), [128](https://zenodo.org/records/23808253 "Volenfell 128 on Zenodo"), [64](https://zenodo.org/records/23808244 "Volenfell 64 on Zenodo"), [32](https://zenodo.org/records/23808230 "Volenfell 32 on Zenodo")
- **Absorbers**: CO, O<sub>2</sub>, SiO, TiO, MgO, Na, K, Fe
- **Continua**: O<sub>2</sub>-O<sub>2</sub>
- **UV cross-sections**: No
- **Sources**: EXOMOL, ExoAtom, ExoCross, HITRAN CIA
- **k-term tolerance**: 5.00E-03
- **Maximum absorber path**: 10³ kg m⁻² for CO and O<sub>2</sub>, 10 kg m⁻² for SiO, TiO, MgO, Na, K and Fe; 10³ kg² m⁻⁵ for the continuum
- **SOCRATES version**: 2607.4
- **Date**: 2026-10-29
- **Platform**: Linux
- **Creator**: Harrison Nicholls
- **References**: line lists Tao et al. (2026)[^cite-tao2026], Somogyi et al. (2026)[^cite-somogyi2026], Yurchenko et al. (2022)[^cite-yurchenko2022], McKemmish et al. (2019)[^cite-mckemmish2019], McKemmish et al. (2024)[^cite-mckemmish2024], Li et al. (2019)[^cite-li2019], Kramida et al. (2024)[^cite-kramida2024]; ExoAtom (Ni et al. 2026[^cite-ni2026]); the CIA references for O<sub>2</sub>-O<sub>2</sub>. Also cite the ExoMol database references (Tennyson et al. 2024[^cite-tennyson2024]), the ExoCross and PyExoCross references (Yurchenko et al. 2018[^cite-yurchenko2018]; Zhang et al. 2024[^cite-zhang2024]) and the three HITRAN CIA overview papers. Details and links are in [Opacity data and references](#opacity-data-and-references).

### Proudspire

Combined volatiles. Made with `spectraltools`; see [Building spectral files](../Explanations/spectraltools_pipeline.md).

- **Bands**: 2048, 256, 128, 64, 32
- **Zenodo records**: [2048](https://zenodo.org/records/23838267 "Proudspire 2048 on Zenodo"), [256](https://zenodo.org/records/23838213 "Proudspire 256 on Zenodo"), [128](https://zenodo.org/records/23838187 "Proudspire 128 on Zenodo"), [64](https://zenodo.org/records/23838157 "Proudspire 64 on Zenodo"), [32](https://zenodo.org/records/23837929 "Proudspire 32 on Zenodo")
- **Gases (line list)**: H<sub>2</sub>O (POKAZATEL), H<sub>2</sub> (RACPPK), CO<sub>2</sub> (Dozen), CO (4thplus), O<sub>2</sub> (SWYT), O<sub>3</sub> (HITRAN2024), CH<sub>4</sub> (HITEMP2020), SO<sub>2</sub> (ExoAmes), OCS (OYT8), S<sub>2</sub> (Gomez), H<sub>2</sub>S (AYT2), N<sub>2</sub> (WCCRMT), NH<sub>3</sub> (CoYuTe), HCN (Harris)

### Skyborn

Hot Jupiters. Made with `spectraltools`; see [Building spectral files](../Explanations/spectraltools_pipeline.md).

- **Bands**: 2048, 256, 128, 64, 32
- **Zenodo records**: [2048](https://zenodo.org/records/23838562 "Skyborn 2048 on Zenodo"), [256](https://zenodo.org/records/23838507 "Skyborn 256 on Zenodo"), [128](https://zenodo.org/records/23838482 "Skyborn 128 on Zenodo"), [64](https://zenodo.org/records/23838469 "Skyborn 64 on Zenodo"), [32](https://zenodo.org/records/23838451 "Skyborn 32 on Zenodo")
- **Gases (line list)**: H<sub>2</sub>O (POKAZATEL), H<sub>2</sub> (RACPPK), CO<sub>2</sub> (Dozen), CO (4thplus), SiO (SiOUVenIR), TiO (Toto), VO (VOMYT), MgO (LiTY), Na (NIST), K (NIST), Fe (NIST)

### Atmora

Rock vapours and volatiles (smaller set). Made with `spectraltools`; see [Building spectral files](../Explanations/spectraltools_pipeline.md).

- **Bands**: 2048, 256, 128, 64, 32
- **Zenodo records**: [2048](https://zenodo.org/records/23837640 "Atmora 2048 on Zenodo"), [256](https://zenodo.org/records/23837583 "Atmora 256 on Zenodo"), [128](https://zenodo.org/records/23837548 "Atmora 128 on Zenodo"), [64](https://zenodo.org/records/23837520 "Atmora 64 on Zenodo"), [32](https://zenodo.org/records/23837505 "Atmora 32 on Zenodo")
- **Gases (line list)**: H<sub>2</sub>O (POKAZATEL), H<sub>2</sub> (RACPPK), CO<sub>2</sub> (Dozen), CO (4thplus), O<sub>2</sub> (SWYT), CH<sub>4</sub> (HITEMP2020), SO<sub>2</sub> (ExoAmes), S<sub>2</sub> (Gomez), H<sub>2</sub>S (AYT2), NH<sub>3</sub> (CoYuTe), SiO (SiOUVenIR), TiO (Toto), Na (NIST), K (NIST)

### Sovngarde

Rock vapours and volatiles (larger set). Made with `spectraltools`; see [Building spectral files](../Explanations/spectraltools_pipeline.md).

- **Bands**: 2048, 256, 128, 64, 32
- **Zenodo records**: [2048](https://zenodo.org/records/23839054 "Sovngarde 2048 on Zenodo"), [256](https://zenodo.org/records/23838984 "Sovngarde 256 on Zenodo"), [128](https://zenodo.org/records/23838924 "Sovngarde 128 on Zenodo"), [64](https://zenodo.org/records/23838886 "Sovngarde 64 on Zenodo"), [32](https://zenodo.org/records/23838860 "Sovngarde 32 on Zenodo")
- **Gases (line list)**: H<sub>2</sub>O (POKAZATEL), H<sub>2</sub> (RACPPK), CO<sub>2</sub> (Dozen), CO (4thplus), O<sub>2</sub> (SWYT), O<sub>3</sub> (HITRAN2024), CH<sub>4</sub> (HITEMP2020), SO<sub>2</sub> (ExoAmes), OCS (OYT8), S<sub>2</sub> (Gomez), H<sub>2</sub>S (AYT2), N<sub>2</sub> (WCCRMT), NH<sub>3</sub> (CoYuTe), HCN (Harris), SiO (SiOUVenIR), TiO (Toto), MgO (LiTY), Na (NIST), K (NIST), Fe (NIST)

The line list for each gas is the same as in the [line opacity table](#line-opacities).

---

## Opacity data and references

This section lists the data used by the Generation III files, and the references to cite for them; each family's own list is in its subsection above. All references below are in the BibTeX file [proteus_spectral_file_references.bib](proteus_spectral_file_references.bib). They were taken from each data provider's recommended citation and checked against the Crossref or DataCite record (or against the provider's page where there is no DOI).

### Line opacities

PyExoCross cross-sections were computed from the line list with the line-wing cut-off given. DACE cross-sections were downloaded from DACE, which computes them with HELIOS-K; their cut-off is set by DACE and has not been checked.

| Species | Line list | Database and cross-sections | References |
|---------|-----------|-----------------------------|------------|
| H<sub>2</sub>O | POKAZATEL | ExoMol; PyExoCross, cut-off 25 cm⁻¹ | Polyansky et al. (2018)[^cite-polyansky2018] |
| H<sub>2</sub> | RACPPK | ExoMol; PyExoCross, cut-off 100 cm⁻¹ | Roueff et al. (2019a)[^cite-roueff2019a]; data set VizieR J/A+A/630/A58 (Roueff et al. 2019b[^cite-roueff2019b]) |
| CO<sub>2</sub> | Dozen | ExoMol; PyExoCross, cut-off 40 cm⁻¹ | Yurchenko et al. (2026)[^cite-yurchenko2026] |
| CO | 4thplus | ExoMol; PyExoCross, cut-off 40 cm⁻¹ | Tao et al. (2026)[^cite-tao2026] |
| O<sub>2</sub> | SWYT | ExoMol; PyExoCross, cut-off 40 cm⁻¹ | Somogyi et al. (2026)[^cite-somogyi2026] |
| SO<sub>2</sub> | ExoAmes | ExoMol; PyExoCross, cut-off 40 cm⁻¹ | Underwood et al. (2016)[^cite-underwood2016]; Tóbiás et al. (2018)[^cite-tobias2018] |
| OCS | OYT8 | ExoMol; PyExoCross, cut-off 40 cm⁻¹ | Owens et al. (2024)[^cite-owens2024]. ExoMol also lists a second paper, marked as submitted; it is not included here. |
| S<sub>2</sub> | Gomez | HITRAN-format line list hosted by ExoMol; PyExoCross, cut-off 40 cm⁻¹ | Gomez et al. (2024)[^cite-gomez2024] |
| H<sub>2</sub>S | AYT2 | ExoMol; PyExoCross, cut-off 40 cm⁻¹ | Azzam et al. (2016)[^cite-azzam2016]; Chubb et al. (2018)[^cite-chubb2018] |
| N<sub>2</sub> | WCCRMT | ExoMol; PyExoCross, cut-off 40 cm⁻¹ | Western et al. (2018)[^cite-western2018]; Western (2017)[^cite-western2017]; Shemansky (1969)[^cite-shemansky1969]; Jans (2024)[^cite-jans2024] |
| CH<sub>4</sub> | HITEMP2020 | HITEMP; cross-sections from DACE | Hargreaves et al. (2020)[^cite-hargreaves2020] |
| NH<sub>3</sub> | CoYuTe | ExoMol; cross-sections from DACE | (Coles et al. 2019[^cite-coles2019]; Al Derzi et al. 2015[^cite-alderzi2015]) |
| SiO | SiOUVenIR | ExoMol; PyExoCross, cut-off 40 cm⁻¹ | Yurchenko et al. (2022)[^cite-yurchenko2022] |
| TiO | Toto | ExoMol; PyExoCross, cut-off 40 cm⁻¹ | McKemmish et al. (2019)[^cite-mckemmish2019]; McKemmish et al. (2024)[^cite-mckemmish2024] |
| MgO | LiTY | ExoMol; PyExoCross, cut-off 40 cm⁻¹ | Li et al. (2019)[^cite-li2019] |
| Na, K, Fe | NIST (ExoAtom data set version 20240901) | ExoAtom; PyExoCross, cut-off 100 cm⁻¹ | Kramida et al. (2024)[^cite-kramida2024], NIST ASD; Ni et al. (2026)[^cite-ni2026] |
| O<sub>3</sub> | HITRAN2024 | HITRAN; PyExoCross, cut-off 40 cm⁻¹ | Gordon et al. (2026)[^cite-gordon2026] |
| HCN | Harris | ExoMol; PyExoCross, cut-off 40 cm⁻¹ | Harris et al. (2006)[^cite-harris2006]; Barber et al. (2014)[^cite-barber2014] |
| VO | VOMYT | ExoMol; cross-sections from DACE | McKemmish et al. (2016)[^cite-mckemmish2016] |

### Continua

HITRAN CIA files are from the HITRAN `main` folder, except CH<sub>4</sub>-CH<sub>4</sub> and CH<sub>4</sub>-Ar, which are only in the `alternate` folder. The HITRAN CIA overview papers should be cited alongside the original sources: Terragni et al. (2025b)[^cite-terragni2025b] (the reference that the HITRAN CIA page gives), Karman et al. (2019)[^cite-karman2019] and Richard et al. (2012)[^cite-richard2012].

| Pair | Data | Original references |
|------|------|---------------------|
| H<sub>2</sub>O-H<sub>2</sub>O | MT_CKD 4.3 self-continuum (`absco-ref_wv-mt-ckd4p3.nc`) | Mlawer et al. (2012)[^cite-mlawer2012]; Mlawer et al. (2023)[^cite-mlawer2023] |
| H<sub>2</sub>-CH<sub>4</sub> | `H2-CH4_norm_2011.cia` | Borysow & Frommhold (1986b)[^cite-borysow1986b], ApJ 304 |
| H<sub>2</sub>-H<sub>2</sub> | `H2-H2_2011.cia` | Abel et al. (2011)[^cite-abel2011] |
| N<sub>2</sub>-H<sub>2</sub> | `N2-H2_2024.cia` | Borysow & Frommhold (1986a)[^cite-borysow1986a], ApJ 303; Wei et al. (2024)[^cite-wei2024] |
| N<sub>2</sub>-N<sub>2</sub> | `N2-N2_2021.cia` | Chistikov et al. (2019)[^cite-chistikov2019]; Baranov et al. (2005)[^cite-baranov2005]; Lafferty et al. (1996)[^cite-lafferty1996]; Hartmann et al. (2017)[^cite-hartmann2017] |
| N<sub>2</sub>-CH<sub>4</sub> | `N2-CH4_2024.cia` | Finenko et al. (2022)[^cite-finenko2022] |
| O<sub>2</sub>-CO<sub>2</sub> | `O2-CO2_2024.cia` | Banerjee et al. (2019)[^cite-banerjee2019]; Vangvichith et al. (2009)[^cite-vangvichith2009] |
| O<sub>2</sub>-O<sub>2</sub> | `O2-O2_2024.cia` | Baranov et al. (2005)[^cite-baranov2005]; Mondelain et al. (2019)[^cite-mondelain2019]; Kassi et al. (2021)[^cite-kassi2021]; Adkins et al. (2023)[^cite-adkins2023]; Karman et al. (2018)[^cite-karman2018]; Spiering & van der Zande (2012)[^cite-spiering2012]; Tran et al. (2006)[^cite-tran2006]; Spiering et al. (2011)[^cite-spiering2011]; Thalman & Volkamer (2013)[^cite-thalman2013]; Finkenzeller & Volkamer (2022)[^cite-finkenzeller2022] |
| CO<sub>2</sub>-CO<sub>2</sub> | `CO2-CO2_2024.cia` | Gruszka & Borysow (1997)[^cite-gruszka1997]; Baranov et al. (2004)[^cite-baranov2004]; Terragni et al. (2025a)[^cite-terragni2025a]; Baranov et al. (2003)[^cite-baranov2003]; Tran et al. (2024)[^cite-tran2024]; Baranov (2018)[^cite-baranov2018] |
| CO<sub>2</sub>-H<sub>2</sub>O | `CO2-H2O_2024.cia` | Fleurbaey et al. (2022)[^cite-fleurbaey2022] |
| CH<sub>4</sub>-CH<sub>4</sub> | `CH4-CH4_2011.cia` (alternate folder) | Borysow & Frommhold (1987)[^cite-borysow1987] |
| N<sub>2</sub>-H<sub>2</sub>O | `N2-H2O_2018.cia` | Hartmann et al. (2018)[^cite-hartmann2018] |
| O<sub>2</sub>-N<sub>2</sub> | `O2-N2_2024.cia` | Thibault et al. (1997)[^cite-thibault1997]; Orlando et al. (1991)[^cite-orlando1991]; Menoux et al. (1993)[^cite-menoux1993]; Baranov et al. (2005)[^cite-baranov2005]; Lafferty et al. (1996)[^cite-lafferty1996]; Mondelain et al. (2019)[^cite-mondelain2019]; Kassi et al. (2021)[^cite-kassi2021]; Adkins et al. (2023)[^cite-adkins2023]; Tran et al. (2006)[^cite-tran2006] |
| CO<sub>2</sub>-H<sub>2</sub> | `CO2-H2_2024.cia` | Turbet et al. (2020)[^cite-turbet2020] |
| CO<sub>2</sub>-CH<sub>4</sub> | `CO2-CH4_2024.cia` | Fakhardji et al. (2022)[^cite-fakhardji2022] |

### General references

- **ExoMol database**: Tennyson et al. (2024)[^cite-tennyson2024] (most recent release) and Tennyson et al. (2016)[^cite-tennyson2016]; optionally the data-format update Corey et al. (2026)[^cite-corey2026]. ExoMol asks users to cite the line list papers as well.
- **ExoCross and PyExoCross**: Yurchenko et al. (2018)[^cite-yurchenko2018] (ExoCross); Zhang et al. (2024)[^cite-zhang2024] (PyExoCross).
- **ExoAtom**: Ni et al. (2026)[^cite-ni2026].
- **DACE and HELIOS-K**: Grimm & Heng (2015)[^cite-grimm2015]; Grimm et al. (2021)[^cite-grimm2021], which describes the database; the [HELIOS-K repository](https://github.com/exoclime/HELIOS-K).
- **HITRAN2024**: Gordon et al. (2026)[^cite-gordon2026].
- **HITEMP**: Rothman et al. (2010)[^cite-rothman2010]; for CH<sub>4</sub>, also Hargreaves et al. (2020)[^cite-hargreaves2020].
- **NIST Atomic Spectra Database**: Kramida et al. (2024)[^cite-kramida2024] (version 5.12; add the access date).
- **MT_CKD**: Mlawer et al. (2012)[^cite-mlawer2012] and Mlawer et al. (2023)[^cite-mlawer2023]; AER and HITRAN also list Mlawer et al. (2019)[^cite-mlawer2019], and AER lists Delamere et al. (2010)[^cite-delamere2010], Payne et al. (2011)[^cite-payne2011] and the [MT_CKD_H2O software](https://github.com/AER-RC/MT_CKD_H2O).

### Additional references for Proudspire, Skyborn, Atmora and Sovngarde

Proudspire, Skyborn, Atmora and Sovngarde also need: Gordon et al. (2026)[^cite-gordon2026] (O<sub>3</sub>; Proudspire, Sovngarde), Harris et al. (2006)[^cite-harris2006] and Barber et al. (2014)[^cite-barber2014] (HCN; Proudspire, Sovngarde), McKemmish et al. (2016)[^cite-mckemmish2016] (VO; Skyborn), and the CIA references for N<sub>2</sub>-H<sub>2</sub>O, O<sub>2</sub>-N<sub>2</sub>, CO<sub>2</sub>-H<sub>2</sub> and CO<sub>2</sub>-CH<sub>4</sub> where both gases of a pair are present.

### Caveats

- **CO<sub>2</sub>-H<sub>2</sub>O**: the HITRAN data cover only 296 K and 5700–6300 cm⁻¹. They are used at all temperatures.
- **N<sub>2</sub>-H<sub>2</sub>O**: the HITRAN data cover 250–350 K.
- **CH<sub>4</sub>-CH<sub>4</sub> and CH<sub>4</sub>-Ar** come from HITRAN's `alternate` folder, which the HITRAN CIA readme describes as holding either alternative data or data "not generally recommended due to large uncertainties". CH<sub>4</sub>-Ar is not applied in any file here, since none contains Ar.
- **DACE coverage**: the DACE data stop at 2500 K for CH<sub>4</sub> (HITEMP2020), 1900 K for NH<sub>3</sub> (CoYuTe) and 2900 K or 4500 K for VO (VOMYT versions 1.0 and 2.0), and at 10³ bar. The files' grid reaches 5000 K and 10⁴ bar, so at the missing points these gases use the nearest available point. The DACE line-list versions used are not recorded in the build logs.
- **NIST ASD version**: the ExoAtom NIST data set is dated 20240901, before ASD version 5.12 was released, so the data may come from an earlier ASD version. The BibTeX entry follows NIST's current (version 5.12) citation form.
- **MT_CKD** is defined for line absorption cut at 25 cm⁻¹ with the Lorentzian "pedestal" removed. The H<sub>2</sub>O cross-sections use a 25 cm⁻¹ cut-off; whether the pedestal was removed has not been checked.
- **Original sources**: HITRAN (for O<sub>3</sub>) and HITEMP (for CH<sub>4</sub>) also ask users to cite the original source of each parameter used. Those per-line sources are not listed here.

---

### UV cross-sections

The files for the UV were taken from the MPI-Mainz UV/VIS Spectral Atlas:

- CO<sub>2</sub>: Archer et al. (2013)[^cite-archer2013]; Cook et al. (1966)[^cite-cook1966]; Kuo et al. (2004)[^cite-kuo2004]; Gallagher et al. (1988)[^cite-gallagher1988]; Shaw et al. (1995)[^cite-shaw1995]; Shemansky (1972)[^cite-shemansky1972]; Venot et al. (2018)[^cite-venot2018].
- H<sub>2</sub>O: Gürtler et al. (1977)[^cite-gurtler1977]; Burkholder et al. (2015)[^cite-burkholder2015]; Ranjan et al. (2020)[^cite-ranjan2020].
- H<sub>2</sub>S: Feng et al. (1999)[^cite-feng1999]; Grosch et al. (2015)[^cite-grosch2015]; Wu & Chen (1998)[^cite-wu1998].
- N<sub>2</sub>: Souza & Srivastava (1994)[^cite-souza1994].
- N<sub>2</sub>O: Johnston & Graham (1974)[^cite-johnston1974].
- NH<sub>3</sub>: Burton et al. (1993)[^cite-burton1993]; Limão-Vieira et al. (2019)[^cite-limaovieira2019].
- O<sub>3</sub>: Mason et al. (1996)[^cite-mason1996]; Molina & Molina (1986)[^cite-molina1986]; Serdyuchenko et al. (2014)[^cite-serdyuchenko2014].
- SO<sub>2</sub>: Golomb et al. (1962)[^cite-golomb1962]; Olive (2015)[^cite-olive2015].

---

## Abbreviations

The data sources in the [spectral file details](#spectral-file-details) are abbreviated as follows:

  * **HITRAN** – [HITRAN linelist](https://hitran.org/)
  * **EXOMOL** — [ExoMol linelist](https://www.exomol.com/)
  * **DACE** — [DACE opacity database](https://dace.unige.ch/opacityDatabase/): cross-sections computed with HELIOS-K from published line lists, including ExoMol, HITRAN and HITEMP line lists.
  * **ExoCross** — Cross-sections computed from line lists with ExoCross. The Generation III files used PyExoCross, the Python version of ExoCross.
  * **ExoAtom** — [ExoAtom](https://www.exomol.com/exoatom/) database of atomic line lists in ExoMol format; its NIST data set is used here.
  * **HITEMP** — [HITEMP](https://hitran.org/hitemp/) high-temperature line database.
  * **HITRAN CIA** — [HITRAN collision-induced absorption](https://hitran.org/cia/) data.
  * **MT_CKD** — [MT_CKD](https://github.com/AER-RC/MT_CKD_H2O) water vapour continuum model; version 4.3 (self-continuum only) in Generation III.
  * **MPI** — MPI-Mainz UV/VIS Spectral Atlas (UV cross-sections; see [UV cross-sections](#uv-cross-sections)).

[^cite-ranjan2016]: S. Ranjan, D. D. Sasselov, *[Influence of the UV Environment on the Synthesis of Prebiotic Molecules](https://doi.org/10.1089/ast.2015.1359)*, Astrobiology, 16, 68-88, 2016. [SciX](https://scixplorer.org/abs/2016AsBio..16...68R/abstract).

[^cite-lichtenberg2021]: T. Lichtenberg, D. J. Bower, M. Hammond, R. Boukrouche, P. Sanan, S.-M. Tsai, R. T. Pierrehumbert, *[Vertically Resolved Magma Ocean-Protoatmosphere Evolution: H<sub>2</sub>, H<sub>2</sub>O, CO<sub>2</sub>, CH<sub>4</sub>, CO, O<sub>2</sub>, and N<sub>2</sub> as Primary Absorbers](https://doi.org/10.1029/2020je006711)*, Journal of Geophysical Research: Planets, 126, e2020JE006711, 2021. [SciX](https://scixplorer.org/abs/2021JGRE..12606711L/abstract).

[^cite-polyansky2018]: O. L. Polyansky, A. A. Kyuberis, N. F. Zobov, J. Tennyson, S. N. Yurchenko, L. Lodi, *[ExoMol molecular line lists XXX: a complete high-accuracy line list for water](https://doi.org/10.1093/mnras/sty1877)*, Monthly Notices of the Royal Astronomical Society, 480, 2597-2608, 2018. [SciX](https://scixplorer.org/abs/2018MNRAS.480.2597P/abstract).

[^cite-mlawer2012]: E. J. Mlawer, V. H. Payne, J.-L. Moncet, J. S. Delamere, M. J. Alvarado, D. C. Tobin, *[Development and recent evaluation of the MT_CKD model of continuum absorption](https://doi.org/10.1098/rsta.2011.0295)*, Philosophical Transactions of the Royal Society A: Mathematical, Physical and Engineering Sciences, 370, 2520-2556, 2012. [SciX](https://scixplorer.org/abs/2012RSPTA.370.2520M/abstract).

[^cite-mlawer2023]: E. J. Mlawer, K. E. Cady-Pereira, J. Mascio, I. E. Gordon, *[The inclusion of the MT_CKD water vapor continuum model in the HITRAN molecular spectroscopic database](https://doi.org/10.1016/j.jqsrt.2023.108645)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 306, 108645, 2023. [SciX](https://scixplorer.org/abs/2023JQSRT.30608645M/abstract).

[^cite-tennyson2024]: J. Tennyson, S. N. Yurchenko, J. Zhang, C. A. Bowesman, R. P. Brady, J. Buldyreva, K. L. Chubb, R. R. Gamache, M. N. Gorman, E. R. Guest, C. Hill, K. Kefala, A. E. Lynas-Gray, T. M. Mellor, L. K. McKemmish, G. B. Mitev, I. I. Mizus, A. Owens, Z. Peng, A. N. Perri, M. Pezzella, O. L. Polyansky, Q. Qu, M. Semenov, O. Smola, A. Solokov, W. Somogyi, A. Upadhyay, S. O. M. Wright, N. F. Zobov, *[The 2024 release of the ExoMol database: Molecular line lists for exoplanet and other hot atmospheres](https://doi.org/10.1016/j.jqsrt.2024.109083)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 326, 109083, 2024. [SciX](https://scixplorer.org/abs/2024JQSRT.32609083T/abstract).

[^cite-yurchenko2018]: S. N. Yurchenko, A. F. Al-Refaie, J. Tennyson, *[EXOCROSS: a general program for generating spectra from molecular line lists](https://doi.org/10.1051/0004-6361/201732531)*, Astronomy & Astrophysics, 614, A131, 2018. [SciX](https://scixplorer.org/abs/2018A%26A...614A.131Y/abstract).

[^cite-zhang2024]: J. Zhang, J. Tennyson, S. N. Yurchenko, *[PyExoCross: a Python program for generating spectra and cross-sections from molecular line lists](https://doi.org/10.1093/rasti/rzae016)*, RAS Techniques and Instruments, 3, 257-287, 2024. [SciX](https://scixplorer.org/abs/2024RASTI...3..257Z/abstract).

[^cite-yurchenko2026]: S. N. Yurchenko, M. G. Barnfield, C. A. Bowesman, R. P. Brady, E. R. Guest, K. Kefala, Q.-H. Ni, A. N. Perri, O. A. Smola, A. Solokov, C. Tao, J. Tennyson, *[ExoMol line lists - LXIII. ExoMol line lists for 12 isotopologues of CO<sub>2</sub>](https://doi.org/10.1093/mnras/staf2135)*, Monthly Notices of the Royal Astronomical Society, 545, staf2135, 2026. [SciX](https://scixplorer.org/abs/2026MNRAS.545f2135Y/abstract).

[^cite-tao2026]: C. Tao, N. Abu El Kher, N. El-Kork, S. N. Yurchenko, J. Tennyson, *[ExoMol line lists - LXX. The CO fourth positive band system](https://doi.org/10.1093/mnras/stag985)*, Monthly Notices of the Royal Astronomical Society, 549, stag985, 2026. [SciX](https://scixplorer.org/abs/2026MNRAS.549ag985T/abstract).

[^cite-somogyi2026]: W. Somogyi, S. N. Yurchenko, J. Tennyson, *[ExoMol line lists - LXVII: empirical magnetic dipole and electric quadrupole spectra of the infrared bands of oxygen (O<sub>2</sub>)](https://doi.org/10.1093/mnras/stag1279)*, Monthly Notices of the Royal Astronomical Society, 550, stag1279, 2026. [SciX](https://scixplorer.org/abs/2026MNRAS.550g1279S/abstract).

[^cite-underwood2016]: D. S. Underwood, J. Tennyson, S. N. Yurchenko, X. Huang, D. W. Schwenke, T. J. Lee, S. Clausen, A. Fateev, *[ExoMol molecular line lists - XIV. The rotation-vibration spectrum of hot SO<sub>2</sub>](https://doi.org/10.1093/mnras/stw849)*, Monthly Notices of the Royal Astronomical Society, 459, 3890-3899, 2016. [SciX](https://scixplorer.org/abs/2016MNRAS.459.3890U/abstract).

[^cite-tobias2018]: R. Tóbiás, T. Furtenbacher, A. G. Császár, O. V. Naumenko, J. Tennyson, J.-M. Flaud, P. Kumar, B. Poirier, *[Critical evaluation of measured rotational-vibrational transitions of four sulphur isotopologues of S<sup>16</sup>O<sub>2</sub>](https://doi.org/10.1016/j.jqsrt.2018.01.006)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 208, 152-163, 2018. [SciX](https://scixplorer.org/abs/2018JQSRT.208..152T/abstract).

[^cite-owens2024]: A. Owens, S. N. Yurchenko, J. Tennyson, *[ExoMol line lists - LVIII. High-temperature molecular line list of carbonyl sulphide (OCS)](https://doi.org/10.1093/mnras/stae1110)*, Monthly Notices of the Royal Astronomical Society, 530, 4004-4015, 2024. [SciX](https://scixplorer.org/abs/2024MNRAS.530.4004O/abstract).

[^cite-gomez2024]: F. M. Gomez, R. J. Hargreaves, I. E. Gordon, *[A HITRAN-formatted UV line list of S<sub>2</sub>-containing transitions involving X<sup>3</sup> Σ<sub>g</sub><sup>-</sup>, B<sup>3</sup> Σ<sub>u</sub><sup>-</sup>, and B″ <sup>3</sup> Π<sub>u</sub> electronic states](https://doi.org/10.1093/mnras/stae246)*, Monthly Notices of the Royal Astronomical Society, 528, 3823-3832, 2024. [SciX](https://scixplorer.org/abs/2024MNRAS.528.3823G/abstract).

[^cite-roueff2019a]: E. Roueff, H. Abgrall, P. Czachorowski, K. Pachucki, M. Puchalski, J. Komasa, *[The full infrared spectrum of molecular hydrogen](https://doi.org/10.1051/0004-6361/201936249)*, Astronomy & Astrophysics, 630, A58, 2019. [SciX](https://scixplorer.org/abs/2019A%26A...630A..58R/abstract).

[^cite-roueff2019b]: E. Roueff, H. Abgrall, P. Czachorowski, K. Pachucki, M. Puchalski, J. Komasa, *[Full infrared spectrum of molecular hydrogen](https://doi.org/10.26093/cds/vizier.36300058)*, Centre de Donnees Strasbourg (CDS), VizieR J/A+A/630/A58, 2019. [SciX](https://scixplorer.org/abs/2019yCat..36300058R/abstract).

[^cite-hargreaves2020]: R. J. Hargreaves, I. E. Gordon, M. Rey, A. V. Nikitin, V. G. Tyuterev, R. V. Kochanov, L. S. Rothman, *[An Accurate, Extensive, and Practical Line List of Methane for the HITEMP Database](https://doi.org/10.3847/1538-4365/ab7a1a)*, The Astrophysical Journal Supplement Series, 247, 55, 2020. [SciX](https://scixplorer.org/abs/2020ApJS..247...55H/abstract).

[^cite-azzam2016]: A. A. A. Azzam, J. Tennyson, S. N. Yurchenko, O. V. Naumenko, *[ExoMol molecular line lists - XVI. The rotation-vibration spectrum of hot H<sub>2</sub>S](https://doi.org/10.1093/mnras/stw1133)*, Monthly Notices of the Royal Astronomical Society, 460, 4063-4074, 2016. [SciX](https://scixplorer.org/abs/2016MNRAS.460.4063A/abstract).

[^cite-chubb2018]: K. L. Chubb, O. Naumenko, S. Keely, S. Bartolotto, S. Macdonald, M. Mukhtar, A. Grachov, J. White, E. Coleman, A. Liu, A. Z. Fazliev, E. R. Polovtseva, V.-M. Horneman, A. Campargue, T. Furtenbacher, A. G. Császár, S. N. Yurchenko, J. Tennyson, *[MARVEL analysis of the measured high-resolution rovibrational spectra of H<sub>2</sub><sup>32</sup>S](https://doi.org/10.1016/j.jqsrt.2018.07.012)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 218, 178-186, 2018. [SciX](https://scixplorer.org/abs/2018JQSRT.218..178C/abstract).

[^cite-western2018]: C. M. Western, L. Carter-Blatchford, P. Crozet, A. J. Ross, J. Morville, D. W. Tokaryk, *[The spectrum of N<sub>2</sub> from 4,500 to 15,700 cm−1 revisited with pgopher](https://doi.org/10.1016/j.jqsrt.2018.07.017)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 219, 127-141, 2018. [SciX](https://scixplorer.org/abs/2018JQSRT.219..127W/abstract).

[^cite-western2017]: C. M. Western, *[PGOPHER: A program for simulating rotational, vibrational and electronic spectra](https://doi.org/10.1016/j.jqsrt.2016.04.010)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 186, 221-242, 2017. [SciX](https://scixplorer.org/abs/2017JQSRT.186..221W/abstract).

[^cite-shemansky1969]: D. E. Shemansky, *[N<sub>2</sub> Vegard-Kaplan System in Absorption](https://doi.org/10.1063/1.1672058)*, The Journal of Chemical Physics, 51, 689-700, 1969. [SciX](https://scixplorer.org/abs/1969JChPh..51..689S/abstract).

[^cite-jans2024]: E. R. Jans, *[Rovibronic molecular line list for the N<sub>2</sub>(C<sup>3</sup>Π<sub>u</sub>-B<sup>3</sup>Π<sub>g</sub>) second positive system](https://doi.org/10.1016/j.jqsrt.2023.108809)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 312, 108809, 2024. [SciX](https://scixplorer.org/abs/2024JQSRT.31208809J/abstract).

[^cite-coles2019]: P. A. Coles, S. N. Yurchenko, J. Tennyson, *[ExoMol molecular line lists - XXXV. A rotation-vibration line list for hot ammonia](https://doi.org/10.1093/mnras/stz2778)*, Monthly Notices of the Royal Astronomical Society, 490, 4638-4647, 2019. [SciX](https://scixplorer.org/abs/2019MNRAS.490.4638C/abstract).

[^cite-alderzi2015]: A. R. Al Derzi, T. Furtenbacher, J. Tennyson, S. N. Yurchenko, A. G. Császár, *[MARVEL analysis of the measured high-resolution spectra of <sup>14</sup>NH<sub>3</sub>](https://doi.org/10.1016/j.jqsrt.2015.03.034)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 161, 117-130, 2015. [SciX](https://scixplorer.org/abs/2015JQSRT.161..117A/abstract).

[^cite-grimm2015]: S. L. Grimm, K. Heng, *[HELIOS-K: AN ULTRAFAST, OPEN-SOURCE OPACITY CALCULATOR FOR RADIATIVE TRANSFER](https://doi.org/10.1088/0004-637x/808/2/182)*, The Astrophysical Journal, 808, 182, 2015. [SciX](https://scixplorer.org/abs/2015ApJ...808..182G/abstract).

[^cite-grimm2021]: S. L. Grimm, M. Malik, D. Kitzmann, A. Guzmán-Mesa, H. J. Hoeijmakers, C. Fisher, J. M. Mendonça, S. N. Yurchenko, J. Tennyson, F. Alesina, N. Buchschacher, J. Burnier, D. Segransan, R. L. Kurucz, K. Heng, *[HELIOS-K 2.0 Opacity Calculator and Open-source Opacity Database for Exoplanetary Atmospheres](https://doi.org/10.3847/1538-4365/abd773)*, The Astrophysical Journal Supplement Series, 253, 30, 2021. [SciX](https://scixplorer.org/abs/2021ApJS..253...30G/abstract).

[^cite-rothman2010]: L. S. Rothman, I. E. Gordon, R. J. Barber, H. Dothe, R. R. Gamache, A. Goldman, V. I. Perevalov, S. A. Tashkun, J. Tennyson, *[HITEMP, the high-temperature molecular spectroscopic database](https://doi.org/10.1016/j.jqsrt.2010.05.001)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 111, 2139-2150, 2010. [SciX](https://scixplorer.org/abs/2010JQSRT.111.2139R/abstract).

[^cite-yurchenko2022]: S. N. Yurchenko, J. Tennyson, A.-M. Syme, A. Y. Adam, V. H. J. Clark, B. Cooper, C. P. Dobney, S. T. E. Donnelly, M. N. Gorman, A. E. Lynas-Gray, T. Meltzer, A. Owens, Q. Qu, M. Semenov, W. Somogyi, A. Upadhyay, S. Wright, J. C. Zapata Trujillo, *[ExoMol line lists - XLIV. Infrared and ultraviolet line list for silicon monoxide (<sup>28</sup>Si<sup>16</sup>O)](https://doi.org/10.1093/mnras/stab3267)*, Monthly Notices of the Royal Astronomical Society, 510, 903-919, 2022. [SciX](https://scixplorer.org/abs/2022MNRAS.510..903Y/abstract).

[^cite-mckemmish2019]: L. K. McKemmish, T. Masseron, H. J. Hoeijmakers, V. Pérez-Mesa, S. L. Grimm, S. N. Yurchenko, J. Tennyson, *[ExoMol molecular line lists - XXXIII. The spectrum of Titanium Oxide](https://doi.org/10.1093/mnras/stz1818)*, Monthly Notices of the Royal Astronomical Society, 488, 2836-2854, 2019. [SciX](https://scixplorer.org/abs/2019MNRAS.488.2836M/abstract).

[^cite-mckemmish2024]: L. K. McKemmish, C. A. Bowesman, K. Kefala, A. N. Perri, A.-M. Syme, S. N. Yurchenko, J. Tennyson, *[A hybrid approach to generating diatomic line lists for high resolution studies of exoplanets and other hot astronomical objects: updates to ExoMol MgO, TiO, and VO line lists](https://doi.org/10.1093/rasti/rzae037)*, RAS Techniques and Instruments, 3, 565-583, 2024. [SciX](https://scixplorer.org/abs/2024RASTI...3..565M/abstract).

[^cite-li2019]: H. Y. Li, J. Tennyson, S. N. Yurchenko, *[ExoMol line lists - XXXII. The rovibronic spectrum of MgO](https://doi.org/10.1093/mnras/stz912)*, Monthly Notices of the Royal Astronomical Society, 486, 2351-2365, 2019. [SciX](https://scixplorer.org/abs/2019MNRAS.486.2351L/abstract).

[^cite-kramida2024]: A. Kramida, Yu. Ralchenko, J. Reader, NIST ASD Team, *[NIST Atomic Spectra Database](https://doi.org/10.18434/t4w30f)*, National Institute of Standards and Technology, version 5.12, 2024.

[^cite-ni2026]: Q.-H. Ni, R. Wang, T. Xie, J. Zhang, C. Hill, S. N. Yurchenko, J. Tennyson, *[ExoAtom: a database of atomic spectra in ExoMol format](https://doi.org/10.1093/rasti/rzaf065)*, RAS Techniques and Instruments, 5, rzaf065, 2026. [SciX](https://scixplorer.org/abs/2026RASTI...5af065N/abstract).

[^cite-gordon2026]: I. E. Gordon, L. S. Rothman, R. J. Hargreaves, F. M. Gomez, T. Bertin, C. Hill, R. V. Kochanov, Y. Tan, P. Wcisło, V. Yu. Makhnev, P. F. Bernath, M. Birk, V. Boudon, A. Campargue, A. Coustenis, B. J. Drouin, R. R. Gamache, J. T. Hodges, D. Jacquemart, E. J. Mlawer, A. V. Nikitin, V. I. Perevalov, M. Rotger, S. Robert, J. Tennyson, G. C. Toon, H. Tran, V. G. Tyuterev, E. M. Adkins, A. Barbe, D. M. Bailey, K. Bielska, L. Bizzocchi, T. A. Blake, C. A. Bowesman, P. Cacciani, P. Čermák, A. G. Császár, L. Denis, S. C. Egbert, O. Egorov, A. Yu. Ermilov, A. J. Fleisher, H. Fleurbaey, A. Foltynowicz, T. Furtenbacher, M. Germann, E. R. Guest, J. J. Harrison, J. M. Hartmann, A. Hjältén, S. M. Hu, X. Huang, T. J. Johnson, H. Jóźwiak, S. Kassi, M. V. Khan, F. Kwabia-Tchana, T. J. Lee, D. Lisak, A. W. Liu, O. M. Lyulin, N. A. Malarich, L. Manceron, A. A. Marinina, S. T. Massie, J. Mascio, E. S. Medvedev, V. V. Meshkov, G. Ch. Mellau, M. Melosso, S. N. Mikhailenko, D. Mondelain, H. S. P. Müller, M. O’Donnell, A. Owens, A. Perrin, O. L. Polyansky, P. L. Raston, Z. D. Reed, M. Rey, C. Richard, G. B. Rieker, C. Röske, S. W. Sharpe, E. Starikova, N. Stolarczyk, A. V. Stolyarov, K. Sung, F. Tamassia, J. Terragni, V. G. Ushakov, S. Vasilchenko, B. Vispoel, K. L. Vodopyanov, G. Wagner, S. Wójtewicz, S. N. Yurchenko, N. F. Zobov, *[The HITRAN2024 molecular spectroscopic database](https://doi.org/10.1016/j.jqsrt.2026.109807)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 353, 109807, 2026. [SciX](https://scixplorer.org/abs/2026JQSRT.35309807G/abstract).

[^cite-harris2006]: G. J. Harris, J. Tennyson, B. M. Kaminsky, Y. V. Pavlenko, H. R. A. Jones, *[Improved HCN/HNC linelist, model atmospheres and synthetic spectra for WZ Cas](https://doi.org/10.1111/j.1365-2966.2005.09960.x)*, Monthly Notices of the Royal Astronomical Society, 367, 400-406, 2006. [SciX](https://scixplorer.org/abs/2006MNRAS.367..400H/abstract).

[^cite-barber2014]: R. J. Barber, J. K. Strange, C. Hill, O. L. Polyansky, G. Ch. Mellau, S. N. Yurchenko, J. Tennyson, *[ExoMol line lists - III. An improved hot rotation-vibration line list for HCN and HNC](https://doi.org/10.1093/mnras/stt2011)*, Monthly Notices of the Royal Astronomical Society, 437, 1828-1835, 2014. [SciX](https://scixplorer.org/abs/2014MNRAS.437.1828B/abstract).

[^cite-mckemmish2016]: L. K. McKemmish, S. N. Yurchenko, J. Tennyson, *[ExoMol line lists - XVIII. The high-temperature spectrum of VO](https://doi.org/10.1093/mnras/stw1969)*, Monthly Notices of the Royal Astronomical Society, 463, 771-793, 2016. [SciX](https://scixplorer.org/abs/2016MNRAS.463..771M/abstract).

[^cite-terragni2025b]: J. Terragni, I. E. Gordon, E. M. Adkins, C. Boulet, A. Campargue, D. Chistikov, A. Finenko, H. Finkenzeller, H. Fleurbaey, R. J. Hargreaves, R. K. Hanson, J. M. Hartmann, A. Klingberg, E. Kohler, A. O. Koroleva, D. Mondelain, G. Piccioni, S. Stefani, C. L. Strand, H. Tran, M. Turbet, A. Vigasin, F. Vitali, R. Volkamer, C. Wei, *[Collision induced absorption in HITRAN2024: Enhanced and improved data for atmospheric and planetary studies](https://doi.org/10.1016/j.jqsrt.2025.109631)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 347, 109631, 2025. [SciX](https://scixplorer.org/abs/2025JQSRT.34709631T/abstract).

[^cite-karman2019]: T. Karman, I. E. Gordon, A. van der Avoird, Y. I. Baranov, C. Boulet, B. J. Drouin, G. C. Groenenboom, M. Gustafsson, J.-M. Hartmann, R. L. Kurucz, L. S. Rothman, K. Sun, K. Sung, R. Thalman, H. Tran, E. H. Wishnow, R. Wordsworth, A. A. Vigasin, R. Volkamer, W. J. van der Zande, *[Update of the HITRAN collision-induced absorption section](https://doi.org/10.1016/j.icarus.2019.02.034)*, Icarus, 328, 160-175, 2019. [SciX](https://scixplorer.org/abs/2019Icar..328..160K/abstract).

[^cite-richard2012]: C. Richard, I. E. Gordon, L. S. Rothman, M. Abel, L. Frommhold, M. Gustafsson, J. M. Hartmann, C. Hermans, W. J. Lafferty, G. S. Orton, K. M. Smith, H. Tran, *[New section of the HITRAN database: Collision-induced absorption (CIA)](https://doi.org/10.1016/j.jqsrt.2011.11.004)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 113, 1276-1285, 2012. [SciX](https://scixplorer.org/abs/2012JQSRT.113.1276R/abstract).

[^cite-borysow1986b]: A. Borysow, L. Frommhold, *[Theoretical collision-induced rototranslational absorption spectra for the outer planets - H<sub>2</sub>-CH<sub>4</sub> pairs](https://doi.org/10.1086/164221)*, The Astrophysical Journal, 304, 849, 1986. [SciX](https://scixplorer.org/abs/1986ApJ...304..849B/abstract).

[^cite-abel2011]: M. Abel, L. Frommhold, X. Li, K. L. C. Hunt, *[Collision-Induced Absorption by H<sub>2</sub> Pairs: From Hundreds to Thousands of Kelvin](https://doi.org/10.1021/jp109441f)*, The Journal of Physical Chemistry A, 115, 6805-6812, 2011. [SciX](https://scixplorer.org/abs/2011JPCA..115.6805A/abstract).

[^cite-borysow1986a]: A. Borysow, L. Frommhold, *[Theoretical collision-induced rototranslational absorption spectra for modeling Titan's atmosphere - H<sub>2</sub>-N<sub>2</sub> pairs](https://doi.org/10.1086/164096)*, The Astrophysical Journal, 303, 495, 1986. [SciX](https://scixplorer.org/abs/1986ApJ...303..495B/abstract).

[^cite-wei2024]: C. Wei, A. Klingberg, C. L. Strand, R. K. Hanson, *[Measurement of hydrogen and nitrogen via collision-induced infrared absorption](https://doi.org/10.1016/j.ijhydene.2024.10.318)*, International Journal of Hydrogen Energy, 93, 364-373, 2024. [SciX](https://scixplorer.org/abs/2024IJHE...93..364W/abstract).

[^cite-chistikov2019]: D. N. Chistikov, A. A. Finenko, S. E. Lokshtanov, S. V. Petrov, A. A. Vigasin, *[Simulation of collision-induced absorption spectra based on classical trajectories and ab initio potential and induced dipole surfaces. I. Case study of N<sub>2</sub>-N<sub>2</sub> rototranslational band](https://doi.org/10.1063/1.5125756)*, The Journal of Chemical Physics, 151, 194106, 2019. [SciX](https://scixplorer.org/abs/2019JChPh.151s4106C/abstract).

[^cite-baranov2005]: Yu. I. Baranov, W. J. Lafferty, G. T. Fraser, *[Investigation of collision-induced absorption in the vibrational fundamental bands of O<sub>2</sub> and N<sub>2</sub> at elevated temperatures](https://doi.org/10.1016/j.jms.2005.06.008)*, Journal of Molecular Spectroscopy, 233, 160-163, 2005. [SciX](https://scixplorer.org/abs/2005JMoSp.233..160B/abstract).

[^cite-lafferty1996]: W. J. Lafferty, A. M. Solodov, A. Weber, W. B. Olson, J.-M. Hartmann, *[Infrared collision-induced absorption by N<sub>2</sub> near 4.3 μm for atmospheric applications: measurements and empirical modeling](https://doi.org/10.1364/ao.35.005911)*, Applied Optics, 35, 5911-5917, 1996. [SciX](https://scixplorer.org/abs/1996ApOpt..35.5911L/abstract).

[^cite-hartmann2017]: J. M. Hartmann, C. Boulet, G. C. Toon, *[Collision-induced absorption by N<sub>2</sub> near 2.16 µm: Calculations, model, and consequences for atmospheric remote sensing](https://doi.org/10.1002/2016jd025677)*, Journal of Geophysical Research: Atmospheres, 122, 2419-2428, 2017. [SciX](https://scixplorer.org/abs/2017JGRD..122.2419H/abstract).

[^cite-finenko2022]: A. A. Finenko, B. Bézard, I. E. Gordon, D. N. Chistikov, S. E. Lokshtanov, S. V. Petrov, A. A. Vigasin, *[Trajectory-based Simulation of Far-infrared Collision-induced Absorption Profiles of CH<sub>4</sub>-N<sub>2</sub> for Modeling Titan’s Atmosphere](https://doi.org/10.3847/1538-4365/ac36d3)*, The Astrophysical Journal Supplement Series, 258, 33, 2022. [SciX](https://scixplorer.org/abs/2022ApJS..258...33F/abstract).

[^cite-banerjee2019]: A. Banerjee, J. Mandon, F. Harren, D. H. Parker, *[Collision-induced absorption between O<sub>2</sub>-CO<sub>2</sub> for the a<sup>1</sup>Δ<sub>g</sub> (v = 1) ← X<sup>3</sup>Σ<sup>−</sup><sub>g</sub> (v = 0) transition of molecular oxygen at 1060 nm](https://doi.org/10.1039/c8cp06778c)*, Physical Chemistry Chemical Physics, 21, 1805-1811, 2019. [SciX](https://scixplorer.org/abs/2019PCCP...21.1805B/abstract).

[^cite-vangvichith2009]: M. Vangvichith, H. Tran, J. M. Hartmann, *[Line-mixing and collision induced absorption for O<sub>2</sub>-CO<sub>2</sub> mixtures in the oxygen A-band region](https://doi.org/10.1016/j.jqsrt.2009.06.002)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 110, 2212-2216, 2009. [SciX](https://scixplorer.org/abs/2009JQSRT.110.2212V/abstract).

[^cite-mondelain2019]: D. Mondelain, S. Kassi, A. Campargue, *[Accurate Laboratory Measurement of the O<sub>2</sub> Collision-Induced Absorption Band Near 1.27 μm](https://doi.org/10.1029/2018jd029317)*, Journal of Geophysical Research: Atmospheres, 124, 414-423, 2019. [SciX](https://scixplorer.org/abs/2019JGRD..124..414M/abstract).

[^cite-kassi2021]: S. Kassi, S. Guessoum, J. C. A. Abanto, H. Tran, A. Campargue, D. Mondelain, *[Temperature Dependence of the Collision-Induced Absorption Band of O<sub>2</sub> Near 1.27 µm](https://doi.org/10.1029/2021jd034860)*, Journal of Geophysical Research: Atmospheres, 126, e2021JD034860, 2021. [SciX](https://scixplorer.org/abs/2021JGRD..12634860K/abstract).

[^cite-adkins2023]: E. M. Adkins, T. Karman, A. Campargue, D. Mondelain, J. T. Hodges, *[Parameterized model to approximate theoretical collision-induced absorption band shapes for O<sub>2</sub>-O<sub>2</sub> and O<sub>2</sub>-N<sub>2</sub>](https://doi.org/10.1016/j.jqsrt.2023.108732)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 310, 108732, 2023. [SciX](https://scixplorer.org/abs/2023JQSRT.31008732A/abstract).

[^cite-karman2018]: T. Karman, M. A. J. Koenis, A. Banerjee, D. H. Parker, I. E. Gordon, A. van der Avoird, W. J. van der Zande, G. C. Groenenboom, *[O<sub>2</sub>−O<sub>2</sub> and O<sub>2</sub>−N<sub>2</sub> collision-induced absorption mechanisms unravelled](https://doi.org/10.1038/s41557-018-0015-x)*, Nature Chemistry, 10, 549-554, 2018. [SciX](https://scixplorer.org/abs/2018NatCh..10..549K/abstract).

[^cite-spiering2012]: F. R. Spiering, W. J. van der Zande, *[Collision induced absorption in the a<sup>1</sup>Δ(v = 2) ← X<sup>3</sup>Σ<sup>−</sup><sub>g</sub>(v = 0) band of molecular oxygen](https://doi.org/10.1039/c2cp40961e)*, Physical Chemistry Chemical Physics, 14, 9923, 2012. [SciX](https://scixplorer.org/abs/2012PCCP...14.9923S/abstract).

[^cite-tran2006]: H. Tran, C. Boulet, J. M. Hartmann, *[Line mixing and collision-induced absorption by oxygen in the A band: Laboratory measurements, model, and tools for atmospheric spectra computations](https://doi.org/10.1029/2005jd006869)*, Journal of Geophysical Research: Atmospheres, 111, D15210, 2006. [SciX](https://scixplorer.org/abs/2006JGRD..11115210T/abstract).

[^cite-spiering2011]: F. R. Spiering, M. B. Kiseleva, N. N. Filippov, L. van Kesteren, W. J. van der Zande, *[Collision-induced absorption in the O<sub>2</sub> B-band region near 670 nm](https://doi.org/10.1039/c1cp20403c)*, Physical Chemistry Chemical Physics, 13, 9616, 2011. [SciX](https://scixplorer.org/abs/2011PCCP...13.9616S/abstract).

[^cite-thalman2013]: R. Thalman, R. Volkamer, *[Temperature dependent absorption cross-sections of O<sub>2</sub>-O<sub>2</sub> collision pairs between 340 and 630 nm and at atmospherically relevant pressure](https://doi.org/10.1039/c3cp50968k)*, Physical Chemistry Chemical Physics, 15, 15371, 2013. [SciX](https://scixplorer.org/abs/2013PCCP...1515371T/abstract).

[^cite-finkenzeller2022]: H. Finkenzeller, R. Volkamer, *[O<sub>2</sub>-O<sub>2</sub> CIA in the gas phase: Cross-section of weak bands, and continuum absorption between 297-500 nm](https://doi.org/10.1016/j.jqsrt.2021.108063)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 279, 108063, 2022. [SciX](https://scixplorer.org/abs/2022JQSRT.27908063F/abstract).

[^cite-gruszka1997]: M. Gruszka, A. Borysow, *[Roto-Translational Collision-Induced Absorption of CO<sub>2</sub> for the Atmosphere of Venus at Frequencies from 0 to 250 cm−1, at Temperatures from 200 to 800 K](https://doi.org/10.1006/icar.1997.5773)*, Icarus, 129, 172-177, 1997. [SciX](https://scixplorer.org/abs/1997Icar..129..172G/abstract).

[^cite-baranov2004]: Y. I. Baranov, W. J. Lafferty, G. T. Fraser, *[Infrared spectrum of the continuum and dimer absorption in the vicinity of the O<sub>2</sub> vibrational fundamental in O<sub>2</sub>/CO<sub>2</sub> mixtures](https://doi.org/10.1016/j.jms.2004.04.010)*, Journal of Molecular Spectroscopy, 228, 432-440, 2004. [SciX](https://scixplorer.org/abs/2004JMoSp.228..432B/abstract).

[^cite-terragni2025a]: J. Terragni, E. Kohler, V. Kofman, S. Anderson, G. L. Villanueva, S. Faggi, *[New measurements of high-temperature CO<sub>2</sub>-CO<sub>2</sub> collision-induced absorption in the 1100-1800 cm−1 range](https://doi.org/10.1016/j.jqsrt.2025.109595)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 346, 109595, 2025. [SciX](https://scixplorer.org/abs/2025JQSRT.34609595T/abstract).

[^cite-baranov2003]: Y. I. Baranov, G. T. Fraser, W. J. Lafferty, A. A. Vigasin, *[Collision-Induced Absorption in The CO<sub>2</sub> Fermi Triad for Temperatures from 211K to 296 K](https://doi.org/10.1007/978-94-010-0025-3_12)*, Weakly Interacting Molecular Pairs: Unconventional Absorbers of Radiation in the Atmosphere, 149-158, 2003.

[^cite-tran2024]: H. Tran, J. M. Hartmann, E. Rambinison, M. Turbet, *[Collision-induced absorptions by pure CO<sub>2</sub> in the infrared: New measurements in the 1150-4500 cm−1 spectral range and empirical modeling for applications](https://doi.org/10.1016/j.icarus.2024.116265)*, Icarus, 422, 116265, 2024. [SciX](https://scixplorer.org/abs/2024Icar..42216265T/abstract).

[^cite-baranov2018]: Yu. I. Baranov, *[Collision-induced absorption in the region of the ν2 + ν3 band of carbon dioxide](https://doi.org/10.1016/j.jms.2017.11.005)*, Journal of Molecular Spectroscopy, 345, 11-16, 2018. [SciX](https://scixplorer.org/abs/2018JMoSp.345...11B/abstract).

[^cite-fleurbaey2022]: H. Fleurbaey, D. Mondelain, W. Fakhardji, J. M. Hartmann, A. Campargue, *[Simultaneous collision-induced transitions in H<sub>2</sub>O+CO<sub>2</sub> gas mixtures](https://doi.org/10.1016/j.jqsrt.2022.108162)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 285, 108162, 2022. [SciX](https://scixplorer.org/abs/2022JQSRT.28508162F/abstract).

[^cite-borysow1987]: A. Borysow, L. Frommhold, *[Collision-induced rototranslational absorption spectra of CH<sub>4</sub>-CH<sub>4</sub> pairs at temperatures from 50 to 300 K](https://doi.org/10.1086/165426)*, The Astrophysical Journal, 318, 940, 1987. [SciX](https://scixplorer.org/abs/1987ApJ...318..940B/abstract).

[^cite-hartmann2018]: J.-M. Hartmann, C. Boulet, D. D. Tran, H. Tran, Y. Baranov, *[Effect of humidity on the absorption continua of CO<sub>2</sub> and N<sub>2</sub> near 4 μm: Calculations, comparisons with measurements, and consequences for atmospheric spectra](https://doi.org/10.1063/1.5019994)*, The Journal of Chemical Physics, 148, 054304, 2018. [SciX](https://scixplorer.org/abs/2018JChPh.148e4304H/abstract).

[^cite-thibault1997]: F. Thibault, V. Menoux, R. Le Doucen, L. Rosenmann, J. M. Hartmann, Ch. Boulet, *[Infrared collision-induced absorption by O<sub>2</sub> near 6.4 μm for atmospheric applications: measurements and empirical modeling](https://doi.org/10.1364/ao.36.000563)*, Applied Optics, 36, 563-567, 1997. [SciX](https://scixplorer.org/abs/1997ApOpt..36..563T/abstract).

[^cite-orlando1991]: J. J. Orlando, G. S. Tyndall, K. E. Nickerson, J. G. Calvert, *[The temperature dependence of collision-induced absorption by oxygen near 6 μm](https://doi.org/10.1029/91jd02042)*, Journal of Geophysical Research: Atmospheres, 96, 20755-20760, 1991. [SciX](https://scixplorer.org/abs/1991JGR....9620755O/abstract).

[^cite-menoux1993]: V. Menoux, R. Le Doucen, C. Boulet, A. Roblin, A. M. Bouchardy, *[Collision-induced absorption in the fundamental band of N<sub>2</sub>: temperature dependence of the absorption for N<sub>2</sub>-N<sub>2</sub> and N<sub>2</sub>-O<sub>2</sub> pairs](https://doi.org/10.1364/ao.32.000263)*, Applied Optics, 32, 263-268, 1993. [SciX](https://scixplorer.org/abs/1993ApOpt..32..263M/abstract).

[^cite-turbet2020]: M. Turbet, C. Boulet, T. Karman, *[Measurements and semi-empirical calculations of CO<sub>2</sub> + CH<sub>4</sub> and CO<sub>2</sub> + H<sub>2</sub> collision-induced absorption across a wide range of wavelengths and temperatures. Application for the prediction of early Mars surface temperature](https://doi.org/10.1016/j.icarus.2020.113762)*, Icarus, 346, 113762, 2020. [SciX](https://scixplorer.org/abs/2020Icar..34613762T/abstract).

[^cite-fakhardji2022]: W. Fakhardji, C. Boulet, H. Tran, J.-M. Hartmann, *[Direct calculations of the CH<sub>4</sub>+CO<sub>2</sub> far infrared collision-induced absorption](https://doi.org/10.1016/j.jqsrt.2022.108148)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 283, 108148, 2022. [SciX](https://scixplorer.org/abs/2022JQSRT.28308148F/abstract).

[^cite-tennyson2016]: J. Tennyson, S. N. Yurchenko, A. F. Al-Refaie, E. J. Barton, K. L. Chubb, P. A. Coles, S. Diamantopoulou, M. N. Gorman, C. Hill, A. Z. Lam, L. Lodi, L. K. McKemmish, Y. Na, A. Owens, O. L. Polyansky, T. Rivlin, C. Sousa-Silva, D. S. Underwood, A. Yachmenev, E. Zak, *[The ExoMol database: Molecular line lists for exoplanet and other hot atmospheres](https://doi.org/10.1016/j.jms.2016.05.002)*, Journal of Molecular Spectroscopy, 327, 73-94, 2016. [SciX](https://scixplorer.org/abs/2016JMoSp.327...73T/abstract).

[^cite-corey2026]: T. G. Y. Corey, J. Zhang, C. Hill, S. N. Yurchenko, J. Tennyson, *[A formal update of the ExoMol database collection](https://doi.org/10.1093/rasti/rzag081)*, RAS Techniques and Instruments, 5, rzag081, 2026. [SciX](https://scixplorer.org/abs/2026RASTI...5ag081C/abstract).

[^cite-mlawer2019]: E. J. Mlawer, D. D. Turner, S. N. Paine, L. Palchetti, G. Bianchini, V. H. Payne, K. E. Cady‐Pereira, R. L. Pernak, M. J. Alvarado, D. Gombos, J. S. Delamere, M. G. Mlynczak, J. C. Mast, *[Analysis of Water Vapor Absorption in the Far-Infrared and Submillimeter Regions Using Surface Radiometric Measurements From Extremely Dry Locations](https://doi.org/10.1029/2018jd029508)*, Journal of Geophysical Research: Atmospheres, 124, 8134-8160, 2019. [SciX](https://scixplorer.org/abs/2019JGRD..124.8134M/abstract).

[^cite-delamere2010]: J. S. Delamere, S. A. Clough, V. H. Payne, E. J. Mlawer, D. D. Turner, R. R. Gamache, *[A far-infrared radiative closure study in the Arctic: Application to water vapor](https://doi.org/10.1029/2009jd012968)*, Journal of Geophysical Research: Atmospheres, 115, D17106, 2010. [SciX](https://scixplorer.org/abs/2010JGRD..11517106D/abstract).

[^cite-payne2011]: V. H. Payne, E. J. Mlawer, K. E. Cady-Pereira, J.-L. Moncet, *[Water Vapor Continuum Absorption in the Microwave](https://doi.org/10.1109/tgrs.2010.2091416)*, IEEE Transactions on Geoscience and Remote Sensing, 49, 2194-2208, 2011. [SciX](https://scixplorer.org/abs/2011ITGRS..49.2194P/abstract).

[^cite-archer2013]: L. E. Archer, G. Stark, P. L. Smith, J. R. Lyons, N. de Oliveira, L. Nahon, D. Joyeux, D. Blackie, *[Room temperature photoabsorption cross section measurements of CO<sub>2</sub> between 91,000 and 115,000cm−1](https://doi.org/10.1016/j.jqsrt.2012.11.009)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 117, 88-92, 2013. [SciX](https://scixplorer.org/abs/2013JQSRT.117...88A/abstract).

[^cite-cook1966]: G. R. Cook, P. H. Metzger, M. Ogawa, *[Absorption, Photoionization, and Fluorescence of CO<sub>2</sub>](https://doi.org/10.1063/1.1727158)*, The Journal of Chemical Physics, 44, 2935-2942, 1966. [SciX](https://scixplorer.org/abs/1966JChPh..44.2935C/abstract).

[^cite-kuo2004]: C. T. Kuo, Y. M. Chen, S. Y. Wang, S. C. Li, J. B. Nee, *[The photoabsorption spectrum of CO<sub>2</sub> at 104-170 nm](https://uv-vis-spectral-atlas-mainz.org/uvvis/cross_sections/Carbon-oxides/CO2_Kuo%282004%29_298K_104-120nm.txt)*, Chin. J. Phys., 42, 65-73, 2004.

[^cite-gallagher1988]: J. W. Gallagher, C. E. Brion, J. A. R. Samson, P. W. Langhoff, *[Absolute Cross Sections for Molecular Photoabsorption, Partial Photoionization, and Ionic Photofragmentation Processes](https://doi.org/10.1063/1.555821)*, Journal of Physical and Chemical Reference Data, 17, 9-153, 1988. [SciX](https://scixplorer.org/abs/1988JPCRD..17....9G/abstract).

[^cite-shaw1995]: D. A. Shaw, D. M. P. Holland, M. A. Hayes, M. A. MacDonald, A. Hopkirk, S. M. McSweeney, *[A study of the absolute photoabsorption, photoionisation and photodissociation cross sections and the photoionisation quantum efficiency of carbon dioxide from the ionisation threshold to 345 Å](https://doi.org/10.1016/0301-0104%2895%2900159-l)*, Chemical Physics, 198, 381-396, 1995. [SciX](https://scixplorer.org/abs/1995CP....198..381S/abstract).

[^cite-shemansky1972]: D. E. Shemansky, *[CO<sub>2</sub> Extinction Coefficient 1700-3000 Å](https://doi.org/10.1063/1.1677408)*, The Journal of Chemical Physics, 56, 1582-1587, 1972. [SciX](https://scixplorer.org/abs/1972JChPh..56.1582S/abstract).

[^cite-venot2018]: O. Venot, Y. Bénilan, N. Fray, M. C. Gazeau, F. Lefèvre, E. Es-sebbar, E. Hébrard, M. Schwell, C. Bahrini, F. Montmessin, M. Lefèvre, I. P. Waldmann, *[VUV-absorption cross section of carbon dioxide from 150 to 800 K and applications to warm exoplanetary atmospheres](https://doi.org/10.1051/0004-6361/201731295)*, Astronomy & Astrophysics, 609, A34, 2018. [SciX](https://scixplorer.org/abs/2018A%26A...609A..34V/abstract).

[^cite-gurtler1977]: P. Gürtler, V. Saile, E. E. Koch, *[Rydberg series in the absorption spectra of H<sub>2</sub>O and D<sub>2</sub>O in the vacuum ultraviolet](https://doi.org/10.1016/0009-2614%2877%2980427-2)*, Chemical Physics Letters, 51, 386-391, 1977. [SciX](https://scixplorer.org/abs/1977CPL....51..386G/abstract).

[^cite-burkholder2015]: J. B. Burkholder, S. P. Sander, J. P. D. Abbatt, J. R. Barker, R. E. Huie, C. E. Kolb, M. J. Kurylo, V. L. Orkin, D. M. Wilmouth, P. H. Wine, *[Chemical Kinetics and Photochemical Data for Use in Atmospheric Studies: Evaluation Number 18](https://ntrs.nasa.gov/citations/20160006735)*, Jet Propulsion Laboratory, JPL Publication 15-10, 2015.

[^cite-ranjan2020]: S. Ranjan, E. W. Schwieterman, C. Harman, A. Fateev, C. Sousa-Silva, S. Seager, R. Hu, *[Photochemistry of Anoxic Abiotic Habitable Planet Atmospheres: Impact of New H<sub>2</sub>O Cross Sections](https://doi.org/10.3847/1538-4357/ab9363)*, The Astrophysical Journal, 896, 148, 2020. [SciX](https://scixplorer.org/abs/2020ApJ...896..148R/abstract).

[^cite-feng1999]: R. Feng, G. Cooper, C. E. Brion, *[Absolute oscillator strengths for hydrogen sulphide: I. Photoabsorption in the valence-shell and the S 2p and 2s inner-shell regions (4-260 eV)](https://doi.org/10.1016/s0301-0104%2899%2900088-9)*, Chemical Physics, 244, 127-142, 1999. [SciX](https://scixplorer.org/abs/1999CP....244..127F/abstract).

[^cite-grosch2015]: H. Grosch, A. Fateev, S. Clausen, *[UV absorption cross-sections of selected sulfur-containing compounds at temperatures up to 500°C](https://doi.org/10.1016/j.jqsrt.2014.11.020)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 154, 28-34, 2015. [SciX](https://scixplorer.org/abs/2015JQSRT.154...28G/abstract).

[^cite-wu1998]: C. Y. R. Wu, F. Z. Chen, *[Temperature-dependent photoabsorption cross sections of H<sub>2</sub>S in the 1600-2600Å region](https://doi.org/10.1016/s0022-4073%2897%2900163-5)*, Journal of Quantitative Spectroscopy and Radiative Transfer, 60, 17-23, 1998. [SciX](https://scixplorer.org/abs/1998JQSRT..60...17W/abstract).

[^cite-souza1994]: A. C. A. Souza, S. K. Srivastava, *[Photoabsorption Cross of Ar, N<sub>2</sub> and Si(CH<sub>3</sub>)<sub>4</sub> Derived from Electron Energy Loss Spectroscopy](https://doi.org/10.5935/0103-5053.19940010)*, Journal Of The Brazilian Chemical Society, 5, 59-65, 1994.

[^cite-johnston1974]: H. S. Johnston, R. Graham, *[Photochemistry of NO<sub>x</sub> and HNO<sub>x</sub> Compounds](https://doi.org/10.1139/v74-214)*, Canadian Journal of Chemistry, 52, 1415-1423, 1974. [SciX](https://scixplorer.org/abs/1974CaJCh..52.1415J/abstract).

[^cite-burton1993]: G. R. Burton, W. F. Chan, G. Cooper, C. E. Brion, *[The electronic absorption spectrum of NH<sub>3</sub> in the valence shell discrete and continuum regions. Absolute oscillator strengths for photoabsorption (5-200 eV)](https://doi.org/10.1016/0301-0104%2893%2980191-b)*, Chemical Physics, 177, 217-231, 1993. [SciX](https://scixplorer.org/abs/1993CP....177..217B/abstract).

[^cite-limaovieira2019]: P. Limão-Vieira, N. C. Jones, S. V. Hoffmann, D. Duflot, M. Mendes, A. I. Lozano, F. Ferreira da Silva, G. García, M. Hoshino, H. Tanaka, *[Revisiting the photoabsorption spectrum of NH<sub>3</sub> in the 5.4-10.8 eV energy region](https://doi.org/10.1063/1.5128051)*, The Journal of Chemical Physics, 151, 184302, 2019. [SciX](https://scixplorer.org/abs/2019JChPh.151r4302L/abstract).

[^cite-mason1996]: N. J. Mason, J. M. Gingell, J. A. Davies, H. Zhao, I. C. Walker, M. R. F. Siggel, *[VUV optical absorption and electron energy-loss spectroscopy of ozone](https://doi.org/10.1088/0953-4075/29/14/019)*, Journal of Physics B: Atomic, Molecular and Optical Physics, 29, 3075-3089, 1996. [SciX](https://scixplorer.org/abs/1996JPhB...29.3075M/abstract).

[^cite-molina1986]: L. T. Molina, M. J. Molina, *[Absolute absorption cross sections of ozone in the 185- to 350-nm wavelength range](https://doi.org/10.1029/jd091id13p14501)*, Journal of Geophysical Research: Atmospheres, 91, 14501-14508, 1986. [SciX](https://scixplorer.org/abs/1986JGR....9114501M/abstract).

[^cite-serdyuchenko2014]: A. Serdyuchenko, V. Gorshelev, M. Weber, W. Chehade, J. P. Burrows, *[High spectral resolution ozone absorption cross-sections - Part 2: Temperature dependence](https://doi.org/10.5194/amt-7-625-2014)*, Atmospheric Measurement Techniques, 7, 625-636, 2014. [SciX](https://scixplorer.org/abs/2014AMT.....7..625S/abstract).

[^cite-golomb1962]: D. Golomb, K. Watanabe, F. F. Marmo, *[Absorption Coefficients of Sulfur Dioxide in the Vacuum Ultraviolet](https://doi.org/10.1063/1.1732695)*, The Journal of Chemical Physics, 36, 958-960, 1962. [SciX](https://scixplorer.org/abs/1962JChPh..36..958G/abstract).

[^cite-olive2015]: B. S. Olive, *[Absorption spectra of benzene, toluene, and sulfur dioxide](https://uv-vis-spectral-atlas-mainz.org/uvvis/cross_sections/Sulfur%20compounds/Inorganic%20S-compounds/SO2_Olive%282015%29_298K_190-306nm.txt)*, Department of Chemistry and Industrial Hygiene, University of North Alabama, Florence, AL, 2015.
