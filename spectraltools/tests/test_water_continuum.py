"""Continuum of steam: MT_CKD up to 400 K, 0 from 500 K, in the units and the file that Ccorr_k reads."""
import shutil
import subprocess

import numpy as np
import pytest
from netCDF4 import Dataset

import src.water_continuum as water
from test_gas_fraction import ROOT

SOURCES = ["src/modules_core/realtype_rd.F90", "src/radiance_core/gas_list_pcf.F90", "src/modules_core/rad_ccf.F90",
           "src/correlated_k/hitran_cnst.f90", "src/correlated_k/ckd_extern_data.f90", "src/radiance_core/spline_evaluate.F90",
           "src/radiance_core/spline_fit.F90", "src/correlated_k/h2o_continuum.f90", "spectraltools/tests/water_continuum.f90"]
NU = np.array([10.0, 153.7, 667.0, 1595.0, 2300.0, 5000.0, 9999.0, 19000.0])  # cm-1


def of_socrates(folder, temperature):
    """Self continuum from the routine of SOCRATES with the same MT_CKD table [m5 kg-2]."""
    if shutil.which("gfortran") is None:
        pytest.skip("gfortran is not installed")
    subprocess.run(["gfortran", "-O1", "-J", str(folder), "-o", "run", *[str(ROOT / s) for s in SOURCES]], cwd=folder, check=True)
    with Dataset(water.MT_CKD) as f:
        start, step = f["wavenumbers"][0], f["wavenumbers"][1] - f["wavenumbers"][0]
        # The routine takes coefficients that are multiplied by 1e20
        rows = [[start, step, len(f["wavenumbers"])], f["self_absco_ref"][:] * 1e20, f["self_texp"][:], [temperature, len(NU)], NU * 100]
    text = "\n".join(" ".join(f"{v:.17g}" for v in row) for row in rows)
    done = subprocess.run(["./run"], input=text, cwd=folder, capture_output=True, text=True, check=True)
    return np.array(done.stdout.split(), dtype=float)


@pytest.mark.parametrize("temperature", [100.0, 296.0, 400.0])
def test_cold_steam_has_the_continuum_of_socrates(temperature, tmp_path):
    want = of_socrates(tmp_path, temperature)
    assert np.all(want > 0)
    np.testing.assert_allclose(water.continuum(NU, temperature), want, rtol=1e-3)


def test_continuum_ends_where_the_lines_get_full_wings():
    at_400, at_450, at_500 = (water.continuum(NU, t) for t in (400.0, 450.0, 500.0))
    assert np.all(at_500 == 0) and np.all(water.continuum(NU, 3000.0) == 0)
    assert np.all(at_450 > 0.3 * at_400) and np.all(at_450 < 0.55 * at_400)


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
