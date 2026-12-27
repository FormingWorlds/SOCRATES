"""Continuum of steam: MT_CKD up to 400 K, 0 from 500 K, in the units and the file that Ccorr_k reads."""
import shutil
import subprocess

import numpy as np
import pytest
from netCDF4 import Dataset

import src.water_continuum as water
from test_gas_fraction import ROOT

SOURCES = ["src/modules_core/realtype_rd.F90", "src/radiance_core/gas_list_pcf.F90", "src/modules_core/rad_ccf.F90",
           "src/radiance_core/rad_pcf.F90", "src/correlated_k/hitran_cnst.f90",
           "src/correlated_k/ckd_extern_data.f90", "src/radiance_core/spline_evaluate.F90",
           "src/radiance_core/spline_fit.F90", "src/correlated_k/h2o_continuum.f90", "spectraltools/tests/water_continuum.f90"]
NU = np.array([10.0, 153.7, 667.0, 1595.0, 2300.0, 5000.0, 9999.0, 19000.0])  # cm-1


@pytest.fixture(scope="module")
def program(tmp_path_factory):
    """The driver, compiled with the present sources."""
    if shutil.which("gfortran") is None:
        pytest.skip("gfortran is not installed")
    folder = tmp_path_factory.mktemp("water_continuum")
    subprocess.run(["gfortran", "-O1", "-J", str(folder), "-o", "run", *[str(ROOT / s) for s in SOURCES]], cwd=folder, check=True)
    return folder / "run"


def of_socrates(program, temperature):
    """Self continuum from the routine of SOCRATES with the same MT_CKD table [m5 kg-2]."""
    with Dataset(water.MT_CKD) as f:
        start, step = f["wavenumbers"][0], f["wavenumbers"][1] - f["wavenumbers"][0]
        # The routine takes coefficients that are multiplied by 1e20
        rows = [[start, step, len(f["wavenumbers"])], f["self_absco_ref"][:] * 1e20, f["self_texp"][:], [temperature, len(NU)], NU * 100]
    text = "\n".join(" ".join(f"{v:.17g}" for v in row) for row in rows)
    done = subprocess.run([str(program)], input=text, capture_output=True, text=True, check=True)
    return np.array(done.stdout.split(), dtype=float)


@pytest.mark.parametrize(("temperature", "weight"), [(100.0, 1.0), (296.0, 1.0), (400.0, 1.0), (450.0, 0.5), (490.0, 0.1)])
def test_steam_has_the_continuum_of_socrates_times_its_weight(temperature, weight, program):
    want = of_socrates(program, temperature)
    assert np.all(want > 0)
    np.testing.assert_allclose(water.continuum(NU, temperature), weight * want, rtol=1e-3)


def test_continuum_ends_where_the_lines_get_full_wings():
    for temperature in (500.0, 3000.0):
        assert np.all(water.continuum(NU, temperature) == 0)


def test_nothing_above_the_end_of_mt_ckd():
    got = water.continuum(np.array([19990.0, 20000.0, 20000.025, 30000.0]), 300.0)
    assert np.all(got[:2] > 0) and np.all(got[2:] == 0)


def test_positive_at_every_point_of_the_file():
    nu = np.arange(400, 800001) * 0.025
    for temperature in (100.0, 125.0, 296.0, 400.0):
        assert water.continuum(nu, temperature).min() > 0
    with pytest.raises(ValueError, match="25.0 K"):
        water.continuum(nu, 25.0)


def test_file_for_the_fit(tmp_path):
    temperatures = np.array([100.0, 300.0, 450.0, 2000.0])
    path = water.write_continuum(tmp_path / "c.nc", 1.0, temperatures, 10.0, 20000.0)
    with Dataset(path) as f:
        nu = f["nu"][:].data / 100
        assert nu[0] == pytest.approx(10.0) and nu[-1] == pytest.approx(20000.0) and f["nu"].step == pytest.approx(2.5)
        np.testing.assert_allclose(f["p_calc"][:], 1e5)
        np.testing.assert_allclose(f["t_calc"][:], temperatures)
        assert f["kabs"].units == "m5 kg-2"
        for i, t in enumerate(temperatures):
            np.testing.assert_allclose(f["kabs"][i, ::999], water.continuum(nu[::999], t), rtol=1e-6)
