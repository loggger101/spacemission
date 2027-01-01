# -*- coding: utf-8 -*-
"""calc 1.52.0: each asteroid gets the rig, the burn time and the power supply that
make its best mission.  No tables: the search runs on made-up costs."""
import dataclasses
import math
import pickle

import pandas as pd
import pytest

from spacemission import calc

CONFIG = calc.CONFIG
NOTHING = (-math.inf, -math.inf)


def supply(name):
    """One supply for a body of which nothing is known."""
    return calc._Supply(name, None, None, ["solar"],
                        calc.AsteroidContext(*range(len(calc.AsteroidContext._fields))))


def every(cost, supplies=("solar",), near=None, **settings):
    """(all it kept, everything in the order priced) for a cost by (kg, years, supply)."""
    config = dataclasses.replace(CONFIG, **settings)
    asked, held = [], [NOTHING if near is None else calc._within(near.key, calc._HOLD_WITHIN)]

    def one(cfg, supply, start_key, only=None, slow=None):
        """One choice: a mission only where it beats the key in hand."""
        if slow is not None:                        # asked about every rig at once:
            assert cfg.mining_hardware_kg == min(calc._rig_sizes(config).values())
            return only                             # any combo may win
        at = (cfg.mining_hardware_kg, cfg.ep_target_thrust_yr, supply.name)
        if near is None and asked and asked[-1][2] != supply.name and held[0] != NOTHING:
            held[0] = calc._within(held[0], calc._SUPPLY_WITHIN)
        asked.append(at)
        assert start_key == held[0]                 # always the best so far
        assert supply.ctx.throughput_cap_kg == calc.max_payload_by_throughput_kg(cfg)
        extra = config.reactor_fixed_kg if supply.name == "fission" else 0.0
        assert cfg.return_vehicle_dry_kg == config.return_vehicle_dry_kg + extra
        c = cost(*at)
        key = NOTHING if c is None else (0.0, -c)
        if not key > start_key:
            return start_key, None, None
        held[0] = key
        return key, {"at": at}, "won"

    found = calc._search_settings(
        one, config, [supply(s) for s in supplies], joined=int(near is not None), near=near)
    if near is None:
        assert asked[0] == (config.mining_hardware_kg, config.ep_target_thrust_yr, "solar")
    assert len(asked) == len(set(asked))            # each once
    if not found:
        return [], asked
    keys = [f.key for f in found]                   # best first
    assert keys == sorted(keys, reverse=True)
    # the row is written from the config and the context of what won
    f = found[0]
    assert (f.config.mining_hardware_kg, f.config.ep_target_thrust_yr,
            f.supply.name) == f.best["at"]
    assert f.supply.ctx == supply(f.supply.name).ctx._replace(
        throughput_cap_kg=calc.max_payload_by_throughput_kg(f.config))
    return found, asked


def search(cost, supplies=("solar",), near=None, **settings):
    """The same with what won alone."""
    found, asked = every(cost, supplies, near, **settings)
    return (found[0].best["at"] if found else None), asked


def rigs(cost, **settings):
    """The same with the rig alone to choose."""
    best, asked = search(lambda kg, _yr, _s: cost(kg), search_burn_time=False, **settings)
    return (best and best[0]), [a[0] for a in asked]


@pytest.mark.parametrize("at", [500, 760, 2000, 2500, 5100, 9000, 16000, 32000])
def test_it_ends_near_the_best_size_and_tries_each_once(at):
    best, asked = rigs(lambda kg: 2.0 + math.log(kg / at) ** 2)
    assert asked[:7] == [2000, 4000, 1000, 8000, 500, 16000, 32000]
    assert len(asked) <= 11
    assert abs(math.log2(best / at)) <= 0.13


def test_at_the_longest_burn_the_sizes_that_win_most_go_first():
    """Whatever the configured rig and however fine its steps."""
    at = lambda **s: [a[0] for a in search(lambda *_: 2.0, **s)[1] if a[1] == 5.87]
    assert at()[:7] == [8000, 4000, 16000, 2000, 32000, 1000, 500]
    assert at(rig_size_narrowing_rounds=1)[:7] == at()[:7]
    assert at(mining_hardware_kg=1000.0)[:7] == at()[:7]


def test_a_bigger_hold_starts_from_the_smaller_ones_best():
    """On its supply, at its burn, from its rig outwards, and kept where it is worse."""
    best, _ = search(lambda k, y, s: 2.0 + math.log(k / 4000) ** 2 + (y < 5) + (s == "solar"),
                     ("solar", "fission"))
    assert best == (4000, 5.87, "fission")
    near = calc._Flown((0.0, -2.0), {}, None, None, supply("fission"), (1, 4, 2))
    best, asked = search(lambda k, *_: 2.9 + math.log(k / 8000) ** 2, ("solar", "fission"), near)
    assert asked[:4] == [(k, 5.87, "fission") for k in (4000, 2000, 8000, 1000)]
    assert best == (8000, 5.87, "fission")
    none, asked = search(lambda *_: 3.1, ("solar", "fission"), near)
    assert none is None and len(asked) == 7         # the coarse sizes and no steps


