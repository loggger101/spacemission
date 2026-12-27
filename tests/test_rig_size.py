# -*- coding: utf-8 -*-
"""calc 1.52.0: each asteroid gets the rig that makes its best mission.  No tables:
the search runs on made-up costs."""
import dataclasses
import math

import pytest

from spacemission import calc

CONFIG = calc.CONFIG
NOTHING = (-math.inf, -math.inf)


class Ctx:
    """The one thing the rig search changes about a body."""

    cap = None

    def _replace(self, throughput_cap_kg):
        """The cap for the size being priced."""
        out = Ctx()
        out.cap = throughput_cap_kg
        return out


def rigs(cost, **settings):
    """(the size that won, every size in the order priced) for a cost by size."""
    config = dataclasses.replace(CONFIG, search_rig_size=True, **settings)
    asked, held = [], [NOTHING]

    def search(cfg, here, start_key):
        """One size: a mission only where it beats the key in hand."""
        kg = cfg.mining_hardware_kg
        asked.append(kg)
        assert start_key == held[0]                 # always the best so far
        assert here.cap == calc.max_payload_by_throughput_kg(cfg)
        c = cost(kg)
        key = NOTHING if c is None else (0.0, -c)
        if not key > start_key:
            return start_key, None, None
        held[0] = key
        return key, {"kg": kg}, "won"

    best, _won, cfg, here = calc._search_rigs(search, config, Ctx())
    if best is None:
        return None, asked
    # the row is written from the config and the context of the size that won
    assert cfg.mining_hardware_kg == best["kg"]
    assert here.cap == calc.max_payload_by_throughput_kg(cfg)
    assert config.mining_hardware_kg == asked[0]     # and the run's own is untouched
    return best["kg"], asked


@pytest.mark.parametrize("at", [500, 760, 2000, 2500, 5100, 9000, 16000])
def test_it_ends_near_the_best_size_and_tries_each_once(at):
    best, asked = rigs(lambda kg: 2.0 + math.log(kg / at) ** 2)
    assert asked[:6] == [2000, 4000, 1000, 8000, 500, 16000]
    assert len(asked) == len(set(asked)) <= 10
    assert abs(math.log2(best / at)) <= 0.13


def test_two_good_sizes_are_both_looked_at():
    """A walk uphill from 2,000 kg would stop there."""
    best, _asked = rigs(lambda kg: min(3.0 + math.log(kg / 2000) ** 2,
                                       2.0 + 9 * math.log(kg / 8000) ** 2))
    assert best == 8000


def test_a_tie_keeps_the_configured_size():
    assert rigs(lambda kg: 2.0)[0] == 2000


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
    assert asked[0] == 300 and all(500 <= kg <= 16000 for kg in asked[1:])


def test_a_search_held_to_one_size_prices_that_one():
    assert rigs(lambda kg: 2.0, rig_size_min_kg=2000.0, rig_size_max_kg=2000.0) == (2000, [2000])


def test_the_run_wide_grid_is_put_back():
    before = calc._LOOP_GRID, calc._NATIVE_RUN
    rigs(lambda kg: 2.0)
    assert calc._LOOP_GRID is before[0] and calc._NATIVE_RUN is before[1]


def test_a_changed_setting_is_not_answered_from_the_last_run():
    """What is kept per size is kept for one config, by value."""
    calc._RIG_RUN.clear()
    config = dataclasses.replace(CONFIG)
    first = calc._rig_run(config)
    first["at"][4] = "kept"
    assert calc._rig_run(config)["at"] == {4: "kept"}
    config.contingency_fraction += 0.01
    assert calc._rig_run(config)["at"] == {}


def test_both_are_on_by_default():
    fresh = calc.CalcConfig()
    assert fresh.search_rig_size and fresh.size_ep_on_flown_load
