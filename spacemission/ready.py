# -*- coding: utf-8 -*-
"""What Stage 4 reads, and whether a run on it can mean anything.

    unusable(config)   the tables a run would stop on: refuse it
    mismatch(config)   prices for another destination: refuse it
    gaps(config)       what an older table lacks: say so, and go on
    record(config)     which tables a result was made from, for its manifest

The one place that answers these.  `stage4.py`, economicspace's launcher and
the model itself all ask here.  Standard library only, and nothing imports the
model, so a launcher can ask before it loads either.  `config` is anything with
CalcConfig's names.
"""
import csv
import glob
import hashlib
import json
import os

# Every column the model names, by the setting that names the file.
# `tests/test_ready.py` holds this to the source, against the columns the
# tables have (tests/table_columns.json); `verify.py` holds those to the tables.
READS = {
    "asteroid_catalog_file": """
        designation name is_neo spectral_type diameter_km rotation_period_h
        eccentricity semi_major_axis_au inclination_deg estimated_mass_kg
        density_gcm3 comp_group comp_minerals comp_metal_fraction
        comp_silicate_fraction comp_carbon_fraction comp_ice_fraction comp_phases
        comp_phases_detailed comp_pgm_enrichment comp_makeup catalog_date
        pipeline_version
        """.split(),
    "mineral_catalog_file": """
        name density_gcm3 yields_json sold_as elements_json rock_products_json
        rock_plant_kwh_per_kg rock_plant_kg_per_yr_per_kg price_usd_per_kg
        terrestrial_price_usd_per_kg in_space_utility refining_kwh_per_kg
        price_before_processing_usd_per_kg value_route annual_market_kg market_id
        catalog_date pipeline_version delivery_destination
        """.split(),
    "launch_vehicles_file": """
        name operator status payload_leo_kg fairing_volume_m3 list_price_usd
        usd_per_kg_to_leo origin max_accel_g tanker_flights_for_escape country
        availability catalog_date pipeline_version
        """.split(),
    "propellants_file": """
        name type status restartable propellantless storage_class tank_kg_per_L
        isru_feed_kg_per_kg isru_feed_material dv_penalty_factor
        boiloff_pct_per_day isp_vac_s density_kg_per_L thruster_kg_per_n
        thruster_efficiency thrust_scaling isru_processing_wh_per_kg
        cost_usd_per_kg catalog_date pipeline_version
        """.split(),
    "delta_v_segments_file": ["catalog_date", "pipeline_version"],
    "operational_costs_file": ["category", "value", "catalog_date", "pipeline_version"],
}

# Those of the catalog's that are the same for every body of one class, and the
# column that says which class.
CLASS = "comp_class"
COMPOSITION = [name for name in READS["asteroid_catalog_file"] if name.startswith("comp_")]


def split(columns):
    """Whether a catalog with these columns keeps its compositions in a table of
    their own.  An older whole catalog can lack one of them; it never lacks all."""
    return CLASS in columns and not set(COMPOSITION) & set(columns)


# What a run becomes without a column, where that is known.  A flattering
# answer in each case, and until calc 1.11.0 a silent one.
_BY_PHASES = ("an asteroid is read by its detailed phases, and what they leave out, "
              "up to 40% of it, is sold as rock with no name")
_NO_SPLIT = "rock is never tried taken apart, whatever `refine_rock` says"
WITHOUT = {
    "asteroid_catalog_file": {"comp_makeup": _BY_PHASES},
    "mineral_catalog_file": {
        **dict.fromkeys(
            ("terrestrial_price_usd_per_kg", "in_space_utility"),
            "what a ship's fuel costs at its depot is unknown, and no ship flies again"),
        "sold_as": _BY_PHASES,
        "elements_json": "the manifest beside a result cannot say which elements a cargo is",
        **dict.fromkeys(("rock_products_json", "rock_plant_kwh_per_kg",
                         "rock_plant_kg_per_yr_per_kg"), _NO_SPLIT),
    },
    "propellants_file": {
        "tank_kg_per_L": "propellant tankage reverts to ZERO MASS - every tank flies free",
        "status": "the maturity gate cannot fire; development and concept rows may enter the search",
        "restartable": "solid motors are not excluded, and a solid cannot fire a return burn",
        "propellantless": "sails are not excluded and report an unbounded payload",
        "thruster_kg_per_n": "the electric stage is sized on POWER alone - micronewton devices "
                             "(PPT, electrospray, FEEP) fly as multi-tonne cargo tugs",
        "thruster_efficiency": "every electric thruster reverts to one shared 60% efficiency; "
                               "a PPT is really ~8% and needs ~9x the array",
        "isru_processing_wh_per_kg": "ISRU hydrolox is electrolysed and liquefied for FREE - "
                                     "no energy, no array, no plant",
    },
    "launch_vehicles_file": {
        "tanker_flights_for_escape": "orbital refuelling is not charged; a refuelled escape "
                                     "payload is priced at one launch",
        "origin": "non-Earth launch systems are not excluded, and their payload columns are "
                  "annual throughput",
    },
}
UNKNOWN = "the model reads it, and nothing else says it is missing"

