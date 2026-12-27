# -*- coding: utf-8 -*-
"""calc 1.52.0's switches, all off by default: the rig's size, the load, a surplus
that sells down a demand curve, who can book the rocket, and programmes that share
their markets.  No tables: the searches run on made-up costs."""
import dataclasses
import math

import pandas as pd
import pytest

from spacemission import calc, cargo, together

CONFIG = calc.CONFIG


class Ctx:
    """The one thing the rig search changes about a body."""

    def _replace(self, throughput_cap_kg):
        """The cap for the size being priced."""
        out = Ctx()
        out.cap = throughput_cap_kg
        return out


def rigs(cost, **settings):
    """(the best size, every size in the order priced) for a cost curve of the size."""
    config = dataclasses.replace(CONFIG, search_rig_size=True, **settings)
    asked = []

    def search(cfg, here, start_key):
        """One size: a mission only where it beats the key in hand."""
        kg = cfg.mining_hardware_kg
        asked.append(kg)
        assert here.cap == calc.max_payload_by_throughput_kg(cfg)
        c = cost(kg)
        key = (-math.inf, -math.inf) if c is None else (0.0, -c)
        return (key, {"kg": kg}, "won") if key > start_key else (start_key, None, None)

    found = calc._search_rigs(search, config, Ctx())
    return (found[0][1]["kg"] if found else None), asked, found


@pytest.mark.parametrize("at", [500, 760, 2000, 2500, 5100, 9000, 16000])
def test_the_rig_search_ends_near_the_best_size_and_tries_each_once(at):
    best, asked, found = rigs(lambda kg: 2.0 + math.log(kg / at) ** 2)
    assert asked[:6] == [2000, 4000, 1000, 8000, 500, 16000]
    assert len(asked) == len(set(asked)) <= 10
    assert abs(math.log2(best / at)) <= 0.13
    # best first, and every entry beat the ones found before it
    keys = [f[0] for f in found]
    assert keys == sorted(keys, reverse=True)


def test_two_good_sizes_are_both_looked_at():
    """A walk uphill from 2,000 kg would stop there."""
    best, _asked, _found = rigs(lambda kg: min(3.0 + math.log(kg / 2000) ** 2,
                                               2.0 + 9 * math.log(kg / 8000) ** 2))
    assert best == 8000


def test_a_body_only_another_size_can_fly_is_found():
    best, _asked, _found = rigs(lambda kg: 3.0 if kg <= 1000 else None)
    assert best <= 1000
    assert rigs(lambda kg: None)[0] is None


def test_the_limits_and_the_configured_size_hold():
    _best, asked, _found = rigs(lambda kg: 2.0, rig_size_min_kg=900.0, rig_size_max_kg=3000.0,
                                rig_size_narrowing_rounds=0)
    assert asked == [2000, 1000]
    # a first size outside the limits is still the first
    _best, asked, _found = rigs(lambda kg: 2.0, mining_hardware_kg=300.0,
                                rig_size_narrowing_rounds=0)
    assert asked[0] == 300 and all(500 <= kg <= 16000 for kg in asked[1:])


def test_the_run_wide_grid_is_put_back():
    before = calc._LOOP_GRID, calc._NATIVE_RUN
    rigs(lambda kg: 2.0)
    assert calc._LOOP_GRID is before[0] and calc._NATIVE_RUN is before[1]


def load(cost, start, conc=True):
    """(load, ratio) the load search settles on, from a cost of both."""
    def mission(m, r):
        """A mission of that cost for $1 of revenue."""
        c = cost(m, r)
        return dict(profit_usd=1.0 - c, total_cost_usd=c, gross_value_usd=1.0,
                    max_payload_kg=m, _target_ratio=r, _beneficiate=conc)
    key, best = calc._search_load(lambda r, b, cap: mission(min(cap, start[0]), r),
                                  mission(*start), CONFIG)
    assert key >= calc.selection_key(mission(*start), CONFIG)
    return best


