"""The solar system as one economy: eight places that buy, and what is flown between them.

    py stage4.py --destination solar_system ...     # a run that ends in it
    py -m spacemission.economy --help                # from results already there

Every row of a results file is priced as the only programme there is.  Two rows that
both sell water at the same depot each get the whole of that depot's market, and each
pays to develop the same ship.  That is right for ranking asteroids and wrong the moment
two of them are flown.  Here they are flown together:

- **A hub is a place that buys.**  Each destination is one: so many kilograms a year of
  each kind of good, at what the good would cost to bring from Earth or to make on the
  spot, whichever is less (Stage 2's table).  Earth is one more, for what is flown home.
- **A programme fills part of a hub's market for good.**  It takes the kilograms a year
  it sells, and the next one finds only what is left.  Nothing is given back.
- **A hub that is supplied grows** (`hub_growth_per_yr`), and wants more of everything:
  `hub_size` says how many times what it wanted at first.
- **An asteroid may supply several hubs,** a programme for each, out of one body of rock.
- **The ship and the mining software are developed once,** by whoever flies first.

`fly` picks programmes one at a time, over every hub at once: always the one with the
lowest cost over revenue in what the others have left.  The model is asked again each
time rather than the old row corrected, because a smaller market wants a smaller load,
another fleet or another asteroid.  After each it writes down what the whole economy has
cost and earned so far, so `best` is how many programmes to fly for the best ratio.

All programmes run at the same time, which is the strict reading: a real schedule would
let some follow others.  A body of rock only ever shrinks, and so does the market of a hub
that did not grow, so what an offer was worth earlier is a bound on what it is worth now,
and only the offers at the top of the list are priced again.  A hub that did grow has all
of its offers priced again.
"""
import argparse
import concurrent.futures
import hashlib
import copy
import dataclasses
import heapq
import math
import os
from typing import Any, Dict, List, NamedTuple, Optional, Set, Tuple

import numpy as np
import pandas as pd

from . import calc

Pool = Tuple[str, str]          # (where it is bought, the market's id)
Offer = Tuple[str, str]         # (the hub, the asteroid's designation)
EARTH = "earth"
# How many offers are priced again at once.  Not the number of processes: a search now and
# then finds a better mission in a smaller market, so how many are asked shows in what is
# picked, and a run must come out the same on any computer.
AT_ONCE = 8
DEVELOPMENT = ("Spacecraft development (NRE)", "Autonomous mining control & AI (NRE)")


class Hub(NamedTuple):
    """One destination as Stage 4 loads it, and the asteroids that may supply it."""
    config: Any
    catalogs: Dict[str, pd.DataFrame]
    combos: list
    targets: Dict[str, dict]            # designation -> its catalog row


class Economy(NamedTuple):
    """What was flown, what each hub got of what it wanted, and what the ships carried."""
    programmes: pd.DataFrame
    hubs: pd.DataFrame
    goods: pd.DataFrame

    def best(self) -> int:
        """How many of the programmes, in the order picked, give the best ratio."""
        ratio = self.programmes["economy_ratio"]
        return int(self.programmes["picked"][ratio.idxmin()])


def open_hub(config: Any, designations: List[str]) -> Hub:
    """Read one destination's tables and the named asteroids."""
    config = copy.copy(config)
    catalogs = calc.load_all_catalogs(config)
    calc.integrity_check(catalogs, config)
    calc.destination_check(catalogs, config, calc.delivery_architecture)
    calc.market_config_check(config)
    combos = calc.candidate_combos(catalogs, config)
    rows = catalogs.pop("asteroids")
    rows = rows[rows["designation"].astype(str).isin(set(map(str, designations)))]
    return Hub(config, catalogs, combos,
               {str(r["designation"]): r for r in rows.to_dict("records")})