# The columns a destination's price table never has, by the destination it says
# it is for.  They are not missing: nothing is repriced on Earth, so spacevalue
# writes no in-space columns there, and the model goes without (`loading.py`).
LEAVES_OUT = {
    "earth_surface": ("terrestrial_price_usd_per_kg", "in_space_utility",
                      "refining_kwh_per_kg", "price_before_processing_usd_per_kg",
                      "value_route"),
}

# The operational costs are one figure a ROW, so a figure an older table lacks
# is a missing row.  `_ops_value` has a default for each, silent and
# flattering; these are the ones whose default takes a term out of the model
# rather than nudging a price (v1.14.0).
ROWS = {
    "Eclipse / night-side dark fraction":
        "the processing plant is sized on a continuous draw - the sun never sets on the rig",
    "Energy storage usable specific energy":
        "night-side energy storage has no specific energy and is not massed",
    "Power-system row baseline dark period":
        "the LEO-eclipse battery inside the 60 W/kg row is charged twice",
    "Volatile cargo containment":
        "water cargo flies with no sealed hold - it is sold at the depot and never kept cold",
    "RTG specific power":
        "the radioisotope branch is unreachable; every distant body flies a 1/r^2-starved array",
    "Power processing unit specific mass":
        "the PPU reverts to the lumped 8 kg/kW thruster+PPU figure",
    "Mining rig maximum trips":
        "the rig wears out on a calendar alone - 12 consecutive campaigns at a short stay, "
        "so the fleet never has to grow and programme scale is bounded by nothing",
    "ISRU propellant plant throughput":
        "the electrolysis and liquefaction plant is sized at a guessed 7.28 kg/yr per kg "
        "instead of Module 3's figure",
}


def inputs(config):
    """[(the setting, the file's path, the stage that writes it)], every table the model reads."""
    tables = os.path.join(config.input_dir, config.transportation_subdir)
    out = [("asteroid_catalog_file", os.path.join(config.input_dir, config.asteroid_catalog_file), 1),
           ("mineral_catalog_file", os.path.join(config.input_dir, config.mineral_catalog_file), 2)]
    out += [(field, os.path.join(tables, getattr(config, field)), 3) for field in (
        "launch_vehicles_file", "propellants_file", "delta_v_segments_file",
        "operational_costs_file")]
    try:
        apart = split(_columns(out[0][1]))
    except (OSError, UnicodeDecodeError, csv.Error):
        apart = False                       # `unusable` says what is wrong with it
    if apart:
        out.insert(1, ("composition_file",
                       os.path.join(config.input_dir, config.composition_file), 1))
    return out


def _rows(path):
    """A table's rows as dicts, one at a time; utf-8-sig, because pandas drops a BOM too."""
    with open(path, encoding="utf-8-sig", newline="") as fh:
        yield from csv.DictReader(fh)


def _columns(path):
    """The names in a table's first line."""
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return next(csv.reader(fh), [])


def unusable(config, stages=()):
    """[(path, stage, why)] for each table no run can start on.

    `stages` are the ones about to run first: a table one of them writes is
    not looked for.
    """
    out, first = [], {}
    for field, path, stage in inputs(config):
        if stage in stages:
            continue
        try:
            first[field] = next(_rows(path), None)
            if first[field] is None:
                out.append((path, stage, "has no rows"))
            elif field == "composition_file" and first.get("asteroid_catalog_file"):
                its, ours = first[field], first["asteroid_catalog_file"]
                out += [(path, stage, "is not this catalog's: its %s is %s, the catalog's %s"
                         % (stamp, its.get(stamp), ours.get(stamp)))
                        for stamp in ("catalog_date", "pipeline_version")
                        if its.get(stamp) != ours.get(stamp)]
        except FileNotFoundError:
            out.append((path, stage, "is not there"))
        except (OSError, UnicodeDecodeError, csv.Error) as exc:
            out.append((path, stage, "cannot be read (%s)" % exc))
    return out


