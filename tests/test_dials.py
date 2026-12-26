# -*- coding: utf-8 -*-
"""dials.py offers settings that exist, with defaults inside what it offers."""
import dataclasses

import pytest

import spacemission.calc as calc
from spacemission import dials

FIELDS = {field.name: field.default for field in dataclasses.fields(calc.CalcConfig)}


def problems(groups, bounds, choices, paths):
    """What is wrong with a description of the settings, as sentences."""
    grouped = [name for _title, _blurb, names in groups for name in names]
    named = grouped + list(bounds) + list(choices) + list(paths)
    bad = ["%s is not a setting" % name for name in named if name not in FIELDS]
    bad += ["%s is on the front page twice" % name
            for name in sorted(set(grouped)) if grouped.count(name) > 1]
    bad += ["%s has no words or no settings" % title
            for title, blurb, names in groups if not (title and blurb and names)]
    bad += ["%s is a path and on the front page" % name for name in grouped if name in paths]
    for name, (low, high, step) in bounds.items():
        if not low <= FIELDS.get(name, low) <= high or not 0 < step <= high - low:
            bad.append("%s defaults to %r, outside %r" % (name, FIELDS[name], (low, high, step)))
        if isinstance(FIELDS.get(name), int) and "float" not in calc.CalcConfig.__annotations__[
                name].__name__ and not all(isinstance(n, int) for n in (low, high, step)):
            bad.append("%s is a whole number and its limits are not" % name)
    bad += ["%s defaults to %r, which is not offered" % (name, FIELDS[name])
            for name, offered in choices.items()
            if offered is not None and FIELDS.get(name) not in offered]
    return bad


def test_the_settings_it_offers_exist_and_start_inside_their_limits():
    assert problems(dials.GROUPS, dials.BOUNDS, dials.CHOICES, dials.PATHS) == []


GROUP = ("Title", "What it decides.", ["eval_row_cap"])


@pytest.mark.parametrize("wrong, said", [
    (dict(groups=[("T", "b", ["no_such_dial"])]), "no_such_dial is not a setting"),
    (dict(bounds={"no_such_dial": (0, 1, 1)}), "no_such_dial is not a setting"),
    (dict(choices={"no_such_dial": None}), "no_such_dial is not a setting"),
    (dict(paths=("no_such_file",)), "no_such_file is not a setting"),
    (dict(groups=[GROUP, GROUP]), "eval_row_cap is on the front page twice"),
    (dict(groups=[("T", "", ["eval_row_cap"])]), "T has no words or no settings"),
    (dict(groups=[("T", "b", [])]), "T has no words or no settings"),
    (dict(groups=[("T", "b", ["input_dir"])], paths=("input_dir",)),
     "input_dir is a path and on the front page"),
    (dict(bounds={"max_fleet_ships": (1, 63, 1)}), "max_fleet_ships defaults to 64, outside"),
    (dict(bounds={"max_fleet_ships": (1, 500, 0)}), "max_fleet_ships defaults to 64, outside"),
    (dict(bounds={"max_fleet_ships": (1, 500, 0.5)}), "max_fleet_ships is a whole number"),
    (dict(choices={"selection_objective": ["profit"]}), "selection_objective defaults to"),
])
def test_a_wrong_description_is_found(wrong, said):
    given = dict(dict(groups=[GROUP], bounds={}, choices={}, paths=()), **wrong)
    found = problems(**given)
    assert len(found) == 1 and found[0].startswith(said), found


def test_the_choices_it_leaves_to_others_are_the_ones_named():
    """None is an answer a screen has to fill in itself, so each is listed here."""
    assert {name for name, offered in dials.CHOICES.items() if offered is None} == {
        "delivery_destination", "market_model", "candidate_vehicles", "candidate_propellants"}
