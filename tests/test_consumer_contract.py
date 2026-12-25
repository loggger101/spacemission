# -*- coding: utf-8 -*-
"""The names other repositories read, declared here so removing one is loud.

economicspace pins a TAG of this package and runs it as its Stage 4: its
`modules/calc.py` puts `spacemission.calc` in its own place in `sys.modules`,
so every `master.<name>` of the model, its command line, its dashboard and its
checks read this module.  spacesheet re-derives a mission through the same
door and spaceruns runs the full catalogs through it.

A failure here does not mean the name must come back.  It means the change is
BREAKING for that reader: a minor version while this is 0.x, a line in
CHANGELOG.md, and the matching edit there first.

The lists are typed, not derived: reading them out of the readers would need
three repositories checked out, which CI does not have, and a check that skips
on every run is no check.  spacesheet's and spaceruns' halves are also in
economicspace's `verify_docs.py` (WORKSHEET_READS and RUNS_READS).
"""

import dataclasses
import inspect
import json
import re

import pytest

import check_docs
import spacemission
import spacemission.calc as calc
from spacemission import _runtime

ECONOMICSPACE = (
    "A_MARS_AU", "CONFIG", "CalcConfig", "DELIVERY_ARCHITECTURES", "MARKET_MODELS",
    "MEASURED_CELL_CALC", "MEASURED_CELL_ROWS", "MEASURED_CELL_SECONDS",
    "MEASURED_DEST_CALC", "MEASURED_DEST_SECONDS",
    "beneficiation_cost_ratio", "build_profitability_catalog",
    "dest_cost_span", "expected_cell_seconds", "measured_cell_provenance",
    "preview", "programme_search_cost_ratio", "stamp_check",
)

SPACESHEET = (
    "DEFAULT_FAIRING_VOLUME_M3", "DELIVERY_ARCHITECTURES", "FRACTION_TO_MINERAL",
    "RARE_METAL_ELEMENTS", "_DAMP_EXTRA_PASSES", "_DAMP_MIN_STEP",
    "_EXACT_REPAIRS", "_G_SI", "_INSEPARABLE", "_LAST_AIM",
    "_LOAD_RESIZE_TRIES", "_PHASE_MARKET_ALIAS", "_RESIDUAL_PHASE",
    "_fleet_refinement_cached", "_load_csv", "_market_mode", "_ops_value",
    "_programme_ladder_cached", "window_phasing_au",
)

SPACERUNS = ("_ES_CORE", "_ES_LADDER", "_ES_LOOP", "_NATIVE_FRAME",
             "_NATIVE_LOOP", "_RUST_STATUS", "build_profitability_catalog")

# Settings those repositories, or economicspace's command line and banner,
# name one by one.  Its dashboard draws every field there is, so a new one
# needs no line here and a comment above it (check_docs.py).
SETTINGS = (
    "apply_wacc_compounding", "asteroid_catalog_file", "contingency_fraction",
    "delivery_destination", "delta_v_segments_file", "eval_row_cap",
    "input_dir", "launch_vehicles_file", "market_model", "max_fleet_ships",
    "mineral_catalog_file", "model_learning_curve", "model_reliability",
    "model_tank_mass", "nre_amortization_missions", "operational_costs_file",
    "operational_propellants_only", "optimise_architecture_per_asteroid",
    "optimise_programme_scale", "output_dir", "output_filename",
    "parallel_workers", "pipeline_version", "propellants_file",
    "sell_surplus_at_discount", "surplus_price_fraction",
    "transportation_subdir", "use_beneficiation", "use_isru_return_propellant",
)

# What economicspace's adapter, its tests and its pin check use of
# `spacemission._runtime`.
RUNTIME = ("DEFAULT_OUTPUT_DIR", "SPACEVALUE_TAG", "application_commit", "owner", "register")


@pytest.mark.parametrize("reader, module, names", [
    ("economicspace", calc, ECONOMICSPACE),
    ("spacesheet", calc, SPACESHEET),
    ("spaceruns", calc, SPACERUNS),
    ("economicspace's adapter", _runtime, RUNTIME),
])
def test_every_name_a_reader_uses_still_exists(reader, module, names):
    missing = [name for name in names if not hasattr(module, name)]
    assert not missing, "%s reads these: %s" % (reader, ", ".join(missing))


def test_every_setting_they_name_still_exists():
    fields = {field.name for field in dataclasses.fields(calc.CalcConfig)}
    assert set(SETTINGS) - fields == set()


def test_the_stamp_is_a_literal_in_the_source():
    """spaceruns compares a cell's stamp with the source without importing it."""
    found = re.findall(r'^    pipeline_version: str = "([\d.]+)"$',
                       inspect.getsource(calc.CalcConfig), re.M)
    assert found == [calc.CalcConfig.pipeline_version]


def test_a_run_record_is_read_the_way_spaceruns_writes_it(tmp_path):
    """Its tests hold `record.json` to this reader; these are the keys it uses."""
    cell = {"calc_version": "1.50.0", "destination": "leo", "ore": "benef",
            "search": "off", "rc": 0, "wall_s": 12.5}
    (tmp_path / "record.json").write_text(json.dumps(
        {"done": [cell, dict(cell, ore="raw", wall_s=None), dict(cell, search="on", rc=1)]}))
    assert check_docs.timed_cells([str(tmp_path / "record.json")]) == {
        ("1.50.0", "leo", True, False): 12.5}


def test_the_package_version_is_a_tag():
    assert re.fullmatch(r"\d+\.\d+\.\d+", spacemission.__version__)