def test_a_reactor_ship_that_comes_near_is_kept_too():
    """Its load is not searched yet, and that helps it more."""
    kept = lambda reactor: [(f.supply.name, -f.key[1]) for f in every(
        lambda _k, _y, s: 2.0 if s == "solar" else reactor, ("solar", "fission"))[0]]
    assert kept(1.9) == [("fission", 1.9), ("solar", 2.0)]
    assert kept(2.19) == [("solar", 2.0), ("fission", 2.19)]
    assert kept(2.21) == [("solar", 2.0)]


def test_two_good_sizes_are_both_looked_at():
    """A walk uphill from 2,000 kg would stop there."""
    best, _asked = rigs(lambda kg: min(3.0 + math.log(kg / 2000) ** 2,
                                       2.0 + 9 * math.log(kg / 8000) ** 2))
    assert best == 8000


def test_a_tie_keeps_the_configured_choice():
    assert search(lambda *_: 2.0, ("solar", "fission"))[0] == (2000, 3.0, "solar")


def test_a_body_only_another_size_can_fly_is_found():
    assert rigs(lambda kg: 3.0 if kg <= 1000 else None)[0] <= 1000
    assert rigs(lambda kg: None)[0] is None


def test_the_limits_and_the_configured_size_hold():
    _best, asked = rigs(lambda kg: 2.0, rig_size_min_kg=900.0, rig_size_max_kg=3000.0,
                        rig_size_narrowing_rounds=0)
    assert asked == [2000, 1000]
    # a first size outside the limits is still the first
    _best, asked = rigs(lambda kg: 2.0, mining_hardware_kg=300.0,
                        rig_size_narrowing_rounds=0)
    assert asked[0] == 300 and all(500 <= kg <= 32000 for kg in asked[1:])


def test_a_search_held_to_one_size_prices_that_one():
    assert rigs(lambda kg: 2.0, rig_size_min_kg=2000.0, rig_size_max_kg=2000.0) == (2000, [2000])


@pytest.mark.parametrize("low, high, first, want", [
    (1.5, 5.87, 3.0, {-2: 1.5, -1: 2.12, 0: 3.0, 1: 4.24, 2: 5.87}),
    (2.5, 3.5, 3.0, {-1: 2.5, 0: 3.0, 1: 3.5}),
    (3.0, 3.0, 3.0, {0: 3.0}),
    (4.0, 5.0, 3.0, {0: 3.0, 1: 4.24, 2: 5.0}),     # the first is tried wherever it is
])
def test_the_burn_times_are_half_an_octave_apart_and_the_limits(low, high, first, want):
    config = dataclasses.replace(CONFIG, burn_time_min_yr=low, burn_time_max_yr=high,
                                 ep_target_thrust_yr=first)
    assert calc._burn_times(config) == want


@pytest.mark.parametrize("kg, yr", [(700, 5.87), (3000, 4.24), (9000, 1.5), (2000, 3.0)])
def test_rig_and_burn_time_are_found_together(kg, yr):
    """A longer burn wants another rig here, as it does in the model."""
    best, asked = search(lambda k, y, _s: 2.0 + math.log(k / kg) ** 2 + math.log(y / yr) ** 2
                         + 0.5 * math.log(k / kg) * math.log(y / yr))
    assert abs(math.log2(best[0] / kg)) <= 0.26 and best[1] == yr
    assert len(asked) <= 25


def test_a_body_only_a_longer_burn_can_reach_is_found():
    """Fuel made at the asteroid, and no engine fast enough fits a rocket."""
    best, _asked = search(lambda k, y, _s: 2.0 + math.log(k / 700) ** 2 if y > 5 else None)
    assert best[1] == 5.87 and abs(math.log2(best[0] / 700)) <= 0.26


def test_a_reactor_is_kept_only_where_it_is_better():
    cost = lambda k, y, s: (3.0 if s == "solar" else 2.0) + math.log(k / 3000) ** 2
    best, asked = search(cost, ("solar", "fission"))
    assert best[2] == "fission" and abs(math.log2(best[0] / 3000)) <= 0.13
    best, asked = search(lambda k, y, s: 9.0 if s == "fission" else 2.0, ("solar", "fission"))
    assert best == (2000, 3.0, "solar")
    # one round of sizes says so; nothing closes in on a loser
    assert sum(s == "fission" for _k, _y, s in asked) == 7