def config_check(config: Any) -> None:
    """Refuse what the economy cannot answer, before hours are spent on its offers."""
    if config.apply_wacc_compounding:
        raise ValueError("development paid once has no interest charged on it: "
                         "turn apply_wacc_compounding off")
    if config.economy_programmes < 1 or config.economy_offers < 1:
        raise ValueError("economy_programmes and economy_offers must be 1 or more, not %r and %r"
                         % (config.economy_programmes, config.economy_offers))
    if not 0.0 <= config.hub_growth_per_yr < math.inf:
        raise ValueError("hub_growth_per_yr must be 0 or more, not %r" % config.hub_growth_per_yr)
    if config.hub_results:
        if "{}" not in config.hub_results:
            raise ValueError("hub_results needs {} where the hub's name goes: %r"
                             % config.hub_results)
        for hub in calc.HUBS:
            if not os.path.exists(config.hub_results.format(hub)):
                raise ValueError("no finished result for %s at %s"
                                 % (hub, config.hub_results.format(hub)))


# The columns a hub's result is picked by, and the ones it is held to.
PICKED_BY = ["designation", "total_cost_usd", "gross_value_usd", "profit_usd"]
HELD_TO = ["delivery_destination", "pipeline_version"]
FLOWN_AGAIN = 60                # asteroids a hub, a second's work or two


def joined(asteroids: pd.DataFrame, sites: list, config: Any) -> pd.DataFrame:
    """A solar system run's rows out of every hub's own finished result.

    Such a run flies each asteroid to each hub and keeps the best, and what it flies to a
    hub is what that hub's own run wrote.  So the rows are in those files already, and
    this is `calc._evaluate_rows` reading them: the same pick, the same order, the same
    numbers, since a CSV read with "round_trip" gives back every bit.

    Refused are results of another version or place, or with an asteroid this run has
    not got.  Other settings or prices show in no column, so `FLOWN_AGAIN` asteroids a hub
    are flown again, and must come out the same to the bit.  That finds a setting most
    missions feel, and can miss one that moves a few: spaceruns, which holds a whole run to
    one commit, is what rules that out.
    """
    at = {name: n for n, name in enumerate(asteroids["designation"].astype(str))}
    if len(at) != len(asteroids):
        raise ValueError("two asteroids share a designation, so results cannot be told apart")
    on_profit = calc._selects_on_profit(config.selection_objective)
    best, pick = np.full(len(at), np.inf), np.full(len(at), -1)
    ratios, paths = {}, [config.hub_results.format(site[1].delivery_destination) for site in sites]
    for n, (path, site) in enumerate(zip(paths, sites)):
        place = site[1].delivery_destination
        found = _read(path, PICKED_BY + HELD_TO)
        for column, wanted in zip(HELD_TO, (place, config.pipeline_version)):
            other = found[column][found[column].astype(str) != wanted]
            if len(other):
                raise ValueError("%s has %s %s, and this run wants %s"
                                 % (path, column, other.iloc[0], wanted))
        where = found["designation"].map(at)
        if where.isna().any() or where.duplicated().any():
            raise ValueError("%s is not of this catalog: %s"
                             % (path, found["designation"][where.isna() | where.duplicated()].iloc[0]))
        where = where.to_numpy(dtype=np.int64)
        cost, value = (found[c].to_numpy(dtype=float) for c in PICKED_BY[1:3])
        ratio = np.divide(cost, value, out=np.full(len(cost), np.inf), where=value > 0.0)
        _hold(path, site, asteroids, where, cost, value)
        by = -found["profit_usd"].to_numpy(dtype=float) if on_profit else ratio
        better = (pick[where] < 0) | (by < best[where])      # the first hub keeps a tie
        best[where[better]], pick[where[better]] = by[better], n
        ratios[calc.RATIO_AT % place] = np.full(len(at), np.nan)
        ratios[calc.RATIO_AT % place][where] = ratio
    parts = []
    for n, path in enumerate(paths):
        rows = _read(path)
        rows.index = rows["designation"].map(at)
        parts.append(rows[pick[rows.index] == n])
        del rows
    out = pd.concat(parts).sort_index()
    out = out.drop(columns=calc.TAGS).assign(**{c: r[out.index] for c, r in ratios.items()})
    return out.reset_index(drop=True).copy()        # one piece, where a CSV reads as many


