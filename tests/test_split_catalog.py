# -*- coding: utf-8 -*-
"""A catalog with its compositions in a table of their own loads as the whole one does."""
import dataclasses

import pandas as pd
import pytest

from spacemission import calc

STAMPS = {"catalog_date": "2026-12-03", "pipeline_version": "1.13.0"}
# What each class is made of: text, a list as text, a number, and a blank.
KINDS = {
    "S": {"comp_group": "S-complex", "comp_minerals": "['Olivine', 'Troilite']",
          "comp_metal_fraction": 0.15, "comp_phases": '{"olivine": 0.5}',
          "comp_phases_detailed": '{"forsterite": 0.5}', "comp_notes": "one, two"},
    "Ch": {"comp_group": "C-complex", "comp_minerals": "['Water Ice']",
           "comp_metal_fraction": 0.1 + 0.2, "comp_phases": None,
           "comp_phases_detailed": None, "comp_notes": None},
}


def whole(kinds=("S", "Ch", "S", "S")):
    """A small catalog with every composition written out, as published before."""
    return pd.DataFrame([{"designation": str(n), "comp_class": kind,
                          "estimated_mass_kg": 1e9 + n, **KINDS[kind], **STAMPS}
                         for n, kind in enumerate(kinds)])


def cut(frame):
    """The two files AsteroidCatalog cuts from it."""
    told = list(KINDS["S"])
    table = frame[["comp_class", *told, *STAMPS]].drop_duplicates("comp_class")
    return frame.drop(columns=told), table


@pytest.fixture
def folder(tmp_path):
    """Every table but the catalog, with no more in each than loading needs."""
    (tmp_path / "transportation").mkdir()
    for name in ("mineral_value_catalog.csv", "transportation/launch_vehicles.csv",
                 "transportation/propellants.csv", "transportation/delta_v_segments.csv",
                 "transportation/operational_costs.csv"):
        (tmp_path / name).write_text("name\r\nx\r\n")
    return tmp_path


def load(folder, **files):
    """The bodies `load_all_catalogs` hands the model, from these catalog files."""
    for name, frame in files.items():
        frame.to_csv(folder / (name + ".csv"), index=False, lineterminator="\r\n")
    config = dataclasses.replace(calc.CONFIG, input_dir=str(folder))
    return calc.load_all_catalogs(config)["asteroids"]


@pytest.mark.parametrize("dials", [{}, {"model_detailed_phases": False},
                                   {"model_mineral_phases": False}])
def test_the_model_is_handed_the_same_bodies(folder, dials, monkeypatch):
    """Every column, type and value, whichever phase column a run keeps."""
    for name, value in dials.items():
        monkeypatch.setattr(calc.CONFIG, name, value)
    one = load(folder, asteroid_catalog=whole())
    small, table = cut(whole())
    two = load(folder, asteroid_catalog=small, catalog_composition=table)
    assert set(one) == set(two) and len(one) == 4
    pd.testing.assert_frame_equal(one, two[one.columns], check_exact=True)


def test_a_whole_catalog_is_not_read_twice(folder):
    """A table left beside it says something else, and is not asked."""
    _small, table = cut(whole())
    table["comp_group"] = "left over"
    got = load(folder, asteroid_catalog=whole(), catalog_composition=table)
    assert "left over" not in set(got["comp_group"])


def test_a_bodys_own_columns_are_its_own():
    """The table adds; it never answers for something the catalog says itself."""
    small, table = cut(whole())
    got = calc.with_composition(small, table.assign(designation="the class's"))
    assert list(got["designation"]) == ["0", "1", "2", "3"]


def test_a_missing_table_stops_the_load(folder):
    with pytest.raises(FileNotFoundError, match="catalog_composition.csv"):
        load(folder, asteroid_catalog=cut(whole())[0])


@pytest.mark.parametrize("spoil, says", [
    (lambda small, table: (small, table[table["comp_class"] != "Ch"]), "no composition for: Ch"),
    (lambda small, table: (small, table.assign(catalog_date="2026-01-01")), "catalog_date"),
    (lambda small, table: (small, table.assign(pipeline_version="1.18.0")), "pipeline_version"),
    (lambda small, table: (small.assign(comp_class=[None, "S", "S", "S"]), table),
     "no composition for: (nan|None)"),
])
def test_a_body_is_never_left_without_a_composition(spoil, says):
    """It would have been valued at nothing, and said nothing."""
    with pytest.raises(ValueError, match=says):
        calc.with_composition(*spoil(*cut(whole())))
