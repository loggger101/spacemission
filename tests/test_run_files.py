# -*- coding: utf-8 -*-
"""loading.py, checking.py and writing.py: the run around the model, apart from it."""
import os
import subprocess
import sys
import types

import pandas as pd
import pytest

from spacemission import calc, checking, writing

ROWS = [{"designation": "433", "profit_usd": -1.5, "viable": False},
        {"designation": "2018 DT", "profit_usd": 2.0, "viable": True}]


def test_none_of_them_needs_the_model():
    """`import spacemission.calc` prints banners and picks an engine; a program
    that only reads the tables, or a result, should do neither."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(calc.__file__)))
    said = subprocess.run(
        [sys.executable, "-c", "import sys, spacemission.loading, spacemission.checking,"
         " spacemission.writing; print(sorted(m for m in sys.modules"
         " if m in ('spacemission.calc', 'spacemission.trajectory', 'es_core')))"],
        capture_output=True, text=True, cwd=root)
    assert said.stdout.strip() == "[]", said.stdout + said.stderr


def test_there_is_one_list_of_warnings():
    """The manifest reads the one `_warn` writes, whichever file the warning is in."""
    assert calc._WARNINGS is checking._WARNINGS is writing._WARNINGS
    assert calc._warn is checking._warn is writing._warn


class Engine:
    """An es_core that says it was asked, and leaves the work to pandas."""

    def __init__(self):
        """Asked nothing yet."""
        self.asked = []

    def records_columns(self, results):
        """None is es_core's own answer for rows it cannot build."""
        self.asked.append(("frame", len(results)))

    def write_csv(self, path, names, columns, rows, end):
        """The file, as short as a test needs it."""
        self.asked.append(("csv", rows, end))
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("by the engine")


@pytest.fixture
def engine(monkeypatch):
    """The model with that engine in place of its own."""
    fake = Engine()
    monkeypatch.setattr(calc, "_ES_CORE", fake)
    return fake


def test_the_engine_calc_has_builds_the_result(engine, tmp_path):
    """The harnesses replace `calc._ES_CORE` after the import, so it is read at each call."""
    frame = calc._records_frame(ROWS)
    pd.testing.assert_frame_equal(frame, pd.DataFrame(ROWS))
    assert calc.write_stage4_csv(frame, str(tmp_path / "a.csv")) == "es_core"
    assert engine.asked == [("frame", 2), ("csv", 2, "\r\n")]


@pytest.mark.parametrize("off", [
    {"_NATIVE_FRAME_BUILD": False, "_NATIVE_CSV": False}, {"_ES_CORE": None}])
def test_calcs_switches_say_pandas(engine, tmp_path, monkeypatch, off):
    """They stayed in calc, beside the rest, and reach the code that left it."""
    for name, value in off.items():
        monkeypatch.setattr(calc, name, value)
    frame = calc._records_frame(ROWS)
    pd.testing.assert_frame_equal(frame, pd.DataFrame(ROWS))
    path = tmp_path / "a.csv"
    assert calc.write_stage4_csv(frame, str(path)) == "pandas"
    assert path.read_bytes() == (b"designation,profit_usd,viable\r\n433,-1.5,False\r\n"
                                 b"2018 DT,2.0,True\r\n")
    assert engine.asked == []


def test_a_mismatched_destination_is_a_warning_and_a_match_says_where(capsys):
    """`destination_check` is handed calc's lookup, which has the label."""
    calc._WARNINGS.clear()
    tables = {"minerals": pd.DataFrame({"delivery_destination": ["geo"]})}
    config = types.SimpleNamespace(delivery_destination="geo")
    calc.destination_check(tables, config, calc.delivery_architecture)
    assert calc.DELIVERY_ARCHITECTURES["geo"]["label"] in capsys.readouterr().out
    assert not calc._WARNINGS
    config.delivery_destination = "leo"
    calc.destination_check(tables, config, calc.delivery_architecture)
    assert [said["code"] for said in calc._WARNINGS] == ["destination_mismatch"]
    calc._WARNINGS.clear()


def test_a_body_is_found_by_its_number_or_name_as_written():
    frame = pd.DataFrame({"designation": ["1 (A)", "433"], "name": ["Ceres", None],
                          "viable": [False, True], "profit_usd": [1.0, 2.0]})
    assert list(calc.lookup_asteroid(frame, "1 (a").index) == [0]
    assert list(calc.lookup_asteroid(frame, "CERES").index) == [0]
    assert list(calc.filter_viable(frame).index) == [1]
    assert list(calc.top_profitable(frame, 1).index) == [1]