def _read(path: str, columns: Optional[List[str]] = None) -> pd.DataFrame:
    """A result as it was written, every number to the bit."""
    got = pd.read_csv(path, dtype={"designation": str}, float_precision="round_trip",
                      low_memory=False, usecols=columns)
    return got if columns is None else got[columns]


def _hold(path: str, site: tuple, asteroids: pd.DataFrame, where: Any, cost: Any,
          value: Any) -> None:
    """Fly a few of a result's asteroids again: its best, and some from end to end."""
    if not len(where):
        return
    again = {int(np.argmin(np.where(value > 0.0, cost / np.where(value > 0.0, value, 1.0),
                                    np.inf)))}
    again.update(np.linspace(0, len(where) - 1, FLOWN_AGAIN - 1).round().astype(int).tolist())
    for n in sorted(again):
        row, = calc._iter_row_dicts(asteroids.iloc[[where[n]]])
        mission = calc.evaluate_asteroid(row, *site) or {}
        if (mission.get("total_cost_usd"), mission.get("gross_value_usd")) != (cost[n], value[n]):
            raise ValueError("%s is not what this run would fly: %s, flown again, costs %s and "
                             "not %s. Its settings, prices or catalog were other ones"
                             % (path, row["designation"], mission.get("total_cost_usd"), cost[n]))


def developed(hub: Hub) -> Tuple[Hub, float]:
    """The hub once the ship and the software exist, and what developing them cost."""
    ops, config = hub.catalogs["ops"], hub.config
    paid = ops.copy()
    paid.loc[paid["category"].isin(DEVELOPMENT), "value"] = 0.0
    ship, software = (calc._ops_value(ops, name, default=0.0) for name in DEVELOPMENT)
    shared = min(max(config.nre_recurring_overlap_fraction, 0.0), 1.0)
    return (hub._replace(catalogs={**hub.catalogs, "ops": paid}),
            (ship * (1.0 - shared) + software) * (1.0 + config.contingency_fraction))


def market_pools(minerals: pd.DataFrame, destination: str) -> List[Pool]:
    """The market each row of a price table sells into, shared across destinations."""
    ids = minerals["market_id"] if "market_id" in minerals else minerals["name"]
    home = minerals["value_route"].isin(["shipped to Earth", "terrestrial"])
    return [(EARTH if h or destination == "earth_surface" else destination, str(i))
            for h, i in zip(home, ids)]


def cargo_kg(row: Dict[str, Any], minerals: pd.DataFrame,
             target: Dict[str, Any]) -> Dict[str, float]:
    """What a mission carries, by phase.

    A concentrated load is written out in the row.  A raw one is not: it is the
    body's own rock, in the body's own proportions, as Stage 4 sells it.
    """
    mix = str(row.get("payload_mix") or "")
    parts = [p.rpartition(" ") for p in mix.split("; ") if p.endswith("kg")]
    if parts:
        return {phase: float(kg[:-2].replace(",", "")) for phase, _, kg in parts}
    phases = calc.asteroid_phase_table(target, minerals)
    whole = sum(frac for _name, frac, _usd in phases)
    if not whole > 0.0:
        raise ValueError("%s: neither a payload mix nor a composition"
                         % target.get("designation"))
    out: Dict[str, float] = {}
    for name, frac, _usd in phases:
        out[name] = out.get(name, 0.0) + float(row["max_payload_kg"]) * frac / whole
    return out


def years_a_load(row: Dict[str, Any]) -> float:
    """The years of a market behind one load, as the row itself was priced.

    From the first launch to the last arrival, rigs that follow one another
    included, over the loads that arrive.
    """
    waves = float(row["missions_per_ship"]) * float(row.get("rigs_in_a_row") or 1.0)
    return (float(row["mission_duration_yr"])
            + (waves - 1.0) * float(row["campaign_cadence_yr"])) / float(row["programme_missions"])


