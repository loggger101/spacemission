# -*- coding: utf-8 -*-
"""calc 1.52.0: what an asteroid is made of in full, and its rock taken apart."""
import dataclasses
import json

import pandas as pd
import pytest

from spacemission import calc, cargo
from test_split_catalog import cut, folder, whole  # noqa: F401  (the fixture)

MAKEUP = {"olivine (Mg)": 0.3, "olivine (Fe)": 0.2, "silica": 0.1, "kamacite": 0.15,
          "taenite": 0.05, "water": 0.2}


def row(name, price, *, sold_as=None, kwh=0.0, gives=None, elements=None, net=None,
        market="rock"):
    """One line of a price table, refinery flown."""
    return {"name": name, "price_usd_per_kg": price, "price_net_usd_per_kg":
            price if net is None else net, "yields_json": "{}", "sold_as": sold_as or name,
            "elements_json": json.dumps(elements or {}),
            "rock_products_json": json.dumps(gives or {}),
            "rock_plant_kwh_per_kg": 50.0 if gives else None,
            "rock_plant_kg_per_yr_per_kg": 8.0 if gives else None,
            "refining_kwh_per_kg": kwh, "value_route": "used in space",
            "annual_market_kg": 1000.0, "market_id": market}


@pytest.fixture
def prices():
    """Rock at 10, metal at 40, water at 70, and what rock gives."""
    return pd.DataFrame([
        row("olivine", 10.0),
        row("olivine (Mg)", 10.0, sold_as="olivine", gives={"magnesium": 0.3, "oxygen": 0.5},
            elements={"magnesium": 0.35, "oxygen": 0.45, "silicon": 0.2}),
        row("olivine (Fe)", 10.0, sold_as="olivine", gives={"iron": 0.5, "oxygen": 0.3}),
        row("silica", 10.0, sold_as="silicates", gives={"silicon": 0.4, "oxygen": 0.5}),
        row("silicates", 10.0),
        row("kamacite", 40.0, kwh=5.0, market="metal"), row("taenite", 44.0, kwh=5.0, market="metal"),
        row("nickel-iron", 40.0, kwh=5.0, market="metal"), row("water", 70.0, kwh=0.5, market="fuel"),
        row("magnesium", 30.0, kwh=50.0, market="metal"), row("iron", 40.0, kwh=5.0, market="metal"),
        row("silicon", 20.0, kwh=50.0, market="metal"), row("oxygen", 50.0, kwh=50.0, market="fuel")])


BODY = {cargo._MAKEUP_COL: json.dumps(MAKEUP)}


# ---------------------------------------------------------------- the whole body
def test_a_mineral_is_sold_as_the_kind_it_is(prices):
    """Two olivines are one product, as two alloys are, and nothing is left over."""
    table = {name: (frac, price) for name, frac, price in cargo.asteroid_phase_table(BODY, prices)}
    assert list(table) == ["olivine", "silica", "nickel-iron", "water"]
    assert table["olivine"] == (0.5, 10.0) and table["nickel-iron"] == pytest.approx((0.2, 41.0))
    assert sum(frac for frac, _price in table.values()) == pytest.approx(1.0)
    assert cargo.asteroid_bulk_value_usd_per_kg(BODY, prices) == pytest.approx(
        5.0 + 1.0 + 0.2 * 41.0 + 14.0)


def test_a_rounding_bit_is_not_rock(prices):
    """0.1 + 0.2 and the like leave a hair under 1; a real rest is still rock."""
    parts = {"olivine (Mg)": 0.1, "water": 0.2, "silica": 0.7 - 1e-16}
    names = [n for n, _f, _p in cargo.asteroid_phase_table(
        {cargo._MAKEUP_COL: json.dumps(parts)}, prices)]
    assert cargo._RESIDUAL_PHASE not in names
    names = [n for n, _f, _p in cargo.asteroid_phase_table(
        {cargo._MAKEUP_COL: json.dumps({"water": 0.2})}, prices)]
    assert names == ["water", cargo._RESIDUAL_PHASE]


def load(folder, prices, **dials):                                  # noqa: F811
    """The bodies a run reads from a split catalog whose classes have a makeup."""
    small, table = cut(whole())
    table["comp_makeup"] = [json.dumps(MAKEUP), None]
    small.to_csv(folder / "asteroid_catalog.csv", index=False)
    table.to_csv(folder / "catalog_composition.csv", index=False)
    prices.to_csv(folder / "mineral_value_catalog.csv", index=False)
    return calc.load_all_catalogs(dataclasses.replace(
        calc.CONFIG, input_dir=str(folder), **dials))["asteroids"]


def test_a_run_reads_one_makeup(folder, prices):                    # noqa: F811
    phases = {"comp_makeup", "comp_phases", "comp_phases_detailed"}
    assert phases & set(load(folder, prices)) == {"comp_makeup"}
    assert phases & set(load(folder, prices, model_full_makeup=False)) == {"comp_phases_detailed"}
    assert phases & set(load(folder, prices, model_full_makeup=False,
                             model_detailed_phases=False)) == {"comp_phases"}
    assert phases & set(load(folder, prices, model_mineral_phases=False)) == set()


def test_prices_too_old_for_it_fall_back(folder, prices, capsys):   # noqa: F811
    """They have no row for a pure end, so half the rock would vanish."""
    old = prices.drop(columns="sold_as")
    assert "comp_makeup" not in load(folder, old)
    assert "older than data contract 1.26.0" in capsys.readouterr().out


