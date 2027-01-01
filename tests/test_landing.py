# -*- coding: utf-8 -*-
"""calc 1.52.0: cargo lands on a rocket stage, not on the engine of the cruise."""
import dataclasses
import math
import pickle

import pandas as pd
import pytest
import spacecost
from spacecost import delivery

from spacemission import calc, trajectory

FUEL = [row for row in spacecost.PROPELLANTS_REFERENCE
        if row["name"] == calc.LANDING_PROPELLANT]


@pytest.fixture
def tables(monkeypatch):
    """Two tables with what the landing reads: the fuel's row, and prices."""
    prices = [0.0] * 22
    prices[4], prices[10] = 200_000.0, 6_000.0          # a lander, a tank
    monkeypatch.setattr(calc, "_ops_cost_constants", lambda _ops: tuple(prices))
    fuel = dict(FUEL[0], cost_usd_per_kg=250.0)
    return {"propellants": pd.DataFrame([fuel]), "ops": pd.DataFrame()}


def at(destination, **settings):
    """The shipped settings at one destination."""
    return dataclasses.replace(calc.CONFIG, delivery_destination=destination, **settings)


def test_stage_3_has_the_fuel():
    """One row, storable, and it has flown."""
    assert len(FUEL) == 1
    assert FUEL[0]["status"] == "operational" and FUEL[0]["boiloff_pct_per_day"] == 0


@pytest.mark.parametrize("destination", sorted(calc.DELIVERY_ARCHITECTURES))
def test_only_a_surface_gets_a_landing_stage(destination, tables):
    """Everywhere else, and with the switch off, the config comes back itself."""
    config = at(destination)
    lands = destination in ("lunar_surface", "mars_surface")
    assert (calc.landing_config(config, tables) is config) == (not lands)
    off = at(destination, land_on_rockets=False)
    assert calc.landing_config(off, tables) is off


@pytest.mark.parametrize("payload", [0.0, 1.0, 30_000.0])
def test_the_moon_lander_can_fly_its_descent(payload, tables):
    """Its fuel gives everything it sets down the whole of the burn."""
    config = at("lunar_surface")
    landed = calc.landing_config(config, tables)
    stage = landed._landing
    down = (config.return_vehicle_dry_kg
            + (1.0 + config.return_structure_frac_of_payload) * payload)
    tank = FUEL[0]["tank_kg_per_L"] / FUEL[0]["density_kg_per_L"]
    fuel = stage.kg(payload) / (1.0 + tank)
    burn = FUEL[0]["isp_vac_s"] * calc.G0_M_S2 * math.log((down + fuel) / down)
    assert burn == pytest.approx(2_050.0)
    # and the return vehicle weighs its own mass and the stage's
    whole = (landed.return_vehicle_dry_kg
             + landed.return_structure_frac_of_payload * payload)
    assert whole == pytest.approx(down - payload + stage.kg(payload))


def test_cargo_lands_on_mars_as_goods_from_earth_do(tables):
    """The same share of what enters the air reaches the ground."""
    config = at("mars_surface")
    assert config.mars_landed_fraction == delivery.MARS_LANDED_MASS_FRACTION
    assert config.mars_entry_system_usd_per_kg == pytest.approx(
        delivery.ENTRY_SYSTEM_USD_PER_KG)
    landed = calc.landing_config(config, tables)
    enters = ((1.0 + landed.return_structure_frac_of_payload)
              * (1.0 + config.heat_shield_frac_of_payload))
    assert 1.0 / enters == pytest.approx(0.30)
    assert landed.return_vehicle_dry_kg == config.return_vehicle_dry_kg


def test_mars_on_a_heat_shield_and_fuel(tables):
    """Without NASA's share, 800 m/s of fuel under it; without the air, 4,100."""
    light = calc.landing_config(at("mars_surface", mars_landed_fraction=0.0), tables)
    airless = calc.landing_config(at("mars_surface", use_aerocapture_return=False), tables)
    assert light._landing.dv_m_s == 800.0 and airless._landing.dv_m_s == 4_100.0
    assert light._landing.per_payload < 0.4 < 2.0 < airless._landing.per_payload


def test_the_stage_is_priced_as_fuel_and_not_as_a_lander(tables):
    """The lander's own mass keeps its price; the rest has the stage's."""
    config = at("lunar_surface")
    landed = calc.landing_config(config, tables)
    m, stage = 20_000.0, landed._landing
    dry = landed.return_vehicle_dry_kg + landed.return_structure_frac_of_payload * m
    paid = dry * 200_000.0 - calc._landing_discount(landed, m, 200_000.0)
    own = config.return_vehicle_dry_kg + config.return_structure_frac_of_payload * m
    assert paid == pytest.approx(own * 200_000.0 + stage.kg(m) * stage.usd_per_kg)
    assert 250.0 < stage.usd_per_kg < 400.0
    assert calc._landing_discount(config, m, 200_000.0) == 0.0


def test_it_is_worked_out_once_and_again_when_a_setting_moves(tables):
    """Not from the last run, and not twice on top of itself."""
    config = at("lunar_surface")
    first = calc.landing_config(config, tables)
    assert calc.landing_config(config, tables) is first
    assert calc.landing_config(first, tables) is first
    config.return_structure_frac_of_payload = 0.30
    second = calc.landing_config(config, tables)
    assert second._landing.per_payload > first._landing.per_payload


def test_a_worker_needs_no_propellant_table(tables):
    """It is sent the config already changed, and leaves it as it came."""
    landed = pickle.loads(pickle.dumps(calc.landing_config(at("lunar_surface"), tables)))
    assert landed._landing.kg(1_000.0) > 1_000.0
    assert calc.landing_config(landed, {}) is landed


@pytest.mark.parametrize("destination, aero, burn", [
    ("lunar_surface", True, 2_050.0), ("mars_surface", True, 800.0),
    ("mars_surface", False, 4_100.0)])
@pytest.mark.parametrize("orbit", [(1.3, 0.2, 5.0), (2.7, 0.1, 10.0), (0.9, 0.35, 2.0)])
def test_the_cruise_engine_stops_short_of_the_ground(destination, aero, burn, orbit, tables):
    """The way home is the old one less the landing, in Python and in Rust."""
    config = at(destination, use_aerocapture_return=aero)
    body = dict(zip(("semi_major_axis_au", "eccentricity", "inclination_deg"), orbit),
                estimated_mass_kg=1e9, diameter_km=0.1)
    landed = calc.landing_config(config, tables)
    old = {(o["aero"], o["rendezvous_apsis"]): o for o in
           calc.asteroid_dv_options(body, config)}
    new = calc.asteroid_dv_options(body, landed)
    assert new and {o["aero"] for o in new} == {aero and destination == "mars_surface"}
    for o in new:
        was = old[o["aero"], o["rendezvous_apsis"]]
        assert o["dv_out_m_s"] == was["dv_out_m_s"]
        assert o["dv_ret_m_s"] == pytest.approx(max(300.0, was["dv_ret_m_s"] - burn))
    native = calc._native_dv_options(body, landed)
    if native is not None:
        assert native == calc._resolve_dv_options(new, landed)


def test_the_two_parts_of_the_moon_leg_make_the_whole():
    """Nothing falls between the cruise and the landing."""
    assert (trajectory.DV_NRHO_TO_LLO_KM_S + trajectory.DV_LUNAR_DESCENT_KM_S
            == trajectory.DV_NRHO_TO_LUNAR_SURFACE_KM_S)