def sold_kg_per_yr(row: Dict[str, Any], minerals: pd.DataFrame, destination: str,
                   target: Dict[str, Any]) -> Dict[Pool, float]:
    """What a programme sells a year in each market, up to that market's ceiling.

    Cargo sold past a ceiling at a discount takes nothing from anyone: the market
    is already full.
    """
    markets = calc.market_table(minerals)
    where = {str(i): pool for i, pool in
             zip(minerals["market_id"] if "market_id" in minerals else minerals["name"],
                 market_pools(minerals, destination))}
    window = years_a_load(row)
    out: Dict[Pool, float] = {}
    for phase, kg in cargo_kg(row, minerals, target).items():
        key, ceiling = calc.phase_market_key(markets, phase), calc.phase_market_kg(markets, phase)
        if ceiling == float("inf") or key not in where:
            continue
        out[where[key]] = min(ceiling, out.get(where[key], 0.0) + kg / window)
    return out


def wants(minerals: pd.DataFrame, destination: str) -> Dict[Pool, float]:
    """The kilograms a year a hub wants in each of its own markets before it has grown."""
    out: Dict[Pool, float] = {}
    for pool, kg in zip(market_pools(minerals, destination), minerals["annual_market_kg"]):
        if pool[0] != EARTH and 0.0 < kg < math.inf:
            out[pool] = max(out.get(pool, 0.0), float(kg))
    return out


def hub_size(minerals: pd.DataFrame, destination: str, taken: Dict[Pool, float],
             config: Any) -> float:
    """How many times what it wanted at first a hub wants, for what asteroids bring it.

    `hub_growth_per_yr` is what it grows by a year if they bring everything, by mass, and
    a share of it brings that share of the rate.  The size is the average of the years
    programmes fly in, the first of them 1.  A larger hub is less well supplied by the same
    cargo, so the share and the size are found together.
    """
    rate, years = config.hub_growth_per_yr, config.programme_launch_years
    wanted = wants(minerals, destination)
    brought = sum(taken.get(pool, 0.0) for pool in wanted)
    if not (rate > 0.0 and years > 0.0 and brought > 0.0):
        return 1.0

    def average(share: float) -> float:
        """Its size over the years at one share."""
        return math.expm1(years * math.log1p(rate * share)) / (rate * share * years)

    low, high, all_of_it = 0.0, 1.0, sum(wanted.values())
    for _ in range(60):
        share = 0.5 * (low + high)
        low, high = (share, high) if share * average(share) * all_of_it < brought else (low, share)
    return max(1.0, average(high))


def _left(minerals: pd.DataFrame, pools: List[Pool], taken: Dict[Pool, float],
          size: float = 1.0) -> pd.DataFrame:
    """A price table of a hub grown to `size`, with what has been sold out of its ceilings."""
    out = minerals.copy()
    wanted = [kg if pool[0] == EARTH else kg * size
              for kg, pool in zip(minerals["annual_market_kg"], pools)]
    out["annual_market_kg"] = [
        kg if pool not in taken else max(0.0, float(kg) - taken[pool])
        for kg, pool in zip(wanted, pools)]
    return out


def _now(hub: Hub, place: str, taken: Dict[Pool, float]) -> pd.DataFrame:
    """A hub's price table as the programmes so far leave it."""
    minerals = hub.catalogs["minerals"]
    return _left(minerals, market_pools(minerals, place), taken,
                 hub_size(minerals, place, taken, hub.config))


class _Now:
    """The hubs as one round of picks finds them, in this process."""
    hubs: Dict[str, Hub] = {}
    at: Optional[int] = None
    tables: Dict[str, pd.DataFrame] = {}


def _enter(hubs: Dict[str, Hub]) -> None:
    """Hand a process the hubs, as they were before anybody flew."""
    _Now.hubs, _Now.at, _Now.tables = hubs, None, {}


def _price(offer: Offer, at: int, taken: Dict[Pool, float], dug: Dict[str, float]):
    """`(row, cost over revenue)` of one asteroid at one hub after `at` programmes."""
    place, name = offer
    if _Now.at != at:
        _Now.at, _Now.tables = at, {}
    hub = _Now.hubs[place]
    if place not in _Now.tables:
        _Now.tables[place] = _now(hub, place, taken)
    target = hub.targets[name]
    if name in dug:
        target = {**target, "estimated_mass_kg": float(target["estimated_mass_kg"]) - dug[name]}
        if not target["estimated_mass_kg"] > 0.0:
            return None, math.inf
    row = calc.evaluate_asteroid(target, {**hub.catalogs, "minerals": _Now.tables[place]},
                                 hub.config, hub.combos)
    if row is None or not row["gross_value_usd"] > 0.0:
        return None, math.inf
    return row, row["total_cost_usd"] / row["gross_value_usd"]


