"""Mole fraction of a gas that SOCRATES uses on the gas-fraction axis of a table (inter_pt_lookup.F90)."""
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ["src/modules_core/realtype_rd.F90", "src/modules_core/parkind1.F90", "src/modules_core/yomhook.F90",
           "src/radiance_core/gas_list_pcf.F90", "src/modules_core/rad_ccf.F90", "src/radiance_core/inter_pt_lookup.F90",
           "spectraltools/tests/gas_fraction.f90"]
# Identifier of each gas in SOCRATES and its molar mass [g mol-1]
GASES = {"H2O": (1, 18.0153), "CO2": (2, 44.01), "SO2": (9, 64.0628), "N2": (13, 28.0134), "H2": (23, 2.01588)}
AIR = 28.966


@pytest.fixture(scope="module")
def program(tmp_path_factory):
    """The driver, compiled with the present sources."""
    if shutil.which("gfortran") is None:
        pytest.skip("gfortran is not installed")
    folder = tmp_path_factory.mktemp("gas_fraction")
    subprocess.run(["gfortran", "-O1", "-fcheck=all", "-J", str(folder), "-o", "run", *[str(ROOT / s) for s in SOURCES]], cwd=folder, check=True)
    return folder / "run"


def fraction_used(program, names, mass_ratios, gas="H2O", dry=False):
    """Mole fraction of `gas` that SOCRATES uses for each row of mass mixing ratios."""
    water = names.index("H2O") + 1 if "H2O" in names else 0
    text = f"{len(names)} {len(mass_ratios)} {water} {'T' if dry else 'F'} {names.index(gas) + 1}\n"
    text += " ".join(str(GASES[n][0]) for n in names) + "\n"
    text += "".join(" ".join(f"{q:.17g}" for q in row) + "\n" for row in mass_ratios)
    done = subprocess.run([str(program)], input=text, capture_output=True, text=True, check=True)
    return np.array(done.stdout.split(), dtype=float)


def mass_ratios(mole_fractions, molar_masses, dry_of=None):
    """Mass of each gas per mass of all gas, or per mass of all gas but the one with the index `dry_of`."""
    mass = np.asarray(mole_fractions) * molar_masses
    return mass / (mass.sum() - (0 if dry_of is None else mass[dry_of]))


@pytest.mark.parametrize("dry", [False, True])
@pytest.mark.parametrize("other", ["H2", "N2", "CO2", "SO2"])
def test_steam_in_another_gas(program, other, dry):
    """10 % of steam in H2 is 10 % of the molecules, not the 61.5 % that follow from Earth air as the other gas."""
    fractions = [0.001, 0.1, 0.5, 0.99]
    masses = [GASES["H2O"][1], GASES[other][1]]
    rows = [mass_ratios([x, 1 - x], masses, 0 if dry else None) for x in fractions]
    np.testing.assert_allclose(fraction_used(program, ["H2O", other], rows, dry=dry), fractions, rtol=1e-6)


@pytest.mark.parametrize("dry", [False, True])
def test_mass_outside_the_table_counts_as_air(program, dry):
    fractions = np.array([1e-4, 0.02, 0.5, 1.0 - 1e-9])
    rows = [mass_ratios([x, 1 - x], [GASES["H2O"][1], AIR], 0 if dry else None)[:1] for x in fractions]
    np.testing.assert_allclose(fraction_used(program, ["H2O"], rows, dry=dry), fractions, rtol=1e-5)


def test_mixture_of_many_gases_and_another_gas_with_the_axis(program):
    rng = np.random.default_rng(1)
    names, masses = list(GASES), [m for _, m in GASES.values()]
    x = rng.dirichlet(np.ones(len(names)), 30)
    rows = [mass_ratios(row, masses) for row in x]
    for gas in ("H2O", "CO2"):
        np.testing.assert_allclose(fraction_used(program, names, rows, gas=gas), x[:, names.index(gas)], rtol=1e-5, atol=1e-8)


def test_table_without_water(program):
    rows = [mass_ratios([x, 1 - x], [GASES["CO2"][1], GASES["H2"][1]]) for x in (0.05, 0.6)]
    np.testing.assert_allclose(fraction_used(program, ["CO2", "H2"], rows, gas="CO2"), [0.05, 0.6], rtol=1e-6)


def test_round_off_above_1_gives_no_negative_air(program):
    """Mass mixing ratios that sum to slightly more than 1, as after 32-bit storage; H2O is the second gas."""
    rows = [mass_ratios([0.7, 0.3], [GASES["H2"][1], GASES["H2O"][1]]) * (1 + excess) for excess in (1e-7, 1e-3)]
    np.testing.assert_allclose(fraction_used(program, ["H2", "H2O"], rows), [0.3, 0.3], rtol=1e-9)
