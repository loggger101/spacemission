# -*- coding: utf-8 -*-
"""ready.py: what a run is refused for, what it is warned of, and what its manifest records."""
import csv
import hashlib
import json
import os
import re
import types

import pytest

from spacemission import calc, cargo, checking, loading, ready, trajectory, writing

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "table_columns.json"), encoding="utf-8") as fh:
    TABLES = {field: names.split() for field, names in json.load(fh).items()}


STAMPS = ("catalog_date", "pipeline_version")


@pytest.fixture
def desk(tmp_path):
    """Every table with every column and one row, priced for cislunar; its config."""
    config = types.SimpleNamespace(input_dir=str(tmp_path), delivery_destination="cislunar",
                                   transportation_subdir="transportation",
                                   composition_file=calc.CONFIG.composition_file,
                                   **{field: getattr(calc.CONFIG, field) for field in TABLES})
    (tmp_path / "transportation").mkdir()
    for field, path, _stage in ready.inputs(config):
        write(path, TABLES[field], field)
    return config


@pytest.fixture
def split(desk):
    """The same tables, with the catalog as a release cuts it: each body's
    `comp_class`, and what that class is made of once, in a table beside it."""
    whole = TABLES["asteroid_catalog_file"]
    write(path_of(desk, "asteroid_catalog_file"),
          [name for name in whole if name not in ready.COMPOSITION], "asteroid_catalog_file")
    write(os.path.join(desk.input_dir, desk.composition_file),
          ["comp_class", *ready.COMPOSITION, *STAMPS], "composition_file")
    return desk


def write(path, columns, field, **cells):
    """One table: a cell is its column's name unless given, and the cost rows are ready.ROWS."""
    cells.setdefault("delivery_destination", "cislunar")
    rows = [dict(cells, category=row) for row in ready.ROWS] \
        if field == "operational_costs_file" else [cells]
    with open(path, "w", encoding="utf-8", newline="") as fh:
        out = csv.writer(fh)
        out.writerow(columns)
        out.writerows([[row.get(name, name) for name in columns] for row in rows])


def path_of(config, field):
    """Where one table is."""
    return next(path for name, path, _stage in ready.inputs(config) if name == field)


def test_good_tables_are_neither_refused_nor_warned_of(desk):
    """The other tests each spoil one thing."""
    assert ready.unusable(desk) == [] == ready.gaps(desk)
    assert ready.mismatch(desk) is None


def test_a_split_catalog_is_as_good(split):
    assert [field for field, _path, _stage in ready.inputs(split)][:2] == [
        "asteroid_catalog_file", "composition_file"]
    assert ready.unusable(split) == [] == ready.gaps(split)


def test_a_whole_catalog_wants_no_table(desk):
    """Not even one that is there: a leftover, whose compositions it does not use."""
    write(os.path.join(desk.input_dir, desk.composition_file), ["comp_class"], "composition_file")
    assert len(ready.inputs(desk)) == 6
    assert ready.unusable(desk) == [] == ready.gaps(desk)


def test_an_older_catalog_is_not_taken_for_a_split_one(desk):
    """It has a class and some compositions on every row, and lacks a later column."""
    write(path_of(desk, "asteroid_catalog_file"),
          [name for name in TABLES["asteroid_catalog_file"] if name != "comp_phases_detailed"],
          "asteroid_catalog_file")
    assert ready.unusable(desk) == []
    assert [what for _name, what, _does in ready.gaps(desk)] == ["comp_phases_detailed"]


# ---------------------------------------------------------------- the list itself
def named(source, columns):
    """The columns a source text quotes."""
    return [name for name in columns if re.search("[\"']%s[\"']" % re.escape(name), source)]


@pytest.mark.parametrize("field", sorted(TABLES))
def test_the_list_is_what_the_model_names(field):
    """Both ways: a column it starts to read, and one it stops reading."""
    source = ""
    for module in (calc, loading, checking, writing, trajectory, cargo):
        with open(module.__file__, encoding="utf-8") as fh:
            source += fh.read()
    assert ready.READS[field] == named(source, TABLES[field])


