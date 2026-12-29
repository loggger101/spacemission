# -*- coding: utf-8 -*-
"""calc 1.52.0: programmes to every destination at once, in one set of markets."""
import concurrent.futures
import dataclasses
import math

import pandas as pd
import pytest

from spacemission import calc, economy

OPS = pd.DataFrame({"category": list(economy.DEVELOPMENT) + ["Other"], "value": [800.0, 200.0, 5.0]})
SETTINGS = dataclasses.replace(calc.CONFIG, nre_recurring_overlap_fraction=0.25,
                               contingency_fraction=0.2, hub_growth_per_yr=0.0)


def prices(route="shipped to Earth", local=None):
    """A price table of two commodities, one used there and one flown home."""
    return pd.DataFrame({
        "name": ["water", "platinum"], "market_id": ["in-space propellant", "platinum"],
        "value_route": ["used in space", route], "annual_market_kg": [1000.0, 50.0],
        "price_usd_per_kg": [70.0, 900.0], "in_space_utility": [1.0, 0.0],
        "local_supply_usd_per_kg": [local, None]})


# ---------------------------------------------------------------- one market
def test_cargo_flown_home_shares_one_earth():
    moon = economy.market_pools(prices(), "lunar_surface")
    mars = economy.market_pools(prices(), "mars_surface")
    assert moon[1] == mars[1] == ("earth", "platinum")
    assert moon[0] == ("lunar_surface", "in-space propellant") != mars[0]


ROW = dict(programme_missions=2, missions_per_ship=2, mission_duration_yr=5.0,
           campaign_cadence_yr=3.0, payload_mix="water 6,000kg; platinum 40kg")


def test_a_programme_takes_what_it_sells_and_no_more_than_there_is():
    # 2 missions, 1 ship: deliveries over 5 + 3 = 8 years, so one every 4
    sold = economy.sold_kg_per_yr(ROW, prices(), "lunar_surface", {})
    assert sold == {("lunar_surface", "in-space propellant"): 1000.0, ("earth", "platinum"): 10.0}
    left = economy._left(prices(), economy.market_pools(prices(), "mars_surface"), sold)
    assert list(left["annual_market_kg"]) == [1000.0, 40.0]


def test_rigs_that_follow_one_another_sell_over_all_their_years():
    """Six loads, three rigs of two in a row: 5 + 5 x 3 = 20 years, not 8."""
    row = dict(ROW, programme_missions=6, rigs_in_a_row=3.0)
    assert economy.years_a_load(row) == pytest.approx(20.0 / 6.0)
    assert economy.years_a_load(ROW) == 4.0


def test_the_years_a_load_are_the_models_own():
    """The window the model sold the row in, of which this is a copy."""
    from spacemission.cargo import _delivery_window_yr  # noqa: PLC0415
    for ships, loads in ((1, 4), (3, 12), (5, 5)):
        row = dict(programme_missions=loads, missions_per_ship=loads / ships,
                   mission_duration_yr=6.0, campaign_cadence_yr=2.5)
        assert economy.years_a_load(row) * loads == pytest.approx(6.0 + (loads / ships - 1) * 2.5)
    assert economy.years_a_load(dict(ROW)) == _delivery_window_yr(2, 1, 5.0, 3.0)


def test_unsorted_rock_uses_its_markets_too(monkeypatch):
    """A raw load has no payload mix, and once took nothing from anyone."""
    monkeypatch.setattr(calc, "asteroid_phase_table",
                        lambda target, minerals: [("water", 0.1, 1.0), ("platinum", 0.4, 1.0)])
    for blank in ("", None, float("nan")):
        row = dict(programme_missions=1, missions_per_ship=1, mission_duration_yr=1.0,
                   campaign_cadence_yr=0.0, payload_mix=blank, max_payload_kg=50.0)
        sold = economy.sold_kg_per_yr(row, prices(), "lunar_surface", {})
        assert sold == {("lunar_surface", "in-space propellant"): pytest.approx(10.0),
                        ("earth", "platinum"): pytest.approx(40.0)}
    monkeypatch.setattr(calc, "asteroid_phase_table", lambda target, minerals: [])
    with pytest.raises(ValueError):
        economy.sold_kg_per_yr(row, prices(), "lunar_surface", {})


