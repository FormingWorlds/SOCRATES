"""Optical properties of water droplets in a spectral file with many bands."""
import re
import shutil
from pathlib import Path

import numpy as np
import pytest

import src.spectral as spectral
import src.utils as utils


@pytest.mark.skipif(shutil.which("scatter_average_90") is None, reason="SOCRATES is not compiled")
def test_long_waves_are_absorbed_in_a_file_of_many_bands(short_path, monkeypatch):
    """Droplets are much smaller than the waves of the last bands (above 100 um), so they absorb more than they scatter."""
    monkeypatch.setitem(utils.dirs, "output", str(short_path))
    edges = spectral.best_bands(np.arange(400, 2000001) * 0.025, 3, 310)
    spectral.create_skeleton("t", np.ones(2), np.array([200.0, 300.0]), ["H2O"], edges)
    text = Path(spectral.calc_waterdroplets("t")).read_text()
    bands = re.split(r"Band =\s+\d+\s+Fitting Parameters:", text)[1:]
    # Fortran drops the E of an exponent of 3 digits. Parameters 7 to 11: 1 - albedo, a Pade fit in the radius
    p = np.array([[float(re.sub(r"(\d)([+-]\d{3})$", r"\1E\2", x)) for x in band.split()[:16]] for band in bands]).T
    radius = 1e-5  # m
    albedo = 1 - (p[6] + radius * (p[7] + radius * p[8])) / (1 + radius * (p[9] + radius * p[10]))
    wavelength = np.convolve(spectral.read_band_edges(short_path / "t_skel.sf"), [0.5, 0.5], "valid")
    assert len(albedo) == 310 and wavelength[301] > 1e-4
    assert np.all(albedo[wavelength > 1e-4] < 0.3)
    assert np.all(albedo[wavelength < 1e-6] > 0.99)