def fly(hubs: Dict[str, Hub], programmes: int, workers: int = 1,
        say=lambda text: None) -> Economy:
    """The best `programmes` programmes over every hub, in the order picked.

    Each row of `Economy.programmes` is the model's own, with `picked`, `alone_ratio`
    (what the offer was worth with every market empty and no hub grown) and `ratio` (after
    the ones before it), both with development paid for by others; `programme_cost_usd` and
    `programme_revenue_usd` over all its missions, and `revenue_usd_per_yr` while it flies;
    `hub_size`, how large its hub is once it is supplied too; and `economy_cost_usd`,
    `economy_revenue_usd` and `economy_ratio`, everything flown so far with the development
    once.  An asteroid supplies a hub once.  It comes out the same for any `workers`.
    """
    for hub in hubs.values():
        config_check(hub.config)
    paid = {place: developed(hub) for place, hub in hubs.items()}
    ready = {place: hub for place, (hub, _usd) in paid.items()}
    cost = max((usd for _hub, usd in paid.values()), default=0.0)
    revenue = 0.0
    taken: Dict[Pool, float] = {}
    dug: Dict[str, float] = {}
    picked: List[dict] = []
    flown: Set[Offer] = set()
    goods: List[dict] = []
    _enter(ready)
    pool = concurrent.futures.ProcessPoolExecutor(workers, initializer=_enter, initargs=(ready,)) \
        if workers > 1 else None

    def price(offers: List[Offer]) -> list:
        """Every one of them in what is left now."""
        if pool is None:
            return [_price(offer, len(picked), taken, dug) for offer in offers]
        jobs = [pool.submit(_price, offer, len(picked), taken, dug) for offer in offers]
        return [job.result() for job in jobs]

    try:
        offers = [(place, name) for place, hub in ready.items() for name in hub.targets]
        alone = {offer: ratio for offer, (_row, ratio) in zip(offers, price(offers))}
        heap = [(ratio, offer, -1, None) for offer, ratio in alone.items() if ratio < math.inf]
        heapq.heapify(heap)
        say("%d offers priced, %d of them can be flown" % (len(offers), len(heap)))
        while heap and len(picked) < programmes:
            if heap[0][2] != len(picked):   # priced before the last pick: price the top again
                old = [heapq.heappop(heap) for _ in range(min(AT_ONCE, len(heap)))]
                stale = [entry[1] for entry in old if entry[2] != len(picked)]
                for entry in old:
                    if entry[2] == len(picked):
                        heapq.heappush(heap, entry)
                for offer, (row, ratio) in zip(stale, price(stale)):
                    if ratio < math.inf:
                        heapq.heappush(heap, (ratio, offer, len(picked), row))
                continue
            ratio, (place, name), _at, row = heapq.heappop(heap)
            hub, flights = ready[place], float(row["programme_missions"])
            minerals, target = _now(hub, place, taken), hub.targets[name]
            before = hub_size(hub.catalogs["minerals"], place, taken, hub.config)
            sold = sold_kg_per_yr(row, minerals, place, target)
            for where, kg in sold.items():
                taken[where] = taken.get(where, 0.0) + kg
            size = hub_size(hub.catalogs["minerals"], place, taken, hub.config)
            dug[name] = dug.get(name, 0.0) + flights * (
                float(row["feed_processed_kg"]) + float(row["isru_feed_kg"] or 0.0))
            cost += flights * row["total_cost_usd"]
            revenue += flights * row["gross_value_usd"]
            window = years_a_load(row)
            goods += [dict(picked=len(picked) + 1, hub=place, designation=name, good=good,
                           kg_per_yr=kg / window)
                      for good, kg in cargo_kg(row, minerals, target).items() if kg > 0.0]
            picked.append({
                "picked": len(picked) + 1, "alone_ratio": alone[place, name], "ratio": ratio,
                "programme_cost_usd": flights * row["total_cost_usd"],
                "programme_revenue_usd": flights * row["gross_value_usd"],
                "revenue_usd_per_yr": row["gross_value_usd"] / window, "hub_size": size,
                "economy_cost_usd": cost, "economy_revenue_usd": revenue,
                "economy_ratio": cost / revenue, **row})
            say("%3d  %-13s %-12s %7.3f alone, %7.3f now, %7.3f all together"
                % (len(picked), place, name, alone[place, name], ratio, cost / revenue))
            flown.add((place, name))
            if size > before:       # no bound holds here any more, so all of it is asked again
                heap = [entry for entry in heap if entry[1][0] != place] + [
                    (0.0, (place, other), -1, None) for other in hub.targets
                    if (place, other) not in flown]
                heapq.heapify(heap)
    finally:
        if pool is not None:
            pool.shutdown(cancel_futures=True)
    return Economy(pd.DataFrame(picked), ledger(hubs, taken),
                   pd.DataFrame(goods, columns=["picked", "hub", "designation", "good", "kg_per_yr"]))


