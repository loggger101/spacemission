# -*- coding: utf-8 -*-
"""calc 1.52.0: a hold that comes up in as many pieces as the ship has launches."""
import dataclasses
import math
import pickle

import pandas as pd
import pytest

from spacemission import calc

VEHICLES = pd.DataFrame({"name": ["R"], "status": ["operational"], "availability": ["open"],
                         "payload_leo_kg": [1e4], "usd_per_kg_to_leo": [5e3],
                         "fairing_volume_m3": [400.0]})
FUELS = pd.DataFrame({"name": ["now"], "type": ["electric"], "status": ["operational"],
                      "isp_vac_s": 3000.0})
ORBITS = ("leo", "gto", "geo", "cislunar", "mars_orbit")


def at(destination, **settings):
    """The shipped settings at one destination."""
    return dataclasses.replace(calc.CONFIG, delivery_destination=destination, **settings)


def grids(config):
    """`[(launches, pieces, pieces another row answers for)]` of every grid flown."""
    combos = calc.candidate_combos({"vehicles": VEHICLES, "propellants": FUELS}, config)
    combos = pickle.loads(pickle.dumps(combos))                 # as a worker gets it
    return [[(calc._launches_of(v), calc._hold(v, 400.0, config, False)[1], calc._hold_over(v))
             for v, _p in grid] for grid in (combos, *combos.joined)]


@pytest.mark.parametrize("destination", sorted(calc.DELIVERY_ARCHITECTURES))
def test_only_a_ship_that_stays_in_orbit_has_a_hold_in_pieces(destination):
    one = [(n, 1, 0) for n in (1, 2, 4, 8)]
    pieces = [[(2, 2, 1), (4, 2, 1), (8, 2, 1)], [(4, 4, 2), (8, 4, 2)], [(8, 8, 4)]]
    assert grids(at(destination)) == [one] + (pieces if destination in ORBITS else [])


def test_it_is_a_switch_and_needs_a_second_launch():
    assert grids(at("leo", hold_in_pieces=False)) == [[(n, 1, 0) for n in (1, 2, 4, 8)]]
    assert grids(at("leo", max_launches_per_ship=1)) == [[(1, 1, 0)]]


@pytest.mark.parametrize("destination, aero, bag, want", [
    ("leo", False, 0.0, (100.0, 4)),
    ("leo", False, 60.0, (100.0, 4)),            # smaller than the fairing's share
    ("leo", False, 1000.0, (1000.0, 4)),
    ("leo", True, 1000.0, (100.0, 1)),           # whole, behind one shield
    ("earth_surface", False, 1000.0, (100.0, 1)),
    ("lunar_surface", False, 1000.0, (100.0, 1)),
])
def test_what_a_piece_takes_and_how_many(destination, aero, bag, want):
    config = at(destination, hold_bag_m3=bag)
    assert calc._hold(dict(launches=4, hold_pieces=4), 400.0, config, aero) == want


def test_a_piece_is_the_share_of_the_fairing_that_is_set():
    assert calc._hold({}, 400.0, at("leo", hold_fairing_share=0.5), False) == (200.0, 1)


def test_the_pieces_it_brings_are_the_ones_it_fills():
    """Of four of 100 m3."""
    fills = [calc._launches_for(m3, 400.0, 4) for m3 in (1.0, 100.0, 100.1, 250.0, 400.0)]
    assert fills == [1, 1, 2, 3, 4]


def test_the_engine_is_told_the_same():
    config = at("leo", hold_bag_m3=150.0)
    told = calc._hold_dict(dict(launches=8, hold_pieces=4, hold_over=2), 400.0, config)
    assert told == dict(hold_piece_m3=150.0, hold_most=4, hold_over=2, hold_entry_m3=100.0)
    assert math.isclose(told["hold_entry_m3"], calc._hold({}, 400.0, config, True)[0])
