"""Command lines of the 3 programs, and the netCDF file from the cross-sections of a database."""
import logging
import re
import runpy
import shlex
import sys
from pathlib import Path

import numpy as np
import pytest
from netCDF4 import Dataset

import src.lines as lines
import src.netcdf as netcdf
import src.utils as utils
import src.wings as wings

TOOLS = Path(__file__).resolve().parents[1]


@pytest.fixture
def run(monkeypatch, tmp_path):
    """Run a program as from the shell, with its log in an empty folder and the handlers of the log removed after it."""
    handlers = logging.root.handlers[:]
    monkeypatch.chdir(tmp_path)

    def run_program(name, *args):
        monkeypatch.setattr(sys, "argv", [name, *args])
        return runpy.run_path(str(TOOLS / name), run_name="__main__")

    yield run_program
    for handler in logging.root.handlers[:]:
        if handler not in handlers:
            logging.root.removeHandler(handler)
            handler.close()


@pytest.mark.parametrize(("args", "want"), [
    (["CO", "co.npz"], ("CO", "co.npz", 4, None)),
    (["CH4", "ch4.npz", "--processes", "2", "--hitran", "a.par", "q.pf"], ("CH4", "ch4.npz", 2, ["a.par", "q.pf"])),
])
def test_options_of_the_line_sums(args, want, run, monkeypatch):
    calls = []
    monkeypatch.setattr(lines, "sum_gas", lambda *call: calls.append(call))
    run("Tsum_lines.py", *args)
    [(gas, temperatures, *rest)] = calls
    assert (gas, *rest) == want
    np.testing.assert_array_equal(temperatures, lines.TEMPERATURES)


@pytest.mark.parametrize(("options", "threads", "length"), [([], 4, None), (["--threads", "3", "--length", "150"], 3, 150.0)])
def test_options_of_the_cross_sections(options, threads, length, run, monkeypatch):
    calls = []
    monkeypatch.setattr(wings, "write_cross_sections", lambda *call, **named: calls.append((call, named)))
    pressures = run("Tmake_crosssections.py", "CO2", "co2.npz", "x_CO2.nc", *options)["PRESSURES"]
    assert calls == [(("CO2", "co2.npz", "x_CO2.nc", pressures), {"threads": threads, "length": length})]
    assert len(pressures) == 18 and pressures == sorted(pressures)


def test_command_of_the_spectral_file_reaches_its_input(run, monkeypatch, short_path):
    """The program finds SOCRATES, takes its options and stops at the first file that is not there."""
    monkeypatch.setitem(utils.dirs, "output", str(short_path))
    monkeypatch.setattr(utils, "checkenv", lambda: True)
    with pytest.raises(FileNotFoundError, match="t_CO.nc"):
        run("Tmake_spectralfile_lines.py", "t", "64", "--gases", "CO", "--jobs", "2")
    [log] = Path.cwd().glob("*Tmake_spectralfile*.log")
    assert "nband:    64" in log.read_text()


def test_command_takes_helium(run, monkeypatch, short_path, caplog):
    """Helium has no lines, so only the file of the other gas is missing, and the log says so."""
    caplog.set_level("INFO")
    monkeypatch.setitem(utils.dirs, "output", str(short_path))
    monkeypatch.setattr(utils, "checkenv", lambda: True)
    with pytest.raises(FileNotFoundError, match="t_H2.nc"):
        run("Tmake_spectralfile_lines.py", "t", "64", "--gases", "He", "H2")
    assert any(message.split()[:3] == ["He", "from", "none"] for message in caplog.messages)


def test_unknown_gas_is_refused_by_the_command(run, capsys):
    with pytest.raises(SystemExit):
        run("Tsum_lines.py", "Xe", "x.npz")
    assert "invalid choice: 'Xe'" in capsys.readouterr().err


def documented_commands():
    """Each command of the 3 programs in the README and in the pages of the documentation."""
    pages = [TOOLS / "README.md", *sorted((TOOLS.parent / "docs").rglob("*.md"))]
    pattern = r"python (T(?:sum_lines|make_crosssections|make_spectralfile_lines)\.py [^`\n]+)"
    return sorted({command for page in pages for command in re.findall(pattern, page.read_text())})


@pytest.mark.parametrize("command", documented_commands())
def test_documented_command_is_accepted(command, run, monkeypatch, short_path):
    monkeypatch.setitem(utils.dirs, "output", str(short_path))
    monkeypatch.setattr(utils, "checkenv", lambda: True)
    monkeypatch.setattr(lines, "sum_gas", lambda *call: None)
    monkeypatch.setattr(wings, "write_cross_sections", lambda *call, **named: None)
    try:
        run(*shlex.split(command))
    except FileNotFoundError as error:  # the options are read, and the spectral file has no input here
        assert "Tmake_spectralfile_lines" in command and ".nc" in str(error)
    except SystemExit:
        pytest.fail(f"The program refuses: {command}")


class DatabaseFile:
    """Cross-sections of 1 point; the name of the file is their value [cm2/g] at the first wavenumber."""

    def __init__(self, formula, source, name):
        self.value = float(name)

    def read(self, uv, numin, numax, dnu):
        self.numin, self.numax = numin, numax

    def get_nu(self):
        return np.array([100.0, 100.5, 101.0])

    def cross_cm2_per_gram(self):
        return self.value * np.array([1.0, 2.0, 3.0])


def test_file_from_a_database_has_the_units_of_the_fit(monkeypatch, tmp_path):
    """1 cm2/g is 0.1 m2/kg, 1 bar is 1e5 Pa, 1 cm-1 is 100 m-1."""
    monkeypatch.setattr(netcdf.cross, "xsec", DatabaseFile)
    path = str(tmp_path / "x.nc")
    step = netcdf.write_ncdf_from_grid(False, path, "CO", "DACE", np.array([0.1, 1.0]), np.array([300.0, 500.0]), ["10", "20"], numax=200.0)
    assert step == pytest.approx(50.0, rel=1e-12)
    with Dataset(path) as ds:
        np.testing.assert_allclose(ds["kabs"][:], [[1, 2, 3], [2, 4, 6]], rtol=1e-6)
        np.testing.assert_allclose(ds["nu"][:], [10000, 10050, 10100], rtol=1e-6)
    pressures, temperatures = netcdf.read_netcdf_pt(path)
    np.testing.assert_allclose(pressures, [0.1, 1.0], rtol=1e-6)
    np.testing.assert_allclose(temperatures, [300, 500], rtol=1e-6)


def test_points_of_a_database_come_in_pairs(tmp_path):
    with pytest.raises(Exception, match=r"different lengths \(1,2\)"):
        netcdf.write_ncdf_from_grid(False, str(tmp_path / "x.nc"), "CO", "DACE", np.array([1.0]), np.array([300.0, 500.0]), ["1"])
