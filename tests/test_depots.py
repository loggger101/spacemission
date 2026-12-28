# -*- coding: utf-8 -*-
"""calc 1.52.0: ships filled by several launches, refuelled at the depot and flown
again, and rigs that follow one another."""
import dataclasses

import pandas as pd
import pytest

from spacemission import calc


def at(destination, **settings):
    """The shipped settings at one destination."""
    return dataclasses.replace(calc.CONFIG, delivery_destination=destination, **settings)


PRICES = pd.DataFrame([
    dict(in_space_utility=1.0, terrestrial_price_usd_per_kg=2.0,
         price_before_processing_usd_per_kg=5_002.0, value_route="used in space"),
    dict(in_space_utility=0.5, terrestrial_price_usd_per_kg=10.0,
         price_before_processing_usd_per_kg=2_510.0, value_route="used in space"),
    # made there, so its price is held under what bringing it costs
    dict(in_space_utility=1.0, terrestrial_price_usd_per_kg=1.0,
         price_before_processing_usd_per_kg=901.0, value_route="used in space"),
    # sold on Earth: its price says nothing of the way there
    dict(in_space_utility=0.1, terrestrial_price_usd_per_kg=30_000.0,
         price_before_processing_usd_per_kg=60_000.0, value_route="shipped to Earth"),
])


def test_a_ships_fuel_pays_what_goods_from_earth_pay():
    assert calc.freight_usd_per_kg(PRICES) == 5_000.0
    assert calc.freight_usd_per_kg(PRICES.iloc[3:]) is None
    assert calc.freight_usd_per_kg(PRICES.drop(columns="in_space_utility")) is None


@pytest.mark.parametrize("destination", sorted(calc.DELIVERY_ARCHITECTURES))
def test_ships_fly_again_from_a_depot_in_orbit_only(destination):
    """Not from Earth, and not from a surface, where a lander stays."""
    config, tables = at(destination), {"minerals": PRICES}
    flown = calc.depot_config(config, tables)
    orbit = destination in ("leo", "gto", "geo", "cislunar", "mars_orbit")
    assert (getattr(flown, "_freight", None) == 5_000.0) == orbit
    off = at(destination, reuse_ships=False)
    assert calc.depot_config(off, tables) is off
    assert calc.depot_config(flown, tables) is flown


@pytest.mark.parametrize("most, want", [(0, [1]), (1, [1]), (2, [1, 2]), (3, [1, 2, 3]),
                                        (8, [1, 2, 4, 8]), (12, [1, 2, 4, 8, 12])])
def test_the_launch_counts_it_tries(most, want):
    assert calc.launch_counts(at("leo", max_launches_per_ship=most)) == want


def test_a_mission_pays_for_the_launches_it_needs():
    """Of eight launches of 45 tonnes each."""
    needs = [calc._launches_for(t * 1e3, 360e3, 8) for t in (1, 45, 46, 90, 91, 359, 360, 400)]
    assert needs == [1, 1, 2, 2, 3, 8, 8, 8]
    assert calc._launches_for(1e9, 45e3, 1) == 1


@pytest.mark.parametrize("campaigns, per_rig, away, trips, rigs_too, want", [
    (1, 3, 1, 5, True, (1, 0)),
    (6, 3, 1, 9, True, (1, 1)),         # one ship, and it takes the second rig along
    (6, 3, 1, 9, False, (2, 0)),        # it cannot: that rig needs a ship of its own
    (6, 3, 2, 9, True, (2, 1)),         # the ship is away for two launches
    (6, 3, 1, 2, True, (3, 1)),         # and here worn out after two flights
    (6, 6, 9, 9, True, (6, 0)),         # never back in time
])
def test_how_many_ships_a_line_of_launches_takes(campaigns, per_rig, away, trips,
                                                 rigs_too, want):
    assert calc._ships_built(campaigns, per_rig, away, trips, rigs_too) == want


def test_no_ship_is_in_two_places():
    """Every launch has a ship, no ship flies more than its trips, and a rig goes
    with every `per_rig`-th launch, on a new ship or another."""
    for campaigns in range(1, 25):
        for per_rig in (1, 3, 5):
            for away in (1, 2, 5):
                for trips in (2, 4):
                    for rigs_too in (True, False):
                        built, rigs = calc._ships_built(campaigns, per_rig, away, trips, rigs_too)
                        assert max(min(away, campaigns), -(-campaigns // trips)) <= built <= campaigns
                        assert 0 <= rigs <= min(campaigns - built, (campaigns - 1) // per_rig)
                        assert rigs_too or rigs == 0


def test_how_many_launches_fit_in_the_years():
    def slots(cadence, **kw):
        return calc._launch_slots(cadence, at("leo", **kw))
    assert slots(4.0) == 8 and slots(31.0) == 1
    assert slots(4.0, programme_launch_years=0.0) == 0
    assert slots(4.0, optimise_programme_scale=False) == 0
    assert slots(0.0) == 0


ROCKETS = [dict(name=name, payload_leo_kg=lift, usd_per_kg_to_leo=usd, fairing_volume_m3=room)
           for name, lift, usd, room in [
               ("big", 60_000.0, 2_500.0, 150.0), ("cheap", 45_000.0, 1_900.0, 450.0),
               ("beaten", 20_000.0, 2_600.0, 100.0), ("twin", 45_000.0, 1_900.0, 450.0),
               ("room unknown", 70_000.0, 1_000.0, None), ("roomy", 10_000.0, 9_000.0, 900.0)]]


def test_several_launches_use_the_rockets_no_other_one_beats():
    assert [v["name"] for v in calc._unbeaten(ROCKETS)] == ["big", "cheap", "twin", "roomy"]


def test_one_launch_still_tries_every_rocket():
    """And the rows come first, so a tie goes to the mission with one launch."""
    rows = [dict(v, status="operational", origin="earth_surface", availability="on sale")
            for v in ROCKETS]
    fuel = pd.DataFrame([dict(name="fuel", type="chemical", status="operational", isp_vac_s=450.0,
                              cost_usd_per_kg=5.0)])
    config = at("leo", candidate_vehicles=None, vehicle_access="any")
    combos = calc.candidate_combos({"vehicles": pd.DataFrame(rows), "propellants": fuel}, config)
    got = [(v["name"], calc._launches_of(v)) for v, _p in combos]
    assert got[:6] == [(v["name"], 1) for v in ROCKETS]
    assert got[6:] == [(name, n) for n in (2, 4, 8) for name in ("big", "cheap", "twin", "roomy")]
    capacity = {n: v[calc._VEHICLE_CONSTS_KEY][1] for (v, _p), (name, n) in zip(combos, got)
                if name == "cheap"}
    assert capacity == {n: n * 45_000.0 for n in (1, 2, 4, 8)}