def ledger(hubs: Dict[str, Hub], taken: Dict[Pool, float]) -> pd.DataFrame:
    """What each hub buys a year, what it pays, and how much of it asteroids bring.

    One row a market: `wanted_kg_per_yr` is how much of it is wanted by a hub that has
    grown to `hub_size` times what it was, `useful` how much
    of the freight from Earth a buyer there pays for it (0 to 1), `price_usd_per_kg` what
    the dearest good in it fetches, `from_asteroids` the share of it supplied, which is how
    abundant it has become, and `otherwise_from` who brings the rest.  Wanted times price
    is the most a market could be worth, not what it pays: a good that a base makes for
    itself sells at the base's price.  `revenue_usd_per_yr` of `fly` is what is paid.
    """
    out = []
    for place, hub in hubs.items():
        table = hub.catalogs["minerals"]
        size = hub_size(table, place, taken, hub.config)
        table = table.assign(pool=market_pools(table, place))
        for (where, market), rows in table.groupby("pool", sort=False):
            wanted = float(rows["annual_market_kg"].max())
            if where == EARTH or not 0.0 < wanted < math.inf:
                continue
            top = rows.loc[rows["price_usd_per_kg"].idxmax()]
            # a base sets the price only where making it there is what is cheaper
            made = pd.notna(top.get("local_supply_usd_per_kg")) and (
                top["local_supply_usd_per_kg"]
                <= top.get("price_before_processing_usd_per_kg", top["price_usd_per_kg"]) * 1.000001)
            supplied = taken.get((where, market), 0.0)
            wanted *= size
            out.append(dict(hub=place, market=market, hub_size=size, wanted_kg_per_yr=wanted,
                            useful=top.get("in_space_utility"),
                            price_usd_per_kg=top["price_usd_per_kg"], dearest_good=top["name"],
                            supplied_kg_per_yr=supplied, from_asteroids=supplied / wanted,
                            otherwise_from="its own base" if made else "Earth"))
    return pd.DataFrame(out)


FILES = ("programmes", "hubs", "goods")


def write(economy: Economy, folder: str) -> Dict[str, dict]:
    """The economy's three tables as files; what each is, for a manifest."""
    os.makedirs(folder, exist_ok=True)
    out = {}
    for name in FILES:
        path, table = os.path.join(folder, "economy_%s.csv" % name), getattr(economy, name)
        table.to_csv(path, index=False, lineterminator="\r\n")
        with open(path, "rb") as fh:
            out[name] = {"name": os.path.basename(path), "rows": len(table),
                         "sha256": hashlib.sha256(fh.read()).hexdigest()}
    return out