# The destination that is all of them at once, and the name of a price table that
# has more than one place's rows.  spacevalue calls it the same.
SOLAR_SYSTEM = "solar_system"


def _places(config):
    """Every destination the price table has rows for, in its order."""
    path = os.path.join(config.input_dir, config.mineral_catalog_file)
    said = ((row.get("delivery_destination") or "").strip().lower() for row in _rows(path))
    return list(dict.fromkeys(filter(None, said)))


def priced_for(config):
    """The destination the price table is for, or None where it does not say
    (before mineral_value 1.3.0): the model warns of that one and goes on."""
    places = _places(config)
    return SOLAR_SYSTEM if len(places) > 1 else places[0] if places else None


def mismatch(config):
    """The destination the prices are for, where a run would fly to another.

    The solar system's table is every hub's too, so a run to one of them can read it.
    """
    places, stamped = _places(config), priced_for(config)
    flown = str(config.delivery_destination).strip().lower()
    return None if flown == stamped or flown in places else stamped


def gaps(config):
    """[(file, what it lacks, what that does)], a row as `[its category]`.

    Reading an older table is deliberate, so this refuses nothing; but the code
    that reads one tolerates what is missing, and a run that flies every tank
    for free looks like a result.
    """
    out, reads, does_it, tables = [], dict(READS), dict(WITHOUT), inputs(config)
    if any(field == "composition_file" for field, _path, _stage in tables):
        reads["composition_file"] = COMPOSITION
        does_it["composition_file"] = WITHOUT["asteroid_catalog_file"]
        reads["asteroid_catalog_file"] = [
            column for column in READS["asteroid_catalog_file"] if column not in COMPOSITION]
    left_out = LEAVES_OUT.get(priced_for(config), ())
    for field, path, _stage in tables:
        name, have = os.path.basename(path), set(_columns(path))
        if field == "mineral_catalog_file":
            have.update(left_out)
        out += [(name, column, does_it.get(field, {}).get(column, UNKNOWN))
                for column in reads[field] if column not in have]
        if field == "operational_costs_file" and "category" in have:
            rows = {row["category"] for row in _rows(path)}
            out += [(name, "[%s]" % row, does) for row, does in ROWS.items() if row not in rows]
    return out


def _release(path, size, digest):
    """The release a manifest beside a table says it is, or None.

    The manifest must describe this file, under whatever name its release gave
    it: by its sha256, or by its size alone where the table is too large to hash
    for this (`digest` None).
    """
    for manifest in sorted(glob.glob(os.path.join(glob.escape(os.path.dirname(path)),
                                                  "*manifest.json"))):
        try:
            with open(manifest, encoding="utf-8") as fh:
                said = json.load(fh)
            entries = [said, said.get("catalog_csv") or {}, said.get("working_csv") or {},
                       *(said.get("files") or {}).values()]
            same = any(entry.get("sha256") == digest if digest else entry.get("bytes") == size
                       for entry in entries)
        except (OSError, ValueError, AttributeError):
            continue                    # not one of ours, or half written
        if same and said.get("release_tag"):
            return said["release_tag"]
    return None


def record(config):
    """{file: its stamps, size, sha256 and release}, for a result's manifest.

    Rows carry the model's stamp and the day of the run, and neither says which
    prices or which catalog were read.  The catalog is not hashed: it is half a
    gigabyte, or 2.5 of them whole, and its release is named by size.
    """
    out = {}
    for field, path, _stage in inputs(config):
        first, size, digest = next(_rows(path), None) or {}, os.path.getsize(path), None
        if field != "asteroid_catalog_file":
            with open(path, "rb") as fh:
                digest = hashlib.sha256(fh.read()).hexdigest()
        said = {"pipeline_version": first.get("pipeline_version"),
                "catalog_date": first.get("catalog_date"), "bytes": size,
                "sha256": digest, "release": _release(path, size, digest)}
        out[os.path.basename(path)] = {k: v for k, v in said.items() if v is not None}
    return out
