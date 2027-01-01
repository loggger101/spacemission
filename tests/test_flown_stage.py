# -*- coding: utf-8 -*-
"""calc 1.52.0: the electric stage is sized on the fuel it burns, its own ride
included, and its burn is timed on its own thrust.  No tables."""
import dataclasses
import functools
import math
import pathlib
import random
import re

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
    def stage(flown, bare_ret, layout):
        """One stage flown home, or a unit per leg."""
        return calc._ep_units_kg(dict(cascade, **flown), tps_frac=0.0, tank_frac=0.05,
                                 isru=isru, layout=layout, bare_ret_kg=bare_ret, **RATES)
    return stage


def single(home):
    """The one stage, left at the body (0.0) or flown home whole (1.0)."""
    return lambda flown, _bare, _layout: calc._ep_stage_kg(flown, **RATES) + (home,)


def bare(cascade, fuel, home):
    """The return fuel less what `home` kg of unit takes of it."""
    return fuel["m_return_prop"] - cascade["k_ret"] * (cascade["r_ret"] - 1.0) * home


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
    again = stage(fuel, bare(cascade, fuel, got[0] * got[4]), layout)
    assert got[0] == pytest.approx(again[0], rel=2e-6)
    assert got[4] == pytest.approx(again[4], abs=2e-6)
    burn = calc._ep_burn_yr(fuel["m_outbound_prop"], fuel["m_return_prop"], got[2], got[4],
                            RATES["isp_s"])
    assert burn == pytest.approx(YEARS, rel=1e-5)


@pytest.mark.parametrize("home", [0.0, 1.0])
def test_the_one_stage_left_there_or_flown_home(home):
    cascade = ratios(1.6, 1.3)
    got, fuel = solve(single(home), cascade, None)
    assert got[0] == pytest.approx(single(home)(fuel, None, None)[0], rel=2e-6)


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
    kg, _w, thrust, years, share = units(cascade)(fuel, 4_000.0, "two")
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
                fuel = calc._flown_propellant_kg(
                    300.0, 2100.0 + kg - kg * share, 500.0 + kg * share,
                    cascade=cascade, isru=isru, **STACK)
                need = stage(fuel, bare(cascade, fuel, kg * share), layout)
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


# ── The least stage a mission can carry (`_flown_stage_floor`) ───────────────

OPS = (0.0, 0.0, 0.0, 0.6, 0.0, 0.0, 5.0)
SIZING = (1.4, 0.6, 40.0, 0.05, 3000.0, 0.0)


def floor(cascade, isru=False, config=CONFIG, watts_per_kg=12.0):
    """The floor under the stages `solve` finds."""
    return calc._flown_stage_floor(cascade, SIZING, OPS, watts_per_kg,
                                   STACK["structure_frac"], 0.0, isru, config)


def drag(cascade, isru):
    """Launch mass a kilogram flown home costs, as `_payload_bound` counts it."""
    return cascade["k_ret"] * (1.0 if isru else cascade["r_ret"])


@pytest.mark.parametrize("isru", [False, True])
def test_the_floor_is_under_every_stage_and_close_to_the_least(isru):
    """Under both layouts at every load, by no more than the 1% it allows for."""
    seen = 0
    for out in (1.05, 1.2, 1.6, 1.9, 2.3):
        for ret in (1.02, 1.15, 1.3, 1.7):
            cascade = ratios(out, ret)
            least = floor(cascade, isru)
            for payload in (0.0, 40.0, 900.0, 30_000.0):
                for plant in (0.0, 350.0):
                    found = []
                    for layout in ("one", "two"):
                        got, _fuel = solve(units(cascade, isru), cascade, layout, payload,
                                           CONFIG.mining_hardware_kg + plant, isru)
                        if got is not None:
                            launched = got[0] * (1.0 - got[4]) + drag(cascade, isru) * got[0] * got[4]
                            found.append((launched, got[1]))
                    kg, watts = least(payload, plant)
                    if not found:
                        continue
                    seen += 1
                    assert kg <= min(f[0] for f in found)
                    assert watts <= min(f[1] for f in found)
                    # no closer where the stage is most of what it pushes: a
                    # hundredth of its time is then worth far more than that
                    if kg < 1_500.0:
                        assert kg >= 0.97 * min(f[0] for f in found)
    assert seen > 100


def test_two_units_are_the_lightest_pair_there_is():
    """The formula against a search over every pair: x left out there and y flown
    home burn their fuel in time only if e (a / x + b / y) <= 1."""
    r, seen = random.Random(1521), 0
    slack = (1.0 + calc._BURN_RTOL) * (1.0 + calc._BOUND_REL)
    for _ in range(60):
        cascade = ratios(r.uniform(1.05, 2.0), r.uniform(1.02, 1.6))
        m, plant = 10 ** r.uniform(1, 4.5), 10 ** r.uniform(0, 3.5)
        e = calc._ep_stage_kg({"m_outbound_prop": 1.0, "m_return_prop": 0.0}, SIZING[4],
                              SIZING[1], 12.0, OPS[6], SIZING[2], CONFIG)[0] / slack
        push = cascade["k_out"] * (cascade["r_out"] - 1.0)
        back = cascade["k_ret"] * (cascade["r_ret"] - 1.0)
        w = drag(cascade, False)
        dry = m * (1.0 + STACK["structure_frac"]) + CONFIG.return_vehicle_dry_kg
        rest = CONFIG.mining_hardware_kg + plant + w * dry - m

        def pair(y):
            """Launch mass with a return unit of y, the least x beside it."""
            left = 1.0 - e * back * (dry + y) / y - e * push
            return e * push * (rest + w * y) / left + w * y if left > 0.0 else math.inf

        steps = [10 ** (k / 400.0) for k in range(-400, 2801)]
        best = min(steps, key=pair)
        for width in (1e-2, 1e-4, 1e-6):
            best = min((best * (1.0 + width * k / 50.0) for k in range(-100, 101)), key=pair)
        kg = floor(cascade)(m, plant)[0]
        if pair(best) == math.inf:
            continue
        assert kg <= pair(best) * (1.0 + 1e-9)
        one = floor(cascade, config=dataclasses.replace(
            CONFIG, separate_ep_units=False, carry_ep_home=True))(m, plant)[0]
        if one > pair(best) * 1.0001:
            seen += 1
            assert kg == pytest.approx(pair(best), rel=1e-6)
    assert seen > 10