# ---------------------------------------------------------------- development
def test_development_is_paid_once_and_nothing_else_is():
    hub, usd = economy.developed(economy.Hub(SETTINGS, {"ops": OPS, "minerals": prices()}, [], {}))
    assert usd == pytest.approx((800.0 * 0.75 + 200.0) * 1.2)
    assert list(hub.catalogs["ops"]["value"]) == [0.0, 0.0, 5.0]
    assert list(OPS["value"]) == [800.0, 200.0, 5.0]                # the table is not touched
    ship, software = economy.DEVELOPMENT
    source = open(calc.__file__, encoding="utf-8").read()
    assert '"%s"' % ship in source and '"%s"' % software in source  # the names it reads


# ---------------------------------------------------------------- all of it
PAY = {"mars_surface": 2.0, "lunar_surface": 1.0}


@pytest.fixture
def worlds(monkeypatch):
    """Two hubs, and a model in which Mars pays twice what the Moon does until one
    programme has filled it.  A mission digs 600 kg and sells 1,000 kg of water a year."""
    def evaluate(target, catalogs, config, combos):
        """One mission into what is left of the market."""
        left = catalogs["minerals"]["annual_market_kg"].iloc[0]
        if target["estimated_mass_kg"] < 600.0:
            return None
        return dict(programme_missions=1, missions_per_ship=1, mission_duration_yr=1.0,
                    campaign_cadence_yr=1.0, payload_mix="water 1,000kg",
                    feed_processed_kg=600.0, isru_feed_kg=0.0,
                    total_cost_usd=target["cost"] + catalogs["ops"]["value"].sum(),
                    gross_value_usd=PAY[config.delivery_destination] * min(1000.0, left) + 1.0,
                    where=config.delivery_destination)

    monkeypatch.setattr(calc, "evaluate_asteroid", evaluate)

    def hubs(mass=1e9, **costs):
        """The same asteroids offered to both."""
        targets = {n: {"designation": n, "cost": c, "estimated_mass_kg": mass}
                   for n, c in costs.items()}
        return {place: economy.Hub(dataclasses.replace(SETTINGS, delivery_destination=place),
                                   {"minerals": prices(), "ops": OPS}, [], targets)
                for place in PAY}
    return hubs


def test_the_second_programme_goes_where_there_is_still_a_market(worlds):
    out = economy.fly(worlds(x=4000.0, y=4400.0), 3).programmes
    assert list(out["where"])[:2] == ["mars_surface", "lunar_surface"]
    assert list(out["designation" if "designation" in out else "picked"])[:1] == [1]
    assert list(out["picked"]) == [1, 2, 3]
    assert list(out["alone_ratio"] < out["ratio"]) == [False, False, True]     # both are full


def test_one_asteroid_supplies_two_hubs_while_its_rock_lasts(worlds):
    out = economy.fly(worlds(x=4000.0), 5)
    assert list(out.programmes["where"]) == ["mars_surface", "lunar_surface"]  # once each
    assert len(economy.fly(worlds(mass=1000.0, x=4000.0), 5).programmes) == 1  # 600 of 1,000 kg gone


def test_a_programme_says_what_it_earns_a_year(worlds, monkeypatch):
    once = calc.evaluate_asteroid
    monkeypatch.setattr(calc, "evaluate_asteroid", lambda *a: (
        lambda row: row and dict(row, programme_missions=6, missions_per_ship=3,
                                 mission_duration_yr=4.0, campaign_cadence_yr=2.0))(once(*a)))
    rows = economy.fly(worlds(x=4000.0), 1).programmes      # 4 years, then 2 more and 2 more
    assert list(rows["revenue_usd_per_yr"]) == [pytest.approx(rows["programme_revenue_usd"][0] / 8.0)]


