"""Options that reach Ccorr_k: gas-fraction axis, own continuum of steam, mass path. A stand-in for Ccorr_k records them."""
import stat

import numpy as np
import pytest

import src.netcdf as netcdf
import src.spectral as spectral
import src.utils as utils

PRESSURE, TEMPERATURE = np.repeat([1.0, 10.0], 2), np.tile([300.0, 1000.0], 2)
SKELETON = """*BLOCK: TYPE =    0: SUBTYPE =    0: VERSION =    2
    Summary of spectral data.
    Number of spectral bands =     2
*END
*BLOCK: TYPE =    1: SUBTYPE =    0: VERSION =    0
Specification of spectral intervals
Limits of spectral intervals (wavelengths in m.)
Band        Lower limit         Upper limit
        1        5.000000000E-06     1.000000000E-05
        2        1.000000000E-05     1.000000000E-03
*END
"""


@pytest.fixture
def output(tmp_path, monkeypatch):
    """Output folder with a skeleton of 2 bands (10 to 1,000 and 1,000 to 2,000 cm-1) and the stand-in."""
    tool = tmp_path / "bin" / "Ccorr_k"
    tool.parent.mkdir()
    tool.write_text('#!/bin/bash\necho "ARGS $*"\necho "Execution ends"\n')
    tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{tool.parent}:/usr/bin:/bin")
    monkeypatch.setitem(utils.dirs, "output", str(tmp_path))
    monkeypatch.setattr(spectral.time, "sleep", lambda s: None)
    (tmp_path / "a_skel.sf").write_text(SKELETON)
    for name in ("a_pt_lbl.dat", "a_pt_cia.dat", "a_H2O_map.nc"):
        (tmp_path / name).write_text("")
    return tmp_path


def cross_sections(path, fractions=None, numin=5.0, numax=2005.0):
    """Netcdf file from `numin` to `numax` [cm-1]."""
    with netcdf.create_ncdf(str(path), "test", PRESSURE, TEMPERATURE, np.arange(100 * numin, 100 * numax + 2.5, 2.5), fractions) as ds:
        ds["kabs"][:] = 1.0
    return str(path)


def options(log):
    """Options of the last call: name -> list of values."""
    words = next(line for line in log.read_text().splitlines() if line.startswith("ARGS")).split()[1:]
    out = {}
    for w in words:
        if w[0] in "-+" and not w[1:2].isdigit():
            out[w] = []
            last = w
        else:
            out[last].append(w)
    return out


def test_gas_fractions_of_the_file_reach_the_fit(output):
    spectral.calc_kcoeff_lbl("a", "H2O", cross_sections(output / "h.nc", (0.0, 0.1, 1.0)), maxpath=1e6)
    got = options(output / "a_H2O.log")
    text = open(got["-sb"][0]).read().split()
    assert text[0] == "*BEGIN_DATA" and text[-1] == "*END"
    np.testing.assert_allclose(np.array(text[1:-1], float), [0.0, 0.1, 1.0], atol=1e-8)
    assert got["-l"] == ["1", "1.000e+06"]


def test_gas_fractions_keep_their_digits(output):
    """Ccorr_k refuses a fraction that differs from the one in the netCDF file by more than its 32-bit round-off."""
    spectral.calc_kcoeff_lbl("a", "H2O", cross_sections(output / "h.nc", (0.0, 1e-7, 1 / 3, 1.0)))
    text = open(options(output / "a_H2O.log")["-sb"][0]).read().split()
    np.testing.assert_allclose(np.array(text[1:-1], float), np.float32([0.0, 1e-7, 1 / 3, 1.0]), rtol=1e-8)


def test_file_without_gas_fractions(output):
    spectral.calc_kcoeff_lbl("a", "CO2", cross_sections(output / "c.nc"))
    got = options(output / "a_CO2.log")
    assert "-sb" not in got and got["-l"] == ["2", f"{spectral.CCORRK_MAXPATH:.3e}"]


def test_steam_continuum_from_a_file(output):
    spectral.calc_kcoeff_cia("a", "H2O", "H2O", 2.5, continuum_path=cross_sections(output / "w.nc"))
    got = options(output / "a_H2O-H2O.log")
    assert got["-L"] == [str(output / "w.nc")] and "-e" not in got
    assert got["-ct"] == ["1", "1", "1.000e+03"] and got["-R"] == ["1", "2"]


def test_bands_that_end_with_the_continuum_file_are_used(output):
    """The skeleton holds 10 digits: the edge at 3,000 cm-1 is a little shorter there, the edge at 150 cm-1 a little longer."""
    (output / "a_skel.sf").write_text(SKELETON.replace("5.000000000E-06", "3.333333333E-06").replace("1.000000000E-03", "6.666666667E-05"))
    spectral.calc_kcoeff_cia("a", "H2O", "H2O", 2.5, continuum_path=cross_sections(output / "w.nc", numin=150.0, numax=3000.0))
    assert options(output / "a_H2O-H2O.log")["-R"] == ["1", "2"]