def test_a_column_the_model_starts_to_read_is_found():
    """The comparison above, given one that the list has not got."""
    assert named('row.get("is_pha")', TABLES["asteroid_catalog_file"]) == ["is_pha"]


def test_every_consequence_is_of_a_column_on_the_list():
    for field, said in ready.WITHOUT.items():
        assert set(said) <= set(ready.READS[field])


# ---------------------------------------------------------------- warned of
@pytest.mark.parametrize("field, column", [
    (field, column) for field in ready.READS for column in ready.READS[field]])
def test_each_column_is_missed_by_name(desk, field, column):
    """Sixteen of them moved the answer and said nothing, before this list."""
    path = path_of(desk, field)
    write(path, [name for name in TABLES[field] if name != column], field)
    found = ready.gaps(desk)
    assert [(name, what) for name, what, _does in found] == [(os.path.basename(path), column)]
    assert found[0][2] == ready.WITHOUT.get(field, {}).get(column, ready.UNKNOWN)


# ------------------------------------------------ what a destination's prices leave out
def priced(desk, destination, without):
    """The desk's price table, for `destination`, without some columns."""
    write(path_of(desk, "mineral_catalog_file"),
          [name for name in TABLES["mineral_catalog_file"] if name not in without],
          "mineral_catalog_file", delivery_destination=destination)
    desk.delivery_destination = destination


@pytest.mark.parametrize("destination", sorted(ready.LEAVES_OUT))
def test_what_a_destination_leaves_out_is_not_missing(desk, destination, capsys):
    """Every earth_surface run was called stale from 0.2.0 to 0.4.0, and
    spaceruns archives no result that is."""
    priced(desk, destination, ready.LEAVES_OUT[destination])
    assert ready.gaps(desk) == []
    checking.schema_check(desk)
    assert "STALE" not in capsys.readouterr().out


@pytest.mark.parametrize("destination", sorted(calc.DELIVERY_ARCHITECTURES))
def test_a_destination_is_excused_nothing_else(desk, destination):
    """Each of those columns elsewhere, and any other column there."""
    excused = ready.LEAVES_OUT.get(destination, ())
    for column in ready.READS["mineral_catalog_file"]:
        if column == "delivery_destination":
            continue
        priced(desk, destination, [column])
        assert [what for _name, what, _does in ready.gaps(desk)] == (
            [] if column in excused else [column])


def test_a_table_that_names_no_destination_is_excused_nothing(desk):
    """Not by the run's own destination: the prices may be for another."""
    left_out = ready.LEAVES_OUT["earth_surface"]
    priced(desk, "earth_surface", [*left_out, "delivery_destination"])
    assert {what for _name, what, _does in ready.gaps(desk)} == {
        *left_out, "delivery_destination"}


def test_what_is_left_out_is_of_a_destination_and_a_column_there_is():
    """An entry that matches nothing would excuse something later."""
    assert set(ready.LEAVES_OUT) <= set(calc.DELIVERY_ARCHITECTURES)
    for columns in ready.LEAVES_OUT.values():
        assert columns and set(columns) <= set(ready.READS["mineral_catalog_file"])


@pytest.mark.parametrize("column", ready.READS["asteroid_catalog_file"])
def test_each_column_of_a_split_catalog_is_missed_from_its_own_file(split, column):
    told = column in ready.COMPOSITION
    field = "composition_file" if told else "asteroid_catalog_file"
    path = path_of(split, field)
    write(path, [name for name in ready._columns(path) if name != column], field)
    assert [(name, what) for name, what, _does in ready.gaps(split)] == [
        ("catalog_composition.csv" if told else "asteroid_catalog.csv", column)]
    assert ready.gaps(split)[0][2] == ready.WITHOUT["asteroid_catalog_file"].get(
        column, ready.UNKNOWN)                      # as of a whole catalog