def test_the_economy_pays_for_development_once(worlds):
    """And the best number of programmes is where the ratio of all of it is lowest."""
    out = economy.fly(worlds(x=4000.0, y=4400.0, z=90000.0), 9)
    rows, once = out.programmes, (800.0 * 0.75 + 200.0) * 1.2
    assert rows["economy_cost_usd"].iloc[0] == pytest.approx(once + 4005.0)
    assert rows["economy_cost_usd"].iloc[-1] == pytest.approx(
        once + rows["programme_cost_usd"].sum())
    assert rows["economy_revenue_usd"].iloc[-1] == pytest.approx(rows["programme_revenue_usd"].sum())
    ratios = rows["economy_cost_usd"] / rows["economy_revenue_usd"]
    assert list(rows["economy_ratio"]) == list(ratios)
    assert ratios[out.best() - 1] == ratios.min() < ratios.iloc[-1]


def test_the_ledger_says_who_supplies_a_hub(worlds):
    out = economy.fly(worlds(x=4000.0), 1)
    book = out.hubs.set_index("hub")
    assert list(book["market"]) == ["in-space propellant"] * 2      # Earth is not a hub in space
    assert book.loc["mars_surface", ["wanted_kg_per_yr", "supplied_kg_per_yr", "from_asteroids"]
                    ].tolist() == [1000.0, 1000.0, 1.0]
    assert book.loc["lunar_surface", "from_asteroids"] == 0.0
    assert set(book["otherwise_from"]) == {"Earth"}
    goods = out.goods.iloc[0]
    assert (goods["hub"], goods["good"], goods["kg_per_yr"]) == ("mars_surface", "water", 1000.0)
    made = economy.Hub(SETTINGS, {"minerals": prices(local=70.0)}, [], {})
    assert economy.ledger({"lunar_surface": made}, {})["otherwise_from"].tolist() == ["its own base"]


# ---------------------------------------------------------------- hubs that grow
MARS = ("mars_surface", "in-space propellant")


def growing(rate, years=30.0):
    return dataclasses.replace(SETTINGS, hub_growth_per_yr=rate, programme_launch_years=years)


def test_a_hub_that_gets_all_it_wants_grows_by_the_rate_every_year():
    """And wants, over the years, the average of the first year's and the last's."""
    for rate, years in ((0.05, 30), (0.09, 10)):
        average = sum((1.0 + rate) ** year for year in range(years)) / years
        full = {MARS: 1000.0 * average}
        assert economy.hub_size(prices(), "mars_surface", full, growing(rate, years)
                                ) == pytest.approx(average)


def test_half_supplied_grows_at_half_the_rate():
    average = sum(1.025 ** year for year in range(30)) / 30
    half = {MARS: 0.5 * 1000.0 * average}
    assert economy.hub_size(prices(), "mars_surface", half, growing(0.05)) == pytest.approx(average)


def test_nobody_supplies_it_so_it_stays_as_it_is():
    for taken in ({}, {("lunar_surface", "in-space propellant"): 900.0}, {("earth", "platinum"): 9.0}):
        assert economy.hub_size(prices(), "mars_surface", taken, growing(0.05)) == 1.0
    for config in (growing(0.0), growing(0.05, years=0.0)):
        assert economy.hub_size(prices(), "mars_surface", {MARS: 1000.0}, config) == 1.0


def test_what_is_flown_home_neither_grows_a_hub_nor_grows_with_it():
    pools = economy.market_pools(prices(), "mars_surface")
    left = economy._left(prices(), pools, {MARS: 1000.0, ("earth", "platinum"): 10.0}, 1.5)
    assert list(left["annual_market_kg"]) == [500.0, 40.0]


def grown(hubs, rate=0.05):
    return {place: hub._replace(config=dataclasses.replace(hub.config, hub_growth_per_yr=rate))
            for place, hub in hubs.items()}


