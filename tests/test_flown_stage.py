# -*- coding: utf-8 -*-
"""calc 1.52.0: the electric stage is sized on the fuel it burns, its own ride
included, and its burn is timed on its own thrust.  No tables."""
import dataclasses
import functools
import math

import pytest

from spacemission import calc

CONFIG = calc.CONFIG
YEARS = CONFIG.ep_target_thrust_yr
RATES = dict(isp_s=3000.0, eff=0.6, ep_w_per_kg=12.0, ppu_kg_per_kw=5.0,
             thruster_kg_per_n=40.0, config=CONFIG)
STACK = dict(structure_frac=0.15, tps_frac=0.0, tank_frac=0.05)


def ratios(out, ret):
    """What `_flown_propellant_kg` reads off a cascade."""
    return {"r_out": out, "r_ret": ret, "k_out": 1.0 / (1.0 - 0.05 * (out - 1.0)),
            "k_ret": 1.0 / (1.0 - 0.05 * (ret - 1.0))}


def units(cascade, isru=False):
    """The stage `separate_ep_units` sizes, as the sizing loop calls it."""
    def stage(flown, layout):
        """One stage flown home, or a unit per leg."""
        return calc._ep_units_kg(dict(cascade, **flown), tps_frac=0.0, tank_frac=0.05,
                                 isru=isru, layout=layout, **RATES)
    return stage


def single(home):
    """The one stage, left at the body (0.0) or flown home whole (1.0)."""
    return lambda flown, _layout: calc._ep_stage_kg(flown, **RATES) + (home,)


def solve(stage, cascade, layout, payload=300.0, others=2100.0, isru=False):
    """`_stage_on_flown_load` at one payload, and its fuel with that stage aboard."""
    got = calc._stage_on_flown_load(payload, others, 500.0, cascade=cascade, isru=isru,
                                    stage=stage, layout=layout, **STACK)
    if got is None:
        return None, None
    home = got[0] * got[4]
    return got, calc._flown_propellant_kg(payload, others + got[0] - home, 500.0 + home,
                                          cascade=cascade, isru=isru, **STACK)


@pytest.mark.parametrize("isru", [False, True])
@pytest.mark.parametrize("out, ret", [(1.2, 1.1), (1.6, 1.3), (1.9, 1.15)])
@pytest.mark.parametrize("layout", ["one", "two"])
def test_the_stage_is_the_one_its_own_fuel_asks_for(out, ret, isru, layout):
    """Ten times over, the loop stopped on a stage a tenth too small: each pass
    added a little less than one per cent."""
    cascade = ratios(out, ret)
    stage = units(cascade, isru)
    got, fuel = solve(stage, cascade, layout, isru=isru)
    assert got[0] == pytest.approx(stage(fuel, layout)[0], rel=2e-6)
    assert got[4] == pytest.approx(stage(fuel, layout)[4], abs=2e-6)
    burn = calc._ep_burn_yr(fuel["m_outbound_prop"], fuel["m_return_prop"], got[2], got[4],
                            RATES["isp_s"])
    assert burn == pytest.approx(YEARS, rel=1e-5)


@pytest.mark.parametrize("home", [0.0, 1.0])
def test_the_one_stage_left_there_or_flown_home(home):
    cascade = ratios(1.6, 1.3)
    got, fuel = solve(single(home), cascade, None)
    assert got[0] == pytest.approx(single(home)(fuel, None)[0], rel=2e-6)


def test_a_stage_that_cannot_push_itself_is_refused():
    """The slope is a rate times a mass ratio, so it is the same at any load."""
    cascade = ratios(3.5, 1.3)
    for payload in (1.0, 300.0, 30_000.0):
        assert solve(units(cascade), cascade, "one", payload)[0] is None


def test_two_units_burn_one_after_the_other():
    """The mass, the power and the thrust of a unit all go as fuel over time, so
    the return unit's share of the mass is its share of the thrust."""
    cascade = ratios(1.6, 1.3)
    fuel = {"m_outbound_prop": 30_000.0, "m_return_prop": 4_000.0}
    kg, _w, thrust, years, share = units(cascade)(fuel, "two")
    assert 0.0 < share < 1.0 and years == YEARS
    burn = functools.partial(calc._ep_burn_yr, thrust_n=thrust, return_share=share,
                             isp_s=RATES["isp_s"])
    assert burn(30_000.0, 4_000.0) == pytest.approx(YEARS, rel=1e-12)
    # both at once is what it said until now, and no mission flies that
    together = calc.ep_thrust_required_n(34_000.0, RATES["isp_s"], 1.0) / thrust
    assert together < 0.8 * YEARS
    # more fuel on one leg takes longer on that leg's own unit alone
    more = burn(30_000.0, 8_000.0) - YEARS
    t_ret = calc.ep_thrust_required_n(4_000.0, RATES["isp_s"], 1.0) / (thrust * share)
    assert more == pytest.approx(t_ret, rel=1e-9)


@pytest.mark.parametrize("share", [0.0, 1.0])
def test_one_stage_burns_both_legs(share):
    want = calc.ep_thrust_required_n(12_000.0, 3000.0, 1.0) / 2.5
    assert calc._ep_burn_yr(9_000.0, 3_000.0, 2.5, share, 3000.0) == want


def test_no_fuel_needs_no_stage():
    cascade = ratios(1.0, 1.0)
    got, _fuel = solve(units(cascade), cascade, "one")
    assert got[0] == 0.0


@pytest.mark.parametrize("isru", [False, True])
@pytest.mark.parametrize("layout", ["one", "two"])
def test_it_finds_what_three_thousand_plain_passes_find(layout, isru):
    """Up to a stage of 250 t, and none where they run away."""
    found = refused = 0
    for out in range(105, 330, 6):
        for ret in (1.02, 1.05, 1.1, 1.3, 1.6, 2.0, 2.6):
            cascade = ratios(out / 100.0, ret)
            stage = units(cascade, isru)
            kg = share = 0.0
            for _ in range(3000):
                need = stage(calc._flown_propellant_kg(
                    300.0, 2100.0 + kg - kg * share, 500.0 + kg * share,
                    cascade=cascade, isru=isru, **STACK), layout)
                settled = abs(need[0] - kg) <= 1e-9 * need[0]
                kg, share = need[0], need[4]
                if settled or kg > 1e7:
                    break
            got, _fuel = solve(stage, cascade, layout, isru=isru)
            if kg > 1e7:
                refused += 1
                assert got is None
            elif kg < 250_000.0:
                found += 1
                assert got[0] == pytest.approx(kg, rel=1e-4)
    assert found > 40 and refused > 40


def test_the_default_sizes_on_the_flown_load():
    assert dataclasses.replace(CONFIG).size_ep_on_flown_load
