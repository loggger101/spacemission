"""Many programmes sold into the same markets, instead of each into markets of its own.

A FIRST VERSION: nothing in a Stage 4 run calls it.

Every row of a results file is priced as the only programme there is.  Two rows
that both sell water on the Moon each get the whole of the Moon's market, and
every destination that flies platinum home sells it to an Earth nobody else is
selling to.  That is right for ranking targets and wrong the moment two of them
are flown, so a list of the best twenty rows promises revenue that is not there.

`fly_together` picks programmes one at a time, over every destination at once,
and each one uses up its share of the markets it sells into before the next is
picked.  What is left decides what the next is worth, where it should go and what
it should carry, because the model is asked again rather than the row corrected.

Two rules hold it together:

- **A market is a place and what it buys.**  Cargo used at a destination competes
  with what is delivered there.  Cargo flown home competes with cargo flown home
  from everywhere else, because it is one Earth.
- **Programmes overlap in time.**  Each takes the kilograms a year it sells for
  as long as the others fly.  That is the strict reading: a real schedule would
  let some follow others.

Each pick is the lowest cost over revenue among what is left.  A market only ever
shrinks, so a target's price at an earlier, fuller market is a bound on its price
now, and only the targets at the top of the list are priced again.
"""
import copy
import heapq
from typing import Any, Dict, List, NamedTuple, Optional, Tuple

import pandas as pd

from . import calc

Pool = Tuple[str, str]          # (where it is bought, the market's id)
EARTH = "earth"


class World(NamedTuple):
    """One destination as Stage 4 loads it, and the targets worth offering."""
    config: Any
    catalogs: Dict[str, pd.DataFrame]
    combos: list
    targets: Dict[str, dict]            # designation -> its catalog row


def load_world(config: Any, designations: List[str]) -> World:
    """Read one destination's tables and the named targets."""
    config = copy.copy(config)
    catalogs = calc.load_all_catalogs(config)
    calc.integrity_check(catalogs, config)
    calc.destination_check(catalogs, config, calc.delivery_architecture)
    calc.market_config_check(config)
    rows = catalogs["asteroids"]
    rows = rows[rows["designation"].astype(str).isin(set(map(str, designations)))]
    return World(config, catalogs, calc.candidate_combos(catalogs, config),
                 {str(r["designation"]): r for r in rows.to_dict("records")})


def market_pools(minerals: pd.DataFrame, destination: str) -> List[Pool]:
    """The market each row of a price table sells into, shared across destinations."""
    ids = minerals["market_id"] if "market_id" in minerals else minerals["name"]
    home = minerals["value_route"].isin(["shipped to Earth", "terrestrial"])
    return [(EARTH if h or destination == "earth_surface" else destination, str(i))
            for h, i in zip(home, ids)]


def _cargo_kg(row: Dict[str, Any], minerals: pd.DataFrame,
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


def sold_kg_per_yr(row: Dict[str, Any], minerals: pd.DataFrame, destination: str,
                   target: Dict[str, Any]) -> Dict[Pool, float]:
    """What a programme sells a year in each market, up to that market's ceiling.

    The ceiling binds a delivery over the time since the last one, so a load over
    that time is the rate, the same rate the row was priced at.  Cargo sold past
    a ceiling at a discount takes nothing from anyone: the market is already full.
    """
    markets = calc.market_table(minerals)
    where = {str(i): pool for i, pool in
             zip(minerals["market_id"] if "market_id" in minerals else minerals["name"],
                 market_pools(minerals, destination))}
    n, waves = float(row["programme_missions"]), float(row["missions_per_ship"])
    window = (float(row["mission_duration_yr"])
              + (waves - 1.0) * float(row["campaign_cadence_yr"])) / n
    out: Dict[Pool, float] = {}
    for phase, kg in _cargo_kg(row, minerals, target).items():
        key, ceiling = calc.phase_market_key(markets, phase), calc.phase_market_kg(markets, phase)
        if ceiling == float("inf") or key not in where:
            continue
        rate = kg / window
        out[where[key]] = min(ceiling, out.get(where[key], 0.0) + rate)
    return out


def _left(minerals: pd.DataFrame, pools: List[Pool], taken: Dict[Pool, float]) -> pd.DataFrame:
    """A price table with what has been sold taken out of its ceilings."""
    out = minerals.copy()
    out["annual_market_kg"] = [
        kg if pool not in taken else max(0.0, float(kg) - taken[pool])
        for kg, pool in zip(minerals["annual_market_kg"], pools)]
    return out


def fly_together(worlds: Dict[str, World], programmes: int,
                 first: Optional[Dict[Tuple[str, str], float]] = None) -> pd.DataFrame:
    """The best `programmes` programmes over every world, in the order picked.

    `first` holds a cost over revenue already known at full markets, by
    `(destination, designation)`, to save pricing every target once.  A target is
    flown once, to one place.

    Adds to each row `picked`, `alone_ratio` (what it promised by itself), `ratio`
    (what it is worth after the ones before it) and the whole programme's cost and
    revenue.
    """
    pools = {d: market_pools(w.catalogs["minerals"], d) for d, w in worlds.items()}
    taken: Dict[Pool, float] = {}
    tables = {d: w.catalogs["minerals"] for d, w in worlds.items()}
    picked: List[dict] = []
    flown = set()

    def price(d, name):
        """One target at one place, in what is left of the markets."""
        w = worlds[d]
        row = calc.evaluate_asteroid(w.targets[name], {**w.catalogs, "minerals": tables[d]},
                                     w.config, w.combos)
        if row is None or not row["gross_value_usd"] > 0.0:
            return None, float("inf")
        return row, row["total_cost_usd"] / row["gross_value_usd"]

    alone: Dict[Tuple[str, str], float] = {}
    heap = []
    for d, w in worlds.items():
        for name in w.targets:
            known = (first or {}).get((d, name))
            alone[d, name] = price(d, name)[1] if known is None else float(known)
            heapq.heappush(heap, (alone[d, name], d, name, -1))
    while heap and len(picked) < programmes:
        ratio, d, name, at = heapq.heappop(heap)
        if name in flown or ratio == float("inf"):
            continue
        if at != len(picked):           # priced before the last pick: price it now
            row, ratio = price(d, name)
            heapq.heappush(heap, (ratio, d, name, len(picked)))
            continue
        row, ratio = price(d, name)
        for pool, kg in sold_kg_per_yr(row, tables[d], d, worlds[d].targets[name]).items():
            taken[pool] = taken.get(pool, 0.0) + kg
        for other, w in worlds.items():
            tables[other] = _left(w.catalogs["minerals"], pools[other], taken)
        flown.add(name)
        flights = float(row["programme_missions"])      # a row is one mission's share
        picked.append({"picked": len(picked) + 1, "alone_ratio": alone[d, name],
                       "ratio": ratio, "programme_cost_usd": flights * row["total_cost_usd"],
                       "programme_revenue_usd": flights * row["gross_value_usd"], **row})
    out = pd.DataFrame(picked)
    out.attrs["markets_used"] = dict(taken)
    return out