def test_the_two_units_flown_are_the_lightest_pair():
    """The split counts the fuel the return unit takes for itself.  With both fuels
    as given, which is `bare_ret_kg` None, some pairs weighed a tenth more than they had to
    and some never closed."""
    heavier = closes = seen = 0
    per_fuel = calc._ep_stage_kg({"m_outbound_prop": 1.0, "m_return_prop": 0.0}, **RATES)[0]
    for out in (1.1, 1.4, 1.8, 2.2):
        for ret in (1.05, 1.2, 1.5, 1.8):
            for payload in (1.0, 300.0, 30_000.0):
                cascade = ratios(out, ret)
                stage = units(cascade)
                push = cascade["k_out"] * (out - 1.0)
                back = cascade["k_ret"] * (ret - 1.0)
                w = 1.0 + 1.05 * back
                fuel = calc._flown_propellant_kg(payload, 2100.0, 500.0, cascade=cascade,
                                                 isru=False, **STACK)
                a, b = per_fuel * fuel["m_outbound_prop"], per_fuel * fuel["m_return_prop"]

                def pair(y):
                    """Launch mass with a return unit of y, the least x beside it."""
                    left = 1.0 - (b / y + per_fuel * back) - per_fuel * push
                    return (a + per_fuel * push * w * y) / left + w * y if left > 0.0 else math.inf

                best = min((10 ** (k / 200.0) for k in range(-200, 1401)), key=pair)
                got, _fuel = solve(stage, cascade, "two", payload)
                if got is None:
                    assert pair(best) == math.inf
                    continue
                seen += 1
                kg = got[0] * (1.0 - got[4]) + w * got[0] * got[4]
                assert pair(best) * (1.0 - 1e-3) <= kg <= pair(best) * (1.0 + 1e-6)
                old = share = 0.0
                for _ in range(400):
                    need = stage(calc._flown_propellant_kg(
                        payload, 2100.0 + old - old * share, 500.0 + old * share,
                        cascade=cascade, isru=False, **STACK), None, "two")
                    old, share = need[0], need[4]
                    if old > 1e9:
                        break
                old = old * (1.0 - share) + w * old * share
                assert old >= kg * (1.0 - 1e-6)
                heavier += old > 1.1 * kg
                closes += old > 1e9
    assert seen > 25 and heavier > closes > 0


def test_the_floor_is_infinite_where_no_stage_is_enough():
    cascade = ratios(3.5, 1.3)
    assert solve(units(cascade), cascade, "one")[0] is None
    assert solve(units(cascade), cascade, "two")[0] is None
    assert floor(cascade)(0.0, 0.0)[0] == math.inf


@pytest.mark.parametrize("two, carry", [(True, False), (False, True), (False, False)])
def test_the_floor_rises_and_bends_over(two, carry):
    """What `_payload_bound` needs to price the corners alone."""
    config = dataclasses.replace(CONFIG, separate_ep_units=two, carry_ep_home=carry)
    r = random.Random(1520)
    for _ in range(400):
        least = floor(ratios(r.uniform(1.02, 2.2), r.uniform(1.01, 1.6)), r.random() < 0.5, config)
        (m, p), (n, q) = sorted((10 ** r.uniform(0, 4.5), 10 ** r.uniform(0, 3.5)) for _ in "ab")
        for part in (0, 1):
            low, high = least(m, p)[part], least(n, q)[part]
            middle = least((m + n) / 2.0, (p + q) / 2.0)[part]
            assert middle >= (low + high) / 2.0 * (1.0 - 1e-12)
            assert least(n, max(p, q))[part] >= low * (1.0 - 1e-12)


def test_the_engine_reads_the_same_constants():
    """Typed in the Rust as well, where nothing hands them over."""
    src = pathlib.Path(calc.__file__).parents[1] / "rust" / "es_core" / "src"
    for name, file, value in (("BURN_RTOL", "prefilter.rs", calc._BURN_RTOL),
                              ("STAGE_RTOL", "sizing.rs", calc._STAGE_RTOL),
                              ("STAGE_SOLVES", "sizing.rs", calc._STAGE_SOLVES)):
        typed = re.search(r"const %s: \w+ = ([0-9.e-]+);" % name,
                          (src / file).read_text(encoding="utf-8"))
        assert typed and float(typed.group(1)) == value


def test_the_default_sizes_on_the_flown_load():
    assert dataclasses.replace(CONFIG).size_ep_on_flown_load