def of_run(results: pd.DataFrame, sites: list, asteroids: pd.DataFrame,
           config: Any) -> Optional[dict]:
    """Fly the economy a solar system run found the offers for, and write it down.

    `results` are the run's rows, with what each asteroid came to at every hub, and
    `sites` what it flew them on.  Returns the manifest's word on it, or None where
    nobody can fly.
    """
    hubs, names = {}, asteroids["designation"].astype(str)
    for catalogs, place, combos in sites:
        ratios = results[calc.RATIO_AT % place.delivery_destination]
        ratios = ratios[ratios < math.inf].sort_values(kind="stable")
        offered = set(results.loc[ratios.index[:config.economy_offers], "designation"].astype(str))
        hubs[place.delivery_destination] = Hub(
            place, {name: table for name, table in catalogs.items() if name != "asteroids"},
            combos, {str(row["designation"]): row for row in calc._iter_row_dicts(
                asteroids[names.isin(offered)])})
    # a rung is priced in milliseconds without the programme search, and a pool costs seconds
    workers = 1 if not config.optimise_programme_scale else (
        config.parallel_workers or max(1, (os.cpu_count() or 2) - 1))
    print("\n  THE SOLAR SYSTEM AS ONE ECONOMY: up to %d programmes to %d hubs"
          % (config.economy_programmes, len(hubs)))
    with calc._spawn_environment():
        flown = fly(hubs, config.economy_programmes, workers, say=lambda text: print("    " + text))
    if flown.programmes.empty:
        print("    nobody can fly")
        return None
    best = flown.best()
    row = flown.programmes.iloc[best - 1]
    print("  OK  best with %d programmes: cost over revenue %.4f all together"
          % (best, row["economy_ratio"]))
    return {"hubs": list(hubs), "programmes": len(flown.programmes), "best_programmes": best,
            "best_ratio": float(row["economy_ratio"]), "files": write(flown, config.output_dir)}


def best_of(results: pd.DataFrame, count: int) -> List[str]:
    """The `count` asteroids of a results file with the lowest cost over revenue."""
    rows = results[results["gross_value_usd"] > 0.0]
    order = (rows["total_cost_usd"] / rows["gross_value_usd"]).sort_values(kind="stable").index
    return [str(name) for name in rows.loc[order[:count], "designation"]]


def main(argv: Optional[List[str]] = None) -> int:
    """The command line: tables and results in, three files out."""
    ask = argparse.ArgumentParser(
        prog="spacemission.economy",
        description="Fly asteroid programmes to every destination at once, sharing the markets.")
    ask.add_argument("--inputs", required=True, help="the folder with Stage 1's and 3's tables")
    ask.add_argument("--prices", required=True,
                     help="Stage 2's tables, one a destination, {} for its name")
    ask.add_argument("--results", required=True,
                     help="Stage 4's results, one a destination, {} for its name: "
                          "where the offers come from")
    ask.add_argument("--hubs", nargs="+", metavar="NAME",
                     default=sorted(calc.HUBS))
    ask.add_argument("--offers", type=int, default=calc.CONFIG.economy_offers,
                     help="asteroids offered to each hub")
    ask.add_argument("--programmes", type=int, default=calc.CONFIG.economy_programmes,
                     help="how many to fly")
    ask.add_argument("--growth", type=float, default=calc.CONFIG.hub_growth_per_yr,
                     help="how much a hub grows a year while it gets all it wants: 0.05 is 5%%")
    ask.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ask.add_argument("--output", required=True, help="the folder to write into")
    args = ask.parse_args(argv)
    hubs = {}
    for place in args.hubs:
        results = pd.read_csv(args.results.format(place), dtype={"designation": str},
                              usecols=["designation", "total_cost_usd", "gross_value_usd"])
        config = dataclasses.replace(calc.CONFIG, delivery_destination=place, input_dir=args.inputs,
                                     mineral_catalog_file=os.path.abspath(args.prices.format(place)),
                                     hub_growth_per_yr=args.growth)
        hubs[place] = open_hub(config, best_of(results, args.offers))
    economy = fly(hubs, args.programmes, args.workers, say=print)
    write(economy, args.output)
    flown = economy.best()
    print("\nBest with %d programmes: cost over revenue %.3f"
          % (flown, economy.programmes["economy_ratio"].min()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
