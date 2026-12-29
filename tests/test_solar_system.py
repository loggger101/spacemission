"""The solar system as a destination: a run to every hub, and what it keeps of each."""
import csv
import dataclasses
import io
import math
import os

import pandas as pd
import pytest

from spacemission import calc, economy, loading, ready

HEADER = ["name", "price_usd_per_kg", "in_space_utility", "delivery_destination"]


def table(tmp_path, *rows):
    """A config that reads a price table with these rows."""
    with open(tmp_path / "mineral_value_catalog.csv", "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh).writerows([HEADER, *rows])
    return dataclasses.replace(calc.CONFIG, input_dir=str(tmp_path), model_refinery=False)


BOTH = (["water", "7", "1", "leo"], ["iron, cast", "3.5", "0.25", "leo"], ["water", "9", "", "geo"])


def test_every_place_in_space_is_a_hub_and_the_solar_system_is_no_place():
    assert set(calc.DESTINATIONS) - set(calc.HUBS) == {"earth_surface", "solar_system"}
    with pytest.raises(ValueError):
        calc.delivery_architecture("solar_system")


def test_a_hub_reads_its_own_rows_as_the_table_it_would_have_been_given(tmp_path):
    """Its columns' types too: geo's blank must not turn leo's whole numbers to decimals."""
    config = dataclasses.replace(table(tmp_path, *BOTH), delivery_destination="leo")
    got = loading.load_prices(config)
    text = io.StringIO()
    csv.writer(text).writerows([HEADER, *BOTH[:2]])
    text.seek(0)
    pd.testing.assert_frame_equal(got, pd.read_csv(text))
    assert loading.load_prices(dataclasses.replace(config, delivery_destination="geo"))[
        "price_usd_per_kg"].dtype == "int64"


def test_a_hub_with_no_prices_stops_the_run(tmp_path):
    config = dataclasses.replace(table(tmp_path, *BOTH), delivery_destination="gto")
    with pytest.raises(ValueError, match="no prices for gto; it has them for leo, geo"):
        loading.load_prices(config)


@pytest.mark.parametrize("flown, rows, stamped", [
    ("solar_system", BOTH, None), ("leo", BOTH, None), ("mars_orbit", BOTH, "solar_system"),
    ("earth_surface", BOTH, "solar_system"), ("leo", BOTH[:1], None),
    ("solar_system", BOTH[:1], "leo"),
])
def test_what_a_price_table_may_be_flown_to(tmp_path, flown, rows, stamped):
    """The solar system's to any of its hubs; one hub's to that hub and nowhere else."""
    config = dataclasses.replace(table(tmp_path, *rows), delivery_destination=flown)
    assert ready.mismatch(config) == stamped


def sites(monkeypatch, missions, **settings):
    """Two hubs whose missions are looked up by (hub, asteroid)."""
    monkeypatch.setattr(calc, "evaluate_asteroid",
                        lambda row, _tables, config, _combos:
                        missions.get((config.delivery_destination, row["designation"])))
    base = dataclasses.replace(calc.CONFIG, **settings)
    return [({}, dataclasses.replace(base, delivery_destination=hub), []) for hub in ("leo", "geo")]


def mission(hub, cost, revenue):
    return dict(delivery_destination=hub, total_cost_usd=cost, gross_value_usd=revenue,
                profit_usd=revenue - cost)


MISSIONS = {("leo", "a"): mission("leo", 30.0, 10.0), ("geo", "a"): mission("geo", 200.0, 100.0),
            ("leo", "b"): mission("leo", 5.0, 0.0), ("geo", "c"): mission("geo", 9.0, 1.0)}
ROWS = [{"designation": name} for name in "abcd"]


def test_an_asteroid_is_kept_at_its_best_hub(monkeypatch):
    a, b, c, d = calc._evaluate_rows(ROWS, sites(monkeypatch, MISSIONS))
    assert a == {**MISSIONS["geo", "a"], "ratio_at_leo": 3.0, "ratio_at_geo": 2.0}
    assert b["ratio_at_leo"] == math.inf and math.isnan(b["ratio_at_geo"])     # earns nothing
    assert c["delivery_destination"] == "geo" and d is None
    assert "ratio_at_leo" not in MISSIONS["geo", "a"]


def test_the_best_hub_is_the_best_by_what_the_run_ranks_by(monkeypatch):
    a, *_ = calc._evaluate_rows(ROWS, sites(monkeypatch, MISSIONS, selection_objective="profit"))
    assert a["delivery_destination"] == "leo"


def test_one_place_gives_the_rows_it_gave(monkeypatch):
    """No column more, so a run to one place writes what it wrote."""
    one = sites(monkeypatch, MISSIONS)[:1]
    assert list(calc._evaluate_rows(ROWS, one)) == [
        MISSIONS["leo", "a"], MISSIONS["leo", "b"], None, None]


@pytest.mark.parametrize("wrong", [dict(apply_wacc_compounding=True), dict(economy_programmes=0),
                                   dict(economy_offers=0)])
def test_what_the_economy_cannot_answer_is_refused_before_anything_is_read(tmp_path, wrong):
    config = dataclasses.replace(calc.CONFIG, delivery_destination="solar_system",
                                 input_dir=str(tmp_path / "nothing"), **wrong)
    with pytest.raises(ValueError):
        calc.build_profitability_catalog(config)


def test_the_economy_is_offered_each_hubs_best(monkeypatch, tmp_path):
    results = pd.DataFrame({"designation": ["a", "b", "c"], "ratio_at_leo": [3.0, math.inf, 2.0],
                            "ratio_at_geo": [math.nan, 5.0, 4.0]})
    asked = {}

    def fly(hubs, programmes, _workers, say):
        asked.update({place: sorted(hub.targets) for place, hub in hubs.items()}, n=programmes)
        return economy.Economy(pd.DataFrame({"picked": [1, 2], "economy_ratio": [3.0, 2.5]}),
                               pd.DataFrame({"hub": ["leo"]}), pd.DataFrame({"good": ["water"]}))
    monkeypatch.setattr(economy, "fly", fly)
    config = dataclasses.replace(calc.CONFIG, output_dir=str(tmp_path), economy_offers=1,
                                 economy_programmes=2, optimise_programme_scale=False)
    said = economy.of_run(results, sites(monkeypatch, {}), pd.DataFrame(
        {"designation": ["a", "b", "c", "d"]}), config)
    assert asked == {"leo": ["c"], "geo": ["c"], "n": 2}
    assert (said["best_programmes"], said["best_ratio"]) == (2, 2.5)
    for entry in said["files"].values():
        assert os.path.exists(tmp_path / entry["name"]) and entry["rows"]