def test_the_load_search_finds_a_smaller_load_and_its_ratio():
    best = load(lambda m, r: 2.0 + math.log(m / 6000) ** 2 + math.log(r / 9.0) ** 2, (10000.0, 5.0))
    assert best["max_payload_kg"] == pytest.approx(6000, rel=0.03)
    assert best["_target_ratio"] == pytest.approx(9.0, rel=0.03)
    assert best["_link"][0] >= best["max_payload_kg"]


def test_a_full_hold_that_is_best_stays():
    best = load(lambda m, r: 2.0 - m / 1e6 + math.log(r / 5.0) ** 2, (10000.0, 5.0))
    assert best["max_payload_kg"] == 10000.0 and "_link" not in best


def curve(kg, elasticity=0.5, ceiling=1000.0):
    """What a load of one $1 commodity fetches on the curve."""
    return cargo._capped_sale_value([(kg, 1.0, ceiling, "m")], 1.0, -elasticity)


def test_the_curve_starts_at_the_full_price_and_never_pays_for_a_flood():
    assert curve(1000.0) == (1000.0, 0.0, 0.0)
    assert curve(1001.0)[0] == pytest.approx(1001.0, abs=0.01)
    assert curve(2000.0)[0] == pytest.approx(1500.0)
    paid = [curve(k * 1000.0)[0] for k in range(1, 200)]
    assert paid == sorted(paid) and paid[-1] < 2000.0
    assert curve(3000.0)[1:] == (0.0, 2000.0)               # sold, at a discount


@pytest.mark.parametrize("elasticity", [0.2, 0.5, 1.0, 1.7, 4.0])
def test_the_curve_is_between_a_wall_and_no_ceiling(elasticity):
    for kg in (900.0, 1100.0, 2500.0, 40000.0):
        assert min(kg, 1000.0) <= curve(kg, elasticity)[0] <= kg


def test_one_market_is_flooded_once_and_the_dearer_goes_first():
    dear, cheap = (1500.0, 3.0, 1000.0, "m"), (500.0, 1.0, 1000.0, "m")
    value = cargo._capped_sale_value([cheap, dear], 1.0, -0.5)[0]
    # 1,000 at $3, 500 down the curve at $3, then 500 further down it at $1
    past = lambda a, b: 1000.0 * (1.0 / a - 1.0 / b)
    assert value == pytest.approx(3000.0 + 3.0 * past(1.0, 1.5) + past(1.5, 2.0))


def test_a_market_that_buys_nothing_leaves_the_cargo_unsold():
    assert curve(500.0, ceiling=0.0) == (0.0, 500.0, 0.0)


def test_what_the_sale_is_told():
    told = lambda **kw: calc.surplus_terms(dataclasses.replace(CONFIG, **kw))
    assert told() == 0.5
    assert told(sell_surplus_at_discount=False, surplus_price_curve=True) == 0.0
    assert told(surplus_price_curve=True, demand_elasticity=0.7) == -0.7
    for bad in (dict(demand_elasticity=0.0), dict(price_engineered_hold=False)):
        with pytest.raises(ValueError):
            calc.market_config_check(dataclasses.replace(CONFIG, surplus_price_curve=True, **bad))


def test_who_can_book_the_rocket():
    rockets = pd.DataFrame({
        "name": ["a", "b", "c", "d"], "status": "operational", "origin": "earth_surface",
        "availability": ["open", "restricted", "government_only", "sold_out"],
        "payload_leo_kg": 1e4, "usd_per_kg_to_leo": 1e3, "list_price_usd": 1e7})
    fuel = pd.DataFrame({"name": ["f"], "status": ["operational"], "restartable": [True],
                         "propellantless": [False], "isp_vac_s": [300.0]})

    def flown(access):
        """The rockets a search would try."""
        config = dataclasses.replace(CONFIG, vehicle_access=access)
        combos = calc.candidate_combos({"vehicles": rockets, "propellants": fuel}, config)
        return sorted({v["name"] for v, _p in combos})

    assert flown("any") == ["a", "b", "c", "d"]
    assert flown("on_sale") == ["a", "b"]
    assert flown("open") == ["a"]
    with pytest.raises(KeyError):
        flown("anyone")