@pytest.mark.parametrize(("ends", "bands"), [({"numax": 1500.0}, ["2", "2"]), ({"numin": 900.0}, ["1", "1"])])
def test_steam_continuum_is_used_where_its_file_has_values(ends, bands, output, monkeypatch):
    """Only the band below or above 1,000 cm-1 lies inside the range of the file. The MT_CKD tables are not needed."""
    monkeypatch.setattr(spectral, "MT_CKD_FILES", {spectral.MT_CKD_VERSION: ("missing", "missing")})
    path = cross_sections(output / "w.nc", **ends)
    spectral.calc_kcoeff_cia("a", "H2O", "H2O", 2.5, continuum_path=path)
    assert options(output / "a_H2O-H2O.log")["-R"] == bands


def test_steam_continuum_with_values_in_no_band(output):
    """The file covers a part of band 1 only, so there is no fit."""
    path = cross_sections(output / "w.nc", numin=1200.0, numax=1500.0)
    assert spectral.calc_kcoeff_cia("a", "H2O", "H2O", 2.5, continuum_path=path) is None
    assert not list(output.glob("*H2O-H2O*"))


def test_steam_continuum_of_mt_ckd_stays_the_default(output, caplog):
    caplog.set_level("INFO")
    spectral.calc_kcoeff_cia("a", "H2O", "H2O", 2.5)
    assert any("Using MT_CKD for 'H2O-H2O'" in message for message in caplog.messages)
    got = options(output / "a_H2O-H2O.log")
    assert len(got["-e"]) == 2 and got["-L"] == [str(output / "a_H2O-H2O_map.nc")]


def test_continuum_file_must_exist(output):
    with pytest.raises(Exception, match="File not found"):
        spectral.calc_kcoeff_cia("a", "H2O", "H2O", 2.5, continuum_path=str(output / "missing.nc"))


@pytest.mark.parametrize("bad", ["NaN", "Infinity", "**********"])  # Fortran writes stars where a number is too long
@pytest.mark.parametrize("ending", ["", "_k"])
def test_value_that_is_not_a_number_stops_the_build(ending, bad, output, monkeypatch):
    """The message names the table, and no checksum is left that would pass the file as complete."""
    text = "*BLOCK: k-table\nLookup table:    1 pressures,    2 temperatures.\n 1.0E+04 1.0E+02 2.0E+02\n\n"
    text += "Band:    1, gas:    1, k-terms:    1\n 1.0E+00 2.0E+00\nBand:    2, gas:    1, k-terms:    1\n          NaN 1.0E+00\n          NaN          NaN\n*END\n"

    def prep_spec(*args, **kwargs):
        for x in ("", "_k"):
            (output / f"a.sf{x}").write_text(text.replace("NaN", bad if x == ending else "0.0"))
        return spectral.subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(spectral.subprocess, "run", prep_spec)
    (output / "a.chk").write_text("of an earlier run")
    (output / "a_H2O_lbl.sf_k").write_text("")
    with pytest.raises(ValueError, match=r"a\.sf%s: 3 .*Band: +2, gas: +1" % ending):
        spectral.assemble("a", ["H2O"])
    assert not list(output.glob("a.chk*"))


@pytest.mark.parametrize("message", ["echo stopped", "echo 'Failure to converge in band 1'; echo 'Execution ends'"])
def test_fit_that_failed_stops_the_build(message, output):
    """Ccorr_k ends with exit code 0 also after an error, so its log decides."""
    (output / "bin" / "Ccorr_k").write_text(f"#!/bin/bash\n{message}\n")
    with pytest.raises(Exception, match="LBL k-coefficients for 'CO2'"):
        spectral.calc_kcoeff_lbl("a", "CO2", cross_sections(output / "c.nc"))
    with pytest.raises(Exception, match="CIA k-coefficients for 'H2O'-'H2O'"):
        spectral.calc_kcoeff_cia("a", "H2O", "H2O", 2.5, continuum_path=cross_sections(output / "w.nc"))


@pytest.mark.parametrize("change", [lambda text: text[:text.index("        2 ")], lambda text: text.replace("Band        Lower", "Band Lower")])
def test_skeleton_that_ends_early_is_refused(change, output):
    (output / "a_skel.sf").write_text(change(SKELETON))
    with pytest.raises(Exception, match="Band edges could not be read"):
        spectral.read_band_edges(output / "a_skel.sf")


def test_band_edges_run_from_the_shortest_wavelength(output):
    np.testing.assert_allclose(spectral.read_band_edges(output / "a_skel.sf"), [5e-6, 1e-5, 1e-3], rtol=1e-12)


def test_pair_without_data_of_hitran_is_left_out(output, monkeypatch):
    """O3 and CO2 are no pair of the list, so the program makes no file for them; a pair of the list needs its file."""
    monkeypatch.setitem(utils.dirs, "cia", str(output))
    assert spectral.calc_kcoeff_cia("a", "O3", "CO2", 2.5) is None and not list(output.glob("*cia.sf_k*"))
    with pytest.raises(Exception, match="File not found.*CO2-CO2.cia"):
        spectral.calc_kcoeff_cia("a", "CO2", "CO2", 2.5)