def test_the_record_says_what_a_cargo_is_made_of(prices):
    bodies = pd.DataFrame({"kind": ["S", "S", "Unknown"],
                           cargo._MAKEUP_COL: [BODY[cargo._MAKEUP_COL]] * 2 + [None]})
    said = cargo.makeup_record(bodies, prices, "kind")
    assert said["classes"] == {"S": MAKEUP}
    assert set(said["minerals"]) == set(MAKEUP)
    assert said["minerals"]["olivine (Mg)"] == {
        "sold_as": "olivine", "elements": {"magnesium": 0.35, "oxygen": 0.45, "silicon": 0.2}}
    assert said["minerals"]["kamacite"]["sold_as"] == "nickel-iron"
    assert cargo.makeup_record(bodies.drop(columns=cargo._MAKEUP_COL), prices, "kind") is None


# ---------------------------------------------------------------- rock taken apart
@pytest.mark.parametrize("share", [1.0, 0.5, 0.25])
def test_no_mass_is_made_or_lost(prices, share):
    made = {"oxygen": 0.3 * 0.5 + 0.2 * 0.3 + 0.1 * 0.5, "magnesium": 0.09, "iron": 0.1,
            "silicon": 0.04}
    body, rock = cargo.rock_apart(BODY, prices, share, 100.0)
    parts = json.loads(body[cargo._MAKEUP_COL])
    for name, frac in made.items():
        assert parts[name] == pytest.approx(share * frac) == rock.fracs[name]
    assert rock.made == pytest.approx(share * sum(made.values()))
    assert sum(rock.fracs.values()) == pytest.approx(share * 0.6)       # slag and all
    for name in ("kamacite", "taenite", "water"):
        assert parts[name] == MAKEUP[name]
    whole_ = {n: parts.get(n, 0.0) for n in ("olivine (Mg)", "olivine (Fe)", "silica")}
    assert whole_ == pytest.approx({n: (1 - share) * MAKEUP[n] for n in whole_})
    table = cargo.asteroid_phase_table(body, prices)
    assert sum(frac for _name, frac, _price in table) == pytest.approx(1.0)
    assert BODY == {cargo._MAKEUP_COL: json.dumps(MAKEUP)}             # the body is not touched


def test_there_is_nothing_to_take_apart(prices):
    dry = {cargo._MAKEUP_COL: json.dumps({"water": 1.0})}
    assert cargo.rock_apart(dry, prices, 1.0, 100.0) is None
    assert cargo.rock_apart({"comp_phases": BODY[cargo._MAKEUP_COL]}, prices, 1.0, 100.0) is None
    for column in ("rock_products_json", "price_net_usd_per_kg"):
        assert cargo.rock_apart(BODY, prices.drop(columns=column), 1.0, 100.0) is None


def refining(prices, share=1.0):
    """`(phases, refinery)` of the body with that share taken apart."""
    body, rock = cargo.rock_apart(BODY, prices, share, 100.0)
    return cargo.asteroid_phase_table(body, prices), cargo.rock_refinery(
        cargo.asteroid_refinery(body, prices), rock)


def test_all_the_rock_melted_is_paid_for(prices):
    """A hold with room for the oxygen alone melts as much rock as one that takes all."""
    phases, refinery = refining(prices)
    rock = refinery[2]
    assert rock.wh_per_kg == pytest.approx(50_000.0) and rock.load == pytest.approx(100.0 / 8.0)
    feed, got = 1000.0, 0.9
    water, oxygen = feed * got * 0.2, feed * got * rock.fracs["oxygen"]
    wh, wet, work, cold = cargo._hold_refining(refinery, phases, water + oxygen, feed, True, got)
    made = feed * got * rock.made
    assert wet == pytest.approx(water) and cold == pytest.approx(oxygen)
    assert wh == pytest.approx(water * 500.0 + made * 50_000.0)
    assert work == pytest.approx(water + made * 100.0 / 8.0)
    # and one that loads none of it melts none
    wh, _wet, work, cold = cargo._hold_refining(refinery, phases, water, feed, True, got)
    assert (wh, work, cold) == (pytest.approx(water * 500.0), pytest.approx(water), 0.0)


def test_a_raw_hold_melts_the_rock_in_it(prices):
    phases, refinery = refining(prices, 0.5)
    rock = refinery[2]
    wh, wet, work, cold = cargo._hold_refining(refinery, phases, 1000.0, 1000.0, False, 0.9)
    assert wet is None and cold == pytest.approx(1000.0 * rock.fracs["oxygen"])
    assert wh == pytest.approx(1000.0 * (0.2 * 5_000.0 + 0.2 * 500.0 + rock.made * 50_000.0))
    assert work == pytest.approx(1000.0 * (1.0 - 0.5 * 0.6 + rock.made * 100.0 / 8.0))


def test_a_mission_that_loads_none_did_not_take_it_apart(prices):
    rock = refining(prices)[1][2]
    assert calc._from_rock({"water": 99.5, "aluminium": 0.0, "oxygen": 0.5}, rock) == 0.005
    assert calc._from_rock({"iron": 1.0, "water": 1.0}, rock) == 0.5
    assert calc._from_rock({}, rock) == 1.0
