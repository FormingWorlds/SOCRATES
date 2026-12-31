"""Complete spectral files of 2 small sets of gases, 10 bands and 2 temperatures: one with helium, one without hydrogen."""
from pathlib import Path

import numpy as np
import pytest
from netCDF4 import Dataset
from test_make_from_lines import axes_of, band_transmission, cross_sections, needs_socrates, tables_of, weights_of
from test_pair_lookup import write_records

import src.phys as phys
import src.spectral as spectral
import src.utils as utils
import src.water_continuum as water_continuum
import Tmake_spectralfile_lines as make
import Tupload_zenodo

PRESSURES, TEMPERATURES, NBAND = [0.01, 1.0], [300.0, 1000.0], 10
SETS = {"with helium": (["H2", "He", "CO2"], ["H2-H2", "H2-He", "CO2-CO2", "CO2-H2", "CO2-He"]),
        "without hydrogen": (["H2O", "CO2", "N2"], ["H2O-H2O", "N2-N2", "N2-H2O", "CO2-CO2", "CO2-H2O"])}


def pair_records(number, masses):
    """Records of a pair, and its absorption [m5 kg-2] at a wavenumber [cm-1] and 300 or 1000 K.

    The record of 200 K ends at 700 cm-1, inside a band, and stands first; that of 1000 K stands before that of 300 K.
    """
    unit = masses[0] * masses[1] * (1e-3 / phys.N_av) ** 2 * 1e10  # m5 kg-2 -> cm5 molecule-2

    def absorption(nu, temperature):
        return 1e-3 * (1 + number / 4) * np.interp(nu, [0, 2600], [0.3, 3.0]) * (2.0 if temperature > 500 else 1.0)

    nu = np.linspace(0, 2600, 53)
    records = [(0, 700, 200.0, np.full(15, 9e-3 * unit)), (0, 2600, 1000.0, absorption(nu, 1000) * unit), (0, 2600, 300.0, absorption(nu, 300) * unit)]
    return records, absorption


def prepare_set(gases, pairs, short_path, monkeypatch, caplog):
    """Prepare a separate folder with line and pair data for the requested gases."""
    caplog.set_level("INFO")
    monkeypatch.setitem(utils.dirs, "output", str(short_path))
    monkeypatch.setitem(utils.dirs, "cia", str(short_path))
    monkeypatch.setattr(spectral.time, "sleep", lambda seconds: None)
    for name, value in (("PRESSURES", PRESSURES), ("TEMPERATURES", TEMPERATURES), ("NUMAX", 2500.0)):
        monkeypatch.setattr(make, name, value)
    with_lines = [gas for gas in gases if gas != "He"]
    for gas in with_lines:
        cross_sections(short_path, gas, PRESSURES, TEMPERATURES)
    absorption = {"H2O-H2O": water_continuum.continuum}
    for number, pair in enumerate(pairs):
        if pair != "H2O-H2O":
            records, absorption[pair] = pair_records(number, [phys.form_mmw[gas] for gas in pair.split("-")])
            write_records(short_path / f"{pair}.cia", records, pair)
    return absorption