@pytest.mark.parametrize("row", sorted(ready.ROWS))
def test_each_cost_row_is_missed_by_name(desk, row, monkeypatch):
    """A figure in that table is a row, so no column shows it is gone."""
    others = {name: does for name, does in ready.ROWS.items() if name != row}
    with monkeypatch.context() as patch:
        patch.setattr(ready, "ROWS", others)
        path = path_of(desk, "operational_costs_file")
        write(path, TABLES["operational_costs_file"], "operational_costs_file")
    assert ready.gaps(desk) == [(os.path.basename(path), "[%s]" % row, ready.ROWS[row])]


def test_the_model_says_what_is_missing_and_keeps_it(desk, capsys):
    """In words a log is searched for, and in the list its manifest gets."""
    calc._WARNINGS.clear()
    calc.schema_check(desk)
    assert not calc._WARNINGS and not capsys.readouterr().out
    write(path_of(desk, "propellants_file"),
          [name for name in TABLES["propellants_file"] if name != "tank_kg_per_L"],
          "propellants_file")
    calc.schema_check(desk)
    said = capsys.readouterr().out
    assert "is STALE - 1 " in said and "propellants.csv: tank_kg_per_L" in said and said.isascii()
    assert [entry["code"] for entry in calc._WARNINGS] == ["stale_tables"]
    assert calc._WARNINGS[0]["text"].startswith("The input is STALE")


# ---------------------------------------------------------------- refused
@pytest.mark.parametrize("field", sorted(TABLES))
@pytest.mark.parametrize("spoil, why", [
    (os.remove, "is not there"),
    (lambda path: open(path, "w").close(), "has no rows"),
    (lambda path: open(path, "w").write("name,value\r\n"), "has no rows"),
    (lambda path: open(path, "wb").write(b"name\r\nir\xffon\r\n"), "cannot be read"),
])
def test_a_table_no_run_can_start_on(desk, field, spoil, why):
    """Named with the stage that writes it, unless that stage is about to."""
    path = path_of(desk, field)
    spoil(path)
    (found,) = ready.unusable(desk)
    assert found[0] == path and found[2].startswith(why)
    assert found[1] == {"asteroid_catalog_file": 1, "mineral_catalog_file": 2}.get(field, 3)
    assert ready.unusable(desk, stages=[found[1]]) == []


@pytest.mark.parametrize("spoil, why", [
    (os.remove, "is not there"),
    (lambda path: open(path, "w").close(), "has no rows"),
    (lambda path: open(path, "wb").write(b"comp_class\r\nir\xffon\r\n"), "cannot be read"),
])
def test_a_split_catalog_is_not_flown_without_its_table(split, spoil, why):
    """Every body would be made of nothing."""
    path = path_of(split, "composition_file")
    spoil(path)
    (found,) = ready.unusable(split)
    assert found[:2] == (path, 1) and found[2].startswith(why)
    assert ready.unusable(split, stages=[1]) == []


@pytest.mark.parametrize("stamp", STAMPS)
def test_a_table_of_another_build_is_refused(split, stamp):
    path = path_of(split, "composition_file")
    write(path, ready._columns(path), "composition_file", **{stamp: "another"})
    (found,) = ready.unusable(split)
    assert found == (path, 1, "is not this catalog's: its %s is another, the catalog's %s"
                     % (stamp, stamp))


@pytest.mark.parametrize("rows, why", [(b"", "has no rows"), (b"ir\xffon\r\n", "cannot be read")])
def test_a_split_catalog_without_a_first_row_is_named_once(split, rows, why):
    """Its table cannot be compared with it, and is not blamed."""
    path = path_of(split, "asteroid_catalog_file")
    head = ",".join(ready._columns(path)).encode() + b"\r\n"
    with open(path, "wb") as fh:
        fh.write(head + rows)
    (found,) = ready.unusable(split)
    assert found[:2] == (path, 1) and found[2].startswith(why)


