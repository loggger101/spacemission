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
import os
import re

import pytest

import spacemission
import spacemission.calc as calc
from spacemission import _runtime, dials, ready, trajectory

ECONOMICSPACE = (
    "A_MARS_AU", "CONFIG", "CalcConfig", "DELIVERY_ARCHITECTURES", "MARKET_MODELS",
    "build_profitability_catalog", "preview", "stamp_check",
)

SPACESHEET = (
    "DEFAULT_FAIRING_VOLUME_M3", "DELIVERY_ARCHITECTURES", "FRACTION_TO_MINERAL",
    "RARE_METAL_ELEMENTS", "_DAMP_EXTRA_PASSES", "_DAMP_MIN_STEP", "_DAMP_MOST_PASSES",
    "_EXACT_REPAIRS", "_G_SI", "_INSEPARABLE", "_LAST_AIM",
    "_LOAD_RESIZE_TRIES", "_PHASE_MARKET_ALIAS", "_RESIDUAL_PHASE",
    "_fleet_refinement_cached", "_load_csv", "_market_mode", "_ops_value",
    "_programme_ladder_cached", "window_phasing_au", "G0_M_S2",
    "asteroid_refinery",        # its `__module__` is how the page finds cargo.py
)

# The orbital constants its page cites by the line they are assigned on, in
# `spacemission.trajectory` since 0.2.0 (MODEL_CONSTANTS there).
SPACESHEET_ORBITS = (
    "A_MARS_AU", "DV_AEROBRAKE_TRIM_KM_S", "DV_LEO_DEORBIT_KM_S",
    "DV_MARS_POWERED_DESCENT_KM_S", "DV_MARS_RETROPROP_KM_S",
    "DV_NRHO_INSERTION_KM_S", "DV_NRHO_TO_LUNAR_SURFACE_KM_S",
    "MU_EARTH_KM3_S2", "MU_MARS_KM3_S2", "R_GEO_KM", "R_LEO_KM",
    "R_MARS_1SOL_APOAPSIS_KM", "R_MARS_1SOL_PERIAPSIS_KM", "R_MARS_PARK_KM",
    "R_MOON_ORBIT_KM", "V_EARTH_KM_S", "_A_GEO_AEROCAPTURE_KM",
    "_COS_ECLIPTIC_TILT", "_R_ENTRY_INTERFACE_KM",
)

SPACERUNS = ("_ES_CORE", "_ES_LADDER", "_ES_LOOP", "_NATIVE_FRAME",
             "_NATIVE_LOOP", "_RUST_STATUS", "build_profitability_catalog")

# Settings those repositories, or economicspace's command line and banner,
# name one by one.  Its dashboard draws every field there is, so a new one
# needs no line here and a comment above it (check_docs.py).
SETTINGS = (
    "apply_wacc_compounding", "asteroid_catalog_file", "composition_file",
    "contingency_fraction",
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

# What economicspace's dashboard draws its Stage 4 page from, what its launcher
# asks before a run, and what its adapter, its tests and its pin check use of
# `spacemission._runtime`.
DIALS = ("BOUNDS", "CHOICES", "GROUPS", "PATHS")
READY = ("inputs", "mismatch", "priced_for", "unusable")
RUNTIME = ("DEFAULT_OUTPUT_DIR", "application_commit", "owner", "register")


@pytest.mark.parametrize("reader, module, names", [
    ("economicspace", calc, ECONOMICSPACE),
    ("spacesheet", calc, SPACESHEET),
    ("spacesheet", trajectory, SPACESHEET_ORBITS),
    ("spaceruns", calc, SPACERUNS),
    ("economicspace's adapter", _runtime, RUNTIME),
    ("economicspace's dashboard", dials, DIALS),
    ("economicspace's launcher", ready, READY),
])
def test_every_name_a_reader_uses_still_exists(reader, module, names):
    missing = [name for name in names if not hasattr(module, name)]
    assert not missing, "%s reads these: %s" % (reader, ", ".join(missing))


def test_every_setting_they_name_still_exists():
    fields = {field.name for field in dataclasses.fields(calc.CalcConfig)}
    assert set(SETTINGS) - fields == set()


def test_the_stamp_is_a_literal_in_the_source():
    """spaceruns compares a cell's stamp with the source without importing it.

    It opens `settings.py` beside `__init__.py`, where the settings are since
    0.2.0; economicspace's dashboard and spacesheet open it for the comments.
    """
    assert os.path.basename(inspect.getsourcefile(calc.CalcConfig)) == "settings.py"
    found = re.findall(r'^    pipeline_version: str = "([\d.]+)"$',
                       inspect.getsource(calc.CalcConfig), re.M)
    assert found == [calc.CalcConfig.pipeline_version]


def test_the_progress_line_is_the_one_the_dashboard_reads():
    """economicspace's `ui.py` sizes its bar with this expression, `_COUNT_RE`.

    Reworded, the line still prints and the bar stops moving, with no error.
    """
    line, = re.findall(r'print\(f"(.*) evaluated ', inspect.getsource(calc))
    shown = line.format(i=1234, n=1596882) + " evaluated"
    found = re.search(r"([\d,]+)\s*/\s*([\d,]+)\s+evaluated", shown)
    assert found and found.groups() == ("1,234", "1,596,882")


def test_the_package_version_is_a_tag():
    assert re.fullmatch(r"\d+\.\d+\.\d+", spacemission.__version__)


def test_the_engine_version_is_a_tag():
    """economicspace's `verify_docs.py` holds its `requirements-rust.txt` to it."""
    assert re.fullmatch(r"\d+\.\d+\.\d+", spacemission.ES_CORE_VERSION)
