# -*- coding: utf-8 -*-
"""Every warning the model prints is kept with its result."""
import ast
import glob
import json
import os
import types

import pandas as pd
import pytest

import spacemission
from spacemission import calc

MODEL = sorted(glob.glob(os.path.join(os.path.dirname(calc.__file__), "*.py")))
# These stop the run, and a run that stops writes no result to say it beside.
STOPS = {"phase_price_check", "build_profitability_catalog"}


def bare(source):
    """[(function, first words)] of every WARN or FAIL printed without `_warn`."""
    found = []
    for function in ast.walk(ast.parse(source)):
        if not isinstance(function, ast.FunctionDef):
            continue
        for call in ast.walk(function):
            if isinstance(call, ast.Call) and getattr(call.func, "id", "") == "print":
                text = "".join(part.value for argument in call.args
                               for part in ast.walk(argument)
                               if isinstance(part, ast.Constant) and isinstance(part.value, str))
                if text.split()[:1] in (["WARN"], ["FAIL"]):
                    found.append((function.name, text.split()[0]))
    return found


@pytest.fixture(autouse=True)
def none_said():
    """Each test starts with no warning, and leaves none to the next."""
    calc._WARNINGS.clear()
    yield
    calc._WARNINGS.clear()


def test_no_warning_is_printed_and_forgotten():
    found = []
    for path in MODEL:
        with open(path, encoding="utf-8") as fh:
            found += bare(fh.read())
    assert {name for name, _word in found} == STOPS
    assert {word for _name, word in found} == {"FAIL"}


def test_a_forgotten_one_is_found():
    """The search above, given one of each shape the model has."""
    assert bare("def f():\n    print(f'\\n     WARN  {n} rows')") == [("f", "WARN")]
    assert bare("def f():\n    print( '     FAIL   x '\n 'y')") == [("f", "FAIL")]
    assert bare("def f():\n    print('     OK  no WARN here')") == []


def test_a_warning_is_printed_as_written_and_kept_on_one_line(capsys):
    calc._warn("a_code", "\n     WARN  two things:", "          * one", "          * two")
    assert capsys.readouterr().out == "\n     WARN  two things:\n          * one\n          * two\n"
    assert calc._WARNINGS == [{"code": "a_code", "text": "two things: * one * two"}]


def test_the_manifest_carries_them_and_the_tables(tmp_path):
    calc._warn("a_code", "WARN said")
    path = tmp_path / "profitability_catalog.csv"
    path.write_text("pipeline_version,catalog_date\n1,2\n")
    frame = pd.DataFrame({"pipeline_version": ["1"], "catalog_date": ["2"]})
    calc.write_result_manifest(str(path), frame, {"a.csv": {"bytes": 3}}, None)
    said = json.loads((tmp_path / "profitability_catalog.manifest.json").read_text())
    assert said["warnings"] == [{"code": "a_code", "text": "said"}]
    assert said["inputs"] == {"a.csv": {"bytes": 3}}
    assert said["file"]["rows"] == 1


@pytest.mark.parametrize("ran, said", [
    (types.SimpleNamespace(__version__="1.2.3", SOURCE="0123456789abcdef"),
     {"version": "1.2.3", "source": "0123456789abcdef"}),
    (None, None)], ids=["rust", "python"])
def test_the_manifest_says_which_rust_engine_ran(tmp_path, ran, said):
    """None when the Python did, whatever is installed; `engine_*` is this package."""
    path = tmp_path / "profitability_catalog.csv"
    path.write_text("pipeline_version,catalog_date\n1,2\n")
    frame = pd.DataFrame({"pipeline_version": ["1"], "catalog_date": ["2"]})
    calc.write_result_manifest(str(path), frame, {}, ran)
    wrote = json.loads((tmp_path / "profitability_catalog.manifest.json").read_text())
    assert wrote["rust_engine"] == said
    assert wrote["engine_version"] == spacemission.__version__


def test_the_manifest_is_written_after_the_last_warning():
    """It would miss the ones about the finished table, which are most of them."""
    with open(calc.__file__, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    build = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
                 and node.name == "build_profitability_catalog")
    lines = {name: [call.lineno for call in ast.walk(build) if isinstance(call, ast.Call)
                    and getattr(call.func, "id", "") == name]
             for name in ("write_result_manifest", "_evaluate_in_parallel")}
    lines["report_choices"] = [call.lineno for call in ast.walk(build) if isinstance(call, ast.Call)
                               and getattr(call.func, "attr", "") == "report_choices"]
    (written,), (chose,) = lines["write_result_manifest"], lines["report_choices"]
    assert written > chose > max(lines["_evaluate_in_parallel"])
    assert not [call for call in ast.walk(build) if isinstance(call, ast.Call)
                and call.lineno > written and getattr(call.func, "id", "") == "_warn"]