@pytest.mark.parametrize("stamp, flown, says", [
    ("leo", "cislunar", "leo"),
    ("cislunar", "cislunar", None),
    ("Cislunar ", "cislunar", None),        # the model reads it as cislunar too
    ("cislunar", " CISLUNAR", None),
    ("", "cislunar", None),                 # says nothing: the model warns of it
])
def test_prices_for_another_destination(desk, stamp, flown, says):
    write(path_of(desk, "mineral_catalog_file"), TABLES["mineral_catalog_file"],
          "mineral_catalog_file", delivery_destination=stamp)
    desk.delivery_destination = flown
    assert ready.mismatch(desk) == says


def test_a_byte_order_mark_is_not_part_of_the_first_column(desk):
    """pandas drops it, so the model reads such a table."""
    path = path_of(desk, "mineral_catalog_file")
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        fh.write(text)
    assert ready.gaps(desk) == []


# ---------------------------------------------------------------- recorded
def beside(config, name, **said):
    """A release's manifest in the tables' folder."""
    with open(os.path.join(config.input_dir, name), "w", encoding="utf-8") as fh:
        json.dump(said, fh)


def digest(path):
    """sha256 of a file."""
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def test_the_record_says_what_each_table_is(desk):
    prices = path_of(desk, "mineral_catalog_file")
    found = ready.record(desk)
    assert len(found) == 6
    assert found[os.path.basename(prices)] == {
        "pipeline_version": "pipeline_version", "catalog_date": "catalog_date",
        "bytes": os.path.getsize(prices), "sha256": digest(prices)}
    assert "sha256" not in found["asteroid_catalog.csv"], "2.5 GB on a real run"
    json.dumps(found)


@pytest.mark.parametrize("change, release", [(0, "data-1"), (1, None)])
def test_a_catalogs_release_is_named_only_for_a_file_of_its_size(desk, change, release):
    """A cut-down catalog came from the release and is not it."""
    size = os.path.getsize(path_of(desk, "asteroid_catalog_file"))
    beside(desk, "catalog_manifest.json", release_tag="data-1",
           catalog_csv={"bytes": size + change, "sha256": "not looked at"})
    assert ready.record(desk)["asteroid_catalog.csv"].get("release") == release


def test_a_split_catalogs_files_are_named_too(split):
    """One release, and its manifest has a checksum for each."""
    table = path_of(split, "composition_file")
    beside(split, "catalog_manifest.json", release_tag="data-1",
           catalog_csv={"bytes": 1, "sha256": "the whole one"},
           working_csv={"bytes": os.path.getsize(path_of(split, "asteroid_catalog_file"))},
           files={"composition.csv": {"bytes": 2, "sha256": digest(table)}})
    found = ready.record(split)
    assert found["asteroid_catalog.csv"]["release"] == "data-1"
    assert found["catalog_composition.csv"]["release"] == "data-1"
    assert found["catalog_composition.csv"]["sha256"] == digest(table)
    assert "sha256" not in found["asteroid_catalog.csv"]
    write(table, ready._columns(table), "composition_file", comp_group="edited")
    assert "release" not in ready.record(split)["catalog_composition.csv"]


@pytest.mark.parametrize("layout", ["installed", "as published"])
@pytest.mark.parametrize("right", [True, False])
def test_a_price_tables_release_is_named_only_for_its_bytes(desk, layout, right):
    """Stage 2 writes the first beside its table; spaceruns reads the second."""
    path = path_of(desk, "mineral_catalog_file")
    entry = {"bytes": os.path.getsize(path), "sha256": digest(path) if right else "0" * 64}
    if layout == "installed":
        beside(desk, "mineral_value_manifest.json", release_tag="prices-1", **entry)
    else:
        beside(desk, "manifest.json", release_tag="prices-1",
               files={os.path.basename(path): entry})
    found = ready.record(desk)[os.path.basename(path)]
    assert found.get("release") == ("prices-1" if right else None)


@pytest.mark.parametrize("text", ["", "[1]", "{\"files\": 3}", "{"])
def test_a_manifest_that_cannot_be_read_names_nothing(desk, text):
    with open(os.path.join(desk.input_dir, "manifest.json"), "w") as fh:
        fh.write(text)
    assert all("release" not in entry for entry in ready.record(desk).values())