def prices(route):
    """A price table of two commodities, one used there and one flown home."""
    return pd.DataFrame({"name": ["water", "platinum"], "market_id": ["in-space propellant", "platinum"],
                         "value_route": ["used in space", route], "annual_market_kg": [1000.0, 50.0]})


def test_cargo_flown_home_shares_one_earth():
    moon = together.market_pools(prices("shipped to Earth"), "lunar_surface")
    mars = together.market_pools(prices("shipped to Earth"), "mars_surface")
    assert moon[1] == mars[1] == ("earth", "platinum")
    assert moon[0] == ("lunar_surface", "in-space propellant") != mars[0]


def test_a_programme_takes_what_it_sells_and_no_more_than_there_is():
    # 2 missions, 1 ship: deliveries over 5 + 3 = 8 years, so one every 4
    row = dict(programme_missions=2, missions_per_ship=2, mission_duration_yr=5.0,
               campaign_cadence_yr=3.0, payload_mix="water 6,000kg; platinum 40kg")
    sold = together.sold_kg_per_yr(row, prices("shipped to Earth"), "lunar_surface", {})
    assert sold == {("lunar_surface", "in-space propellant"): 1000.0, ("earth", "platinum"): 10.0}
    left = together._left(prices("shipped to Earth"),
                          together.market_pools(prices("shipped to Earth"), "mars_surface"), sold)
    assert list(left["annual_market_kg"]) == [1000.0, 40.0]


def test_unsorted_rock_uses_its_markets_too(monkeypatch):
    """A raw load has no payload mix, and once took nothing from anyone."""
    monkeypatch.setattr(calc, "asteroid_phase_table",
                        lambda target, minerals: [("water", 0.1, 1.0), ("platinum", 0.4, 1.0)])
    for blank in ("", None, float("nan")):
        row = dict(programme_missions=1, missions_per_ship=1, mission_duration_yr=1.0,
                   campaign_cadence_yr=0.0, payload_mix=blank, max_payload_kg=50.0)
        sold = together.sold_kg_per_yr(row, prices("shipped to Earth"), "lunar_surface", {})
        assert sold == {("lunar_surface", "in-space propellant"): pytest.approx(10.0),
                        ("earth", "platinum"): pytest.approx(40.0)}
    monkeypatch.setattr(calc, "asteroid_phase_table", lambda target, minerals: [])
    with pytest.raises(ValueError):
        together.sold_kg_per_yr(row, prices("shipped to Earth"), "lunar_surface", {})


def test_the_second_programme_goes_where_there_is_still_a_market(monkeypatch):
    """Mars pays twice what the Moon does, until one programme has filled it."""
    pay = {"mars_surface": 2.0, "lunar_surface": 1.0}

    def evaluate(target, catalogs, config, combos):
        """A mission that sells 1,000 kg of water a year into what is left."""
        left = catalogs["minerals"]["annual_market_kg"].iloc[0]
        value = pay[config] * min(1000.0, left) + 1.0
        return dict(programme_missions=1, missions_per_ship=1, mission_duration_yr=1.0,
                    campaign_cadence_yr=1.0, payload_mix="water 1,000kg",
                    total_cost_usd=target["cost"], gross_value_usd=value, where=config)

    monkeypatch.setattr(calc, "evaluate_asteroid", evaluate)
    targets = {n: {"designation": n, "cost": c} for n, c in (("x", 4000.0), ("y", 4400.0), ("z", 9000.0))}
    worlds = {d: together.World(d, {"minerals": prices("shipped to Earth")}, [], targets) for d in pay}
    out = together.fly_together(worlds, 5)
    assert list(out["where"])[:2] == ["mars_surface", "lunar_surface"]
    assert len(out) == 3                                    # each target once
    assert list(out["alone_ratio"] < out["ratio"]) == [False, False, True]     # both are full by then
    assert list(out["picked"]) == [1, 2, 3]