def test_the_rig_is_chosen_at_the_burn_that_wins():
    """The best rig at the configured 3 years is the smallest here, and the best
    of all is three times that at the longest burn."""
    def cost(k, y, _s):
        at = 500 if y <= 3 else 3364
        return (4.0 if y <= 3 else 2.0) + 3 * math.log(k / at) ** 2 - y / 100
    best, asked = search(cost)
    assert best[1] == 5.87 and abs(math.log2(best[0] / 3364)) <= 0.13
    assert len(asked) <= 17


def test_the_run_wide_grid_and_tables_are_put_back():
    names = ("_LOOP_GRID", "_NATIVE_RUN", "_OPS_CACHE", "_OPS_SIZING_CACHE",
             "_OPS_COST_CACHE", "_OPS_RELIABILITY_CACHE")
    before = [getattr(calc, n) for n in names]
    search(lambda k, _y, _s: 2.0 + k / 1e5, ("solar", "fission"))
    assert all(getattr(calc, n) is b for n, b in zip(names, before))


def test_a_changed_setting_is_not_answered_from_the_last_run():
    """What is kept per choice is kept for one config, by value."""
    calc._SETTINGS_RUN.clear()
    config = dataclasses.replace(CONFIG)
    first = calc._settings_run(config)
    first["at"][4] = "kept"
    assert calc._settings_run(config)["at"] == {4: "kept"}
    config.contingency_fraction += 0.1
    assert calc._settings_run(config)["at"] == {}


OPS = pd.DataFrame({"category": ["Power system specific mass", "Power system (solar + battery)",
                                 "Eclipse / night-side dark fraction", "RTG specific power"],
                    "value": [60.0, 800.0, 0.5, 5.0]})


def test_a_reactors_table_is_the_arrays_with_three_rows_changed():
    made = calc.reactor_ops(OPS, CONFIG)
    assert list(made["value"]) == [1000.0 / 118.0, 17_000.0, 0.0, 5.0]
    assert list(OPS["value"]) == [60.0, 800.0, 0.5, 5.0]        # the run's own is untouched
    with pytest.raises(KeyError):
        calc.reactor_ops(OPS[:2], CONFIG)


@pytest.mark.parametrize("kw, kg", [(8, 1162), (40, 4928)])
def test_the_reactor_weighs_what_the_two_designs_do(kw, kg):
    assert CONFIG.reactor_fixed_kg + CONFIG.reactor_kg_per_kw * kw == pytest.approx(kg, rel=0.003)


class Body:
    """A body's context as `_supplies` reads it."""

    def __init__(self, w):
        self.plant_w_per_kg_solar = w

    def _replace(self, **kw):
        out = Body(kw["plant_w_per_kg_solar"])
        out.__dict__.update(kw)
        return out


def test_a_reactor_is_offered_only_where_it_is_lighter():
    def names(w, **kw):
        config = dataclasses.replace(CONFIG, **kw)
        return [s.name for s in calc._supplies(Body(w), OPS, [], ["solar"], config)]
    assert names(9.0) == ["solar"] and names(8.0) == ["solar", "fission"]
    assert names(8.0, allow_development_hardware=False) == ["solar"]
    nuclear = calc._supplies(Body(8.0), OPS, [], ["solar", "rtg"], CONFIG)[1]
    assert nuclear.ctx.solar_w_per_kg == nuclear.ctx.plant_w_per_kg_solar == 1000.0 / 118.0
    assert nuclear.modes == ["solar"]                           # no RTG beside a reactor


VEHICLES = pd.DataFrame({"name": ["R"], "status": ["operational"], "availability": ["open"],
                         "payload_leo_kg": [1e4], "usd_per_kg_to_leo": [5e3]})
FUELS = pd.DataFrame({"name": ["now", "soon", "nuclear", "free engine", "idea", "old"],
                      "type": ["electric", "electric", "nuclear_electric", "nuclear_thermal",
                               "electric", "electric"],
                      "status": ["operational", "development", "development", "development",
                                 "concept", "retired"],
                      "isp_vac_s": 3000.0})


def test_what_may_fly_and_on_what():
    def fly(**kw):
        combos = calc.candidate_combos({"vehicles": VEHICLES, "propellants": FUELS},
                                       dataclasses.replace(CONFIG, **kw))
        combos = pickle.loads(pickle.dumps(combos))             # as a worker gets it
        return ([p["name"] for _v, p in combos], [p["name"] for _v, p in combos.on_reactor])
    assert fly() == (["now", "soon"], ["now", "soon", "nuclear"])
    assert fly(allow_development_hardware=False) == (["now"], ["now"])