def test_a_hub_that_was_supplied_wants_more(worlds):
    """Both were full after two; now the third finds what Mars has grown by."""
    flat = economy.fly(worlds(x=4000.0, y=4400.0), 3)
    out = economy.fly(grown(worlds(x=4000.0, y=4400.0)), 3)
    assert list(out.programmes["where"]) == ["mars_surface", "mars_surface", "lunar_surface"]
    assert list(out.programmes["ratio"])[:1] == list(flat.programmes["ratio"])[:1]
    assert flat.programmes["ratio"][2] > out.programmes["ratio"][2]
    assert list(flat.programmes["hub_size"]) == [1.0, 1.0, 1.0]
    assert 1.0 < out.programmes["hub_size"][0] < out.programmes["hub_size"][1]
    book, before = out.hubs.set_index("hub"), flat.hubs.set_index("hub")
    size = out.programmes["hub_size"][1]
    assert book.loc["mars_surface", "hub_size"] == size
    assert book.loc["mars_surface", "wanted_kg_per_yr"] == pytest.approx(1000.0 * size)
    assert before.loc["mars_surface", ["hub_size", "wanted_kg_per_yr"]].tolist() == [1.0, 1000.0]
    assert (book["supplied_kg_per_yr"] <= book["wanted_kg_per_yr"] * (1 + 1e-12)).all()


def test_an_offer_nobody_could_fly_is_asked_again_once_the_hub_has_grown(worlds, monkeypatch):
    """`big` wants more of a market than there is, until `small` has made the hub grow."""
    once = calc.evaluate_asteroid

    def picky(target, catalogs, config, combos):
        """One mission, for `big` only to a market of 1,100 kg or more."""
        left = catalogs["minerals"]["annual_market_kg"].iloc[0]
        if target["designation"] == "big" and left < 1100.0:
            return None
        return once(target, catalogs, config, combos)
    monkeypatch.setattr(calc, "evaluate_asteroid", picky)
    offers = dict(small=4000.0, big=100.0)
    assert len(economy.fly(worlds(**offers), 9).programmes) == 2
    out = economy.fly(grown(worlds(**offers), 0.2), 9).programmes
    assert [round(cost) for cost in out["total_cost_usd"]] == [4005, 105, 4005, 105]
    assert out["ratio"][1] < out["ratio"][0]


def test_how_many_processes_there_are_changes_nothing(worlds, monkeypatch):
    """Even where an offer does better in a smaller market, as a search now and then does."""
    once = calc.evaluate_asteroid

    def lucky(target, catalogs, config, combos):
        """`late` is found a far cheaper mission once a market is not whole."""
        row = once(target, catalogs, config, combos)
        if row and target["designation"] == "late" and row["gross_value_usd"] < 1001.0:
            row["total_cost_usd"] = 1.0
        return row
    monkeypatch.setattr(calc, "evaluate_asteroid", lucky)
    monkeypatch.setattr(economy.concurrent.futures, "ProcessPoolExecutor",
                        lambda _n, **how: concurrent.futures.ThreadPoolExecutor(1, **how))
    offers = dict(a=4000.0, b=4100.0, c=4200.0, late=8400.0)   # to Mars just behind `a` to the Moon
    runs = [economy.fly(worlds(**offers), 8, workers).programmes for workers in (1, 2, 5)]
    for other in runs[1:]:
        pd.testing.assert_frame_equal(runs[0], other)


def test_growth_below_nothing_is_refused():
    with pytest.raises(ValueError, match="hub_growth_per_yr"):
        economy.config_check(growing(-0.01))


def test_interest_is_refused(worlds):
    hubs = {place: hub._replace(config=dataclasses.replace(hub.config, apply_wacc_compounding=True))
            for place, hub in worlds(x=1.0).items()}
    with pytest.raises(ValueError, match="interest"):
        economy.fly(hubs, 1)


def test_the_best_of_a_results_file():
    rows = pd.DataFrame({"designation": ["a", "b", "c", "d"], "total_cost_usd": [4.0, 1.0, 9.0, 1.0],
                         "gross_value_usd": [1.0, 1.0, 1.0, 0.0]})
    assert economy.best_of(rows, 2) == ["b", "a"]
    assert not math.isnan(len(economy.best_of(rows, 9)))