@needs_socrates
@pytest.mark.parametrize(("gases", "pairs"), SETS.values(), ids=SETS)
def test_set_of_gases(gases, pairs, short_path, monkeypatch, caplog):
    """The transmission of each gas and pair in each band, from the numbers in the file, against the input; the release program takes the file."""
    absorption = prepare_set(gases, pairs, short_path, monkeypatch, caplog)
    with_lines = [gas for gas in gases if gas != "He"]
    path = make.main("t", NBAND, gases, jobs=3)

    edges = 0.01 / np.array(spectral.read_band_edges(path))  # [cm-1], from the shortest wavelength on
    assert len(edges) == NBAND + 1 and np.all(np.diff(edges) < 0)
    log, gas_list = short_path / "t_Tmake_spectralfile_20260101T000000.log", Tupload_zenodo.read_gas_list(Path(utils.gas_list_pcf))
    text = "\n".join(caplog.messages)
    # Another gas among those with lines, which can be helium; one that is missing there; and another gas in the settings
    other = "He" if "He" in gases else "O3"
    for old, new in ((f"line absorption: {gases[0]}", f"line absorption: {other}"), (f"line absorption: {gases[0]}", "line absorption:"), (f" {gases[1]} from", " O3 from")):
        assert old in text
        log.write_text(text.replace(old, new))
        with pytest.raises(Tupload_zenodo.CheckError, match="absorbers differ"):
            Tupload_zenodo.build_item("t", NBAND, short_path, *gas_list)
    log.write_text(text)
    item = Tupload_zenodo.build_item("t", NBAND, short_path, *gas_list)
    assert item.block0["absorbers"] == gases and item.block0["continua"] == pairs

    weights, tables = weights_of(path, 5), tables_of(path + "_k", "k-table", "gas")
    assert sorted(key[:2] for key in tables) == [(band, gases.index(gas) + 1) for band in range(1, NBAND + 1) for gas in with_lines]
    errors = {gas: [] for gas in with_lines}
    for (band, number, terms), table in tables.items():
        gas = gases[number - 1]
        table = table.reshape(terms, -1, len(PRESSURES), len(TEMPERATURES))
        with Dataset(short_path / f"t_{gas}.nc") as ds:
            nu = ds["nu"][:].data
            inside = (nu >= 100 * edges[band]) & (nu <= 100 * edges[band - 1])
            kabs = ds["kabs"][:].data[..., inside].reshape(*table.shape[1:], -1)
        for index in np.ndindex(table.shape[1:]):
            amount = 1 / kabs[index].mean()
            want = band_transmission(nu[inside], kabs[index], TEMPERATURES[index[-1]], amount)
            errors[gas].append(abs(np.dot(weights[band, number], np.exp(-table[:, *index] * amount)) - want))
    for gas, error in errors.items():
        # Medians with the table of the other pressure: 0.011 to 0.13, of the other temperature: 0.0044 to 0.04.
        # The weights are those of 1 point, so 1 band can be off
        assert np.median(error) < 0.003 and max(error) < 0.08, gas

    weights, tables = weights_of(path, 19), tables_of(path + "_k", "continuum k-table", "continuum")
    np.testing.assert_allclose(axes_of(path + "_k", "continuum k-table"), TEMPERATURES)
    assert sorted(key[:2] for key in tables) == [(band, number) for band in range(1, NBAND + 1) for number in range(1, len(pairs) + 1)]
    for (band, number, terms), table in tables.items():
        pair, nu = pairs[number - 1], np.linspace(edges[band], edges[band - 1], 2000)
        for temperature, coefficients in zip(TEMPERATURES, table.reshape(terms, -1).T, strict=True):
            k = absorption[pair](nu, temperature)
            if not k.any():
                assert not coefficients.any()
                continue
            for depth in (0.1,) if pair == "H2O-H2O" else (0.1, 1):  # mean optical depth
                amount = depth / k.mean()
                want = band_transmission(nu * 100, k, temperature, amount)
                got = np.dot(weights[band, number], np.exp(-coefficients * amount))
                # The k-terms of steam follow the order of its lines, so they hold for thin gas only
                assert got == pytest.approx(want, abs=0.06 if pair == "H2O-H2O" else 0.002), (pair, band, temperature)


@needs_socrates
@pytest.mark.parametrize("name", ["He_lbl", "XY_lbl", "H2-XY_cia"])
def test_fit_from_another_program(name, short_path, monkeypatch, caplog):
    """A fit that this program does not write stops the run before any file changes."""
    gases, pairs = SETS["with helium"]
    prepare_set(gases, pairs, short_path, monkeypatch, caplog)
    files = [short_path / f"t_{part}.sf_k" for part in (name, "CO2_lbl")]
    for path in files:
        path.write_text("fit")
    with pytest.raises(ValueError, match="does not write") as error:
        make.main("t", NBAND, gases, jobs=1)
    assert str(files[0]) in str(error.value) and str(files[1]) not in str(error.value)
    assert [path.read_text() for path in files] == ["fit", "fit"]


@needs_socrates
def test_dry_set_after_a_wet_one(short_path, monkeypatch, caplog):
    """The file of a dry set has no droplets of an earlier set with steam; the fits of the name t_more stay."""
    gases, pairs = SETS["without hydrogen"]
    prepare_set(gases, pairs, short_path, monkeypatch, caplog)
    old = [short_path / f"t_{part}" for part in ("droplet.sct", "H2O_lbl.sf_k", "H2O_lbl.sf_k.nc", "H2O-H2O_cia.sf_k")]
    others = [short_path / f"t_more_{part}" for part in ("droplet.sct", "He_lbl.sf_k", "H2-H2_cia.sf_k")]
    droplets = "Parametrized scattering data for droplets."
    assert droplets in Path(make.main("t", NBAND, gases, jobs=1)).read_text() and all(path.exists() for path in old)
    for path in others:
        path.write_text("fit")
    assert droplets not in Path(make.main("t", NBAND, ["CO2", "N2"], jobs=1)).read_text()
    assert not any(path.exists() for path in old) and all(path.read_text() == "fit" for path in others)
    (short_path / "t_N2.nc").unlink()
    with pytest.raises(FileNotFoundError, match="t_N2.nc"):
        make.main("t", NBAND, ["CO2", "N2"], jobs=1)
    assert (short_path / "t_CO2_lbl.sf_k").exists()  # without its input the run stops before the cleanup


def test_name_with_brackets(tmp_path, monkeypatch):
    """Brackets in the name are no pattern: the fit of a[1] is found, and that of a1 stays. A copy with another ending is no fit."""
    monkeypatch.setitem(utils.dirs, "output", str(tmp_path))
    for name in ("a[1]_He_lbl.sf_k", "a1_He_lbl.sf_k", "a_He_lbl.sf_k.old.sf_k"):
        (tmp_path / name).write_text("fit")
    make.remove_old_fits("a")
    with pytest.raises(ValueError, match=r"a\[1\]_He_lbl"):
        make.remove_old_fits("a[1]")
