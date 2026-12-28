"""stage4.py: its flags, what it refuses, and that a harness's command line still works."""
import dataclasses
import os

import pandas as pd
import pytest

import stage4
from spacemission import calc

INPUTS = ("asteroid_catalog.csv", "transportation/launch_vehicles.csv",
          "transportation/propellants.csv", "transportation/delta_v_segments.csv",
          "transportation/operational_costs.csv")


@pytest.fixture
def desk(tmp_path, monkeypatch):
    """A folder of inputs priced for cislunar, and the config the model was handed."""
    folder = tmp_path / "work"
    for name in INPUTS:
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("a\n1\n")
    (folder / "mineral_value_catalog.csv").write_text(
        "commodity,delivery_destination\niron,cislunar\n")
    monkeypatch.setattr(calc, "CONFIG", dataclasses.replace(calc.CONFIG))
    ran = []

    def build(config):
        """Stands in for the model: keeps the config, returns no rows."""
        ran.append(config)
        return pd.DataFrame()

    monkeypatch.setattr(calc, "build_profitability_catalog", build)
    return folder, ran


@pytest.mark.parametrize("flags, field, wanted", [
    ([], "eval_row_cap", 400),
    ([], "use_beneficiation", False),
    ([], "optimise_programme_scale", False),
    (["--rows", "7"], "eval_row_cap", 7),
    (["--workers", "3"], "parallel_workers", 3),
    (["--preset", "standard"], "eval_row_cap", 20_000),
    (["--beneficiated"], "use_beneficiation", True),
    (["--preset", "full", "--raw", "--yes"], "use_beneficiation", False),
    (["--search"], "optimise_programme_scale", True),
    (["--preset", "full", "--no-search", "--yes"], "optimise_programme_scale", False),
    ([], "search_rig_size", False),
    (["--rig-search"], "search_rig_size", True),
    (["--preset", "full", "--no-rig-search", "--yes"], "search_rig_size", False),
    ([], "search_burn_time", False),
    (["--burn-search"], "search_burn_time", True),
    (["--preset", "full", "--no-burn-search", "--yes"], "search_burn_time", False),
    ([], "search_load", False),
    (["--load-search"], "search_load", True),
    (["--preset", "full", "--no-load-search", "--yes"], "search_load", False),
    (["--market-model", "elasticity"], "market_model", "elasticity"),
    (["--surplus-sales"], "sell_surplus_at_discount", True),
    (["--no-surplus-sales"], "sell_surplus_at_discount", False),
    (["--surplus-fraction", "0.25"], "surplus_price_fraction", 0.25),
    (["--reliability"], "model_reliability", True),
    (["--no-reliability"], "model_reliability", False),
    (["--learning-curve"], "model_learning_curve", True),
    (["--no-learning-curve"], "model_learning_curve", False),
    (["--cost-of-capital"], "apply_wacc_compounding", True),
    (["--no-cost-of-capital"], "apply_wacc_compounding", False),
])
def test_each_flag_reaches_its_field(desk, flags, field, wanted):
    """A flag that is parsed and set on nothing would leave a run that lies."""
    folder, ran = desk
    code = stage4.main(["--destination", "cislunar", "--output", str(folder)] + flags)
    assert code == 0
    assert getattr(ran[0], field) == wanted


def test_every_flag_is_in_the_list_above(desk):
    """So a new one cannot be added without saying what it sets."""
    tested = {mark.args[1][i][1] for mark in test_each_flag_reaches_its_field.pytestmark
              for i in range(len(mark.args[1]))}
    assert {field for field in stage4.FIELDS} == tested


def test_the_full_preset_is_the_defaults():
    """It is described as the model's own defaults."""
    declared = {f.name: f.default for f in dataclasses.fields(calc.CalcConfig)}
    assert stage4.PRESETS["full"] == {name: declared[name] for name in stage4.PRESETS["full"]}


def test_one_folder_is_read_and_written_as_run_pipeline_does(desk):
    """The harnesses pass --output alone."""
    folder, ran = desk
    assert stage4.main(["--destination", "cislunar", "--output", str(folder)]) == 0
    assert ran[0].input_dir == ran[0].output_dir == str(folder)


def test_inputs_can_be_somewhere_else(desk, tmp_path):
    """And the output folder is made."""
    folder, ran = desk
    out = tmp_path / "out"
    assert stage4.main(["--destination", "cislunar", "--inputs", str(folder),
                        "--output", str(out)]) == 0
    assert (ran[0].input_dir, ran[0].output_dir) == (str(folder), str(out))
    assert out.is_dir()


@pytest.mark.parametrize("inside", ["", "deeper"])
def test_an_economicspace_checkouts_live_folder_is_never_written(desk, tmp_path, capsys, inside):
    """Its profitability catalog is somebody's finished run."""
    folder, ran = desk
    (tmp_path / "economicspace").mkdir()
    (tmp_path / "economicspace" / "master.py").write_text("")
    live = tmp_path / "economicspace" / "asteroid_pipeline"
    folder.rename(live)
    code = stage4.main(["--destination", "cislunar", "--inputs", str(live),
                        "--output", str(live / inside)])
    assert code == 2 and not ran
    assert str(live) in capsys.readouterr().out


@pytest.mark.skipif(os.path.normcase("A") == "A", reason="here these are two folders")
def test_the_live_folder_by_another_case_is_the_live_folder(tmp_path):
    """Windows opens the same folder whatever the case it is typed in."""
    (tmp_path / "master.py").write_text("")
    typed = str(tmp_path / "Asteroid_Pipeline")
    assert stage4.live_folder(typed) == typed


def test_another_destinations_prices_are_refused_naming_both(desk, capsys):
    """The run would complete, and every profit in it would be meaningless."""
    folder, ran = desk
    assert stage4.main(["--destination", "geo", "--output", str(folder)]) == 2
    said = capsys.readouterr().out
    assert not ran and "cislunar" in said and "geo" in said


def test_a_missing_input_is_named(desk, capsys):
    """Before the catalog is loaded, not after."""
    folder, ran = desk
    (folder / "transportation" / "propellants.csv").unlink()
    assert stage4.main(["--destination", "cislunar", "--output", str(folder)]) == 2
    assert not ran and "propellants.csv" in capsys.readouterr().out


def test_stages_4_is_accepted_and_any_other_refused(desk, capsys):
    """So a command line written for run_pipeline.py still works here."""
    folder, ran = desk
    here = ["--destination", "cislunar", "--output", str(folder)]
    assert stage4.main(["--stages", "4"] + here) == 0
    with pytest.raises(SystemExit):
        stage4.main(["--stages", "24"] + here)
    assert "economicspace" in capsys.readouterr().err
    assert len(ran) == 1


def test_a_long_run_asks_first(desk, monkeypatch, capsys):
    """Refuses with nobody to ask, and says how to run it unattended."""
    folder, ran = desk

    def nobody(prompt):
        """No console."""
        raise EOFError

    monkeypatch.setattr("builtins.input", nobody)
    here = ["--destination", "cislunar", "--output", str(folder), "--rows", "0"]
    assert stage4.main(here) == 1
    assert not ran and "--yes" in capsys.readouterr().out
    assert stage4.main(here + ["--yes"]) == 0


@pytest.mark.parametrize("flags", [["--rows", "-5"], ["--surplus-fraction", "1.5"]])
def test_a_number_the_model_would_misread_is_refused(desk, flags):
    """A negative cap reads as every row but the last five."""
    folder, ran = desk
    with pytest.raises(SystemExit):
        stage4.main(["--destination", "cislunar", "--output", str(folder)] + flags)
    assert not ran
