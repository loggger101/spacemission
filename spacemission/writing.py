# -*- coding: utf-8 -*-
"""What a run leaves behind: the result as a frame, its CSV and the manifest beside
it, what the search chose, the printed summary, and three ways to look a body up.

`calc.build_profitability_catalog` calls these in order; nothing here changes a
value.  The Rust engine is handed in (`es_core`, or None to use pandas), because
the switches that turn it off are `calc`'s.  A comment that names versions.md,
LESSONS.md or a master version means economicspace's.
"""

import json
import os
from typing import Any

import numpy as np
import pandas as pd

from . import __version__ as _engine_version
from . import _runtime
from .checking import _WARNINGS, _warn
from .settings import CalcConfig


# ─────────────────────────────────────────────────────────────────────────────
# calc 1.49.11: Stage 4's result frame built by es_core, the frame pandas builds
# ─────────────────────────────────────────────────────────────────────────────
# At calc 1.49.10 `pd.DataFrame(results)` was the largest serial step left in
# the parent after the pool: about 42 s of a full mars_orbit raw cell (10.5 s
# on 232,442 rows), most of it pandas copying every value into an object
# array and converting each column back.  `es_core.records_columns` builds
# the columns whose every value is an exact float, bool or 64-bit int as the
# arrays that conversion gives; every other column goes through pandas' own
# `convert_object_array`, and the frame is assembled by `arrays_to_mgr`, as
# the records path assembles it.  Anything else (rows whose keys differ, a
# pandas without those two names) builds the frame with pandas.
#
# 🚨  THE FRAME MUST BE PANDAS' OWN, dtype for dtype and bit for bit; the
# proof is rust/es_core/records_ab.py on whole cells under pandas 2 and 3
# (and the gate's `records_*` steps), not this comment.  `calc` hands over its
# es_core, or None for pandas: `_NATIVE_FRAME_BUILD = False` there, or
# `ECONOMICSPACE_RUST=0`.
try:
    from pandas.core.internals.construction import (
        convert_object_array as _pd_convert_object_array)
    from pandas.core.internals.construction import arrays_to_mgr as _pd_arrays_to_mgr
    from pandas.core.indexes.api import default_index as _pd_default_index
except ImportError:                                   # pragma: no cover
    _pd_convert_object_array = _pd_arrays_to_mgr = _pd_default_index = None

_RECORD_DTYPES = {0: np.dtype("<f8"), 1: np.dtype(np.bool_), 2: np.dtype("<i8")}


def _records_mgr_kwargs() -> dict:
    """What `DataFrame.__init__` passes `arrays_to_mgr` beyond the arrays:
    pandas 2 also the manager type it reads from `mode.data_manager`."""
    import inspect
    if _pd_arrays_to_mgr is None:
        return {}
    if "typ" not in inspect.signature(_pd_arrays_to_mgr).parameters:
        return {}
    from pandas._config import get_option
    try:
        from pandas._config.config import _get_option
        return {"typ": _get_option("mode.data_manager", silent=True)}
    except (ImportError, KeyError, TypeError):
        return {"typ": get_option("mode.data_manager")}


def records_frame(results: list, es_core: Any) -> pd.DataFrame:
    """`pd.DataFrame(results)`, its columns built by `es_core` when it can."""
    got = None
    if (es_core is not None and hasattr(es_core, "records_columns")
            and _pd_arrays_to_mgr is not None):
        got = es_core.records_columns(results)
    if got is None:
        return pd.DataFrame(results)
    keys, kinds, cols = got
    arrays = [None] * len(keys)
    obj = [j for j, k in enumerate(kinds) if k == 3]
    for j, (k, c) in enumerate(zip(kinds, cols)):
        if k != 3:
            arrays[j] = np.frombuffer(c, dtype=_RECORD_DTYPES[k])
    if obj:
        # `np.array(values, dtype=object)` on scalars is a 1-D object array
        # of the values themselves, what `lib.dicts_to_array` gives a column
        objs = [np.array(cols[j], dtype=object) for j in obj]
        if any(a.shape != (len(results),) for a in objs):
            return pd.DataFrame(results)     # a sequence-valued cell
        conv = _pd_convert_object_array(objs, dtype=None)
        for j, a in zip(obj, conv):
            arrays[j] = a
    columns = pd.Index(keys)
    mgr = _pd_arrays_to_mgr(arrays, columns, _pd_default_index(len(results)),
                            dtype=None, **_records_mgr_kwargs())
    return pd.DataFrame._from_mgr(mgr, axes=mgr.axes)


def result_manifest_path(csv_path: str) -> str:
    """`<csv stem>.manifest.json`, beside the Stage 4 CSV."""
    return os.path.splitext(csv_path)[0] + ".manifest.json"


# ─────────────────────────────────────────────────────────────────────────────
# master v1.99.8: Stage 4's result CSV written by es_core, byte for byte
# ─────────────────────────────────────────────────────────────────────────────
# At calc 1.49.8 `to_csv` was about 84 s of every cell, in the parent after the
# pool has finished (versions.md master v1.99.7), and nearly all of it the
# float columns.  `es_core.write_csv` writes the same bytes: Python's `repr`
# for a float, the decimal digits for an int, True/False for a bool, and the
# csv module's minimal quoting, with the rows formatted on every core.
#
# 🚨  THE FILE'S TEXT IS THE CONTRACT (LESSONS.md, "a faster CSV writer"), so
# this writes only what it can name exactly and hands the whole frame to
# pandas otherwise: a dtype other than float64, int64, bool, object or str
# (pandas 3's text dtype), or a text cell that is not exactly str, float,
# int, bool or a missing value.
# The proof is a byte comparison against pandas (rust/es_core/csv_ab.py and
# the gate's `csv_*` steps), not this comment.  `calc` hands over its es_core, or
# None for pandas: `_NATIVE_CSV = False` there, or `ECONOMICSPACE_RUST=0`.
def _native_csv_columns(df: pd.DataFrame):
    """`es_core.write_csv`'s columns for `df`, or None to write with pandas.

    Each column is `(kind, data)`: a contiguous float64 / int64 buffer, a
    uint8 view of a bool buffer, or, for an object or `str` column, every cell's text
    as `df.to_csv` writes it (missing -> "", str as is, float -> repr, int and
    bool -> str); quoting is es_core's.
    """
    cols = []
    for j in range(df.shape[1]):
        s = df.iloc[:, j]
        dt = s.dtype
        if dt == np.float64:
            cols.append(("f", np.ascontiguousarray(s.to_numpy())))
        elif dt == np.int64:
            cols.append(("i", np.ascontiguousarray(s.to_numpy())))
        elif dt == np.bool_:
            cols.append(("b", np.ascontiguousarray(s.to_numpy()).view(np.uint8)))
        elif dt == object or isinstance(dt, pd.StringDtype):
            # pandas 3 reads and builds text columns as `str` (a StringDtype);
            # to_csv writes them as it writes an object column of str.
            vals = s.to_numpy(dtype=object)
            miss = pd.isna(vals)
            text = []
            for v, m in zip(vals.tolist(), miss.tolist()):
                t = type(v)
                if m:
                    text.append("")
                elif t is str:
                    text.append(v)
                elif t is float:
                    text.append(repr(v))
                elif t is int or t is bool:
                    text.append(str(v))
                else:
                    return None
            cols.append(("s", text))
        else:
            return None
    return cols


def write_csv(df: pd.DataFrame, out_path: str, es_core: Any) -> str:
    """`df.to_csv(out_path, index=False)` with CRLF line ends, natively when it can.

    Returns which writer wrote the file, `"es_core"` or `"pandas"`.
    """
    native = (es_core is not None and len(df) > 0
              and hasattr(es_core, "write_csv")
              and all(type(c) is str for c in df.columns))
    cols = _native_csv_columns(df) if native else None
    if cols is None:
        df.to_csv(out_path, index=False, lineterminator="\r\n")
        return "pandas"
    es_core.write_csv(out_path, list(df.columns), cols, len(df), "\r\n")
    return "es_core"


def write_result_manifest(csv_path: str, df: pd.DataFrame, read: dict, es_core: Any,
                          makeup: Any = None, economy: Any = None) -> str:
    """Write the identifiers a quoted Stage 4 result needs, beside its CSV.

    CITATIONS.md, "Citing a result": a result is reproducible from `pipeline_version`
    and `catalog_date`, which every row carries, plus the git commit, which
    no row does (General_Research rc-777).  Written by every build, GUI or
    not; the UI's run manifest records the same commit.  No number changes.
    `inputs` is what `ready.record` found when the tables were loaded, and
    `warnings` is everything `_warn` has said since, so this is written last.
    `engine_*` is this package; `rust_engine` is the `es_core` that ran, with the
    fingerprint of its source, or null when the Python did.  `makeup` is
    `cargo.makeup_record`'s, where the asteroids' full makeup was read, and
    `economy` is `economy.of_run`'s, where every hub was flown to: the only thing
    that says the economy's files beside the CSV are this run's.
    """
    import hashlib  # noqa: PLC0415  (only here)
    h = hashlib.sha256()
    with open(csv_path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    engine = _runtime.source()
    src = _runtime.application_commit() or engine
    manifest = {
        "pipeline_version": str(df["pipeline_version"].iloc[0]),
        "catalog_date": str(df["catalog_date"].iloc[0]),
        "git_commit": src["commit"],
        "git_dirty": src["dirty"],
        "engine_version": _engine_version,
        "engine_commit": engine["commit"],
        "rust_engine": es_core and {"version": es_core.__version__, "source": es_core.SOURCE},
        "file": {"name": os.path.basename(csv_path), "rows": int(len(df)),
                 "sha256": h.hexdigest()},
        "inputs": read,
        "warnings": list(_WARNINGS),
    }
    if makeup:
        manifest["makeup"] = makeup
    if economy:
        manifest["economy"] = economy
    if "note" in src:
        manifest["git_note"] = src["note"]
    path = result_manifest_path(csv_path)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, indent=2)
        fh.write("\n")
    return path


def report_choices(df: pd.DataFrame, config: CalcConfig, market_mode: str) -> None:
    """Print what the searches chose, and warn where a number is only where a loop
    stopped.  `market_mode` is `calc._market_mode(config)`."""
    # ── What the architecture search actually chose ──────────────────────────
    # Worth printing rather than burying in the CSV: if every row picks the
    # same return mode, the search is costing runtime and buying nothing, and
    # you want to know that.  If the split is real, so is the effect.
    if config.optimise_architecture_per_asteroid:
        bits = []
        if "aerocapture_return" in df.columns:
            n_aero = int(df["aerocapture_return"].sum())
            bits.append(f"{n_aero:,} aerocapture / {len(df) - n_aero:,} propulsive")
        if "isru_return" in df.columns and int(df["isru_return"].sum()):
            bits.append(f"{int(df['isru_return'].sum()):,} make their own propellant")
        if "rendezvous_apsis" in df.columns:
            n_peri = int((df["rendezvous_apsis"] == "perihelion").sum())
            if n_peri:
                bits.append(f"{n_peri:,} rendezvous at perihelion")
        if bits:
            print(f"       Architecture chosen: {'  |  '.join(bits)}")

    # ── What the programme search chose (v1.15.0) ────────────────────────────
    # Same argument as the block above, and it matters more here, because the
    # two ways this axis can be reported as a result while being an artefact are
    # both visible from these three numbers:
    #
    #   • EVERY ROW AT THE LADDER'S TOP means `max_fleet_ships` is BINDING, not
    #     bounding.  That happens when nothing pushes back on scale; a payload
    #     whose commodities have no `annual_market_kg` entry gets an infinite
    #     market, market saturation returns 1.0 forever, and the objective is
    #     then monotone in N.  Reporting the top rung of a monotone ladder is
    #     reporting where the loop stopped, and it is exactly the failure
    #     v1.14.0 closed.
    #   • EVERY ROW AT F = 1 means the fleet never wanted to grow, so the axis
    #     is costing runtime and buying nothing.
    if config.optimise_programme_scale and not config.model_rig_service_life:
        _warn("search_refused",
              "     WARN   optimise_programme_scale is ON but model_rig_service_life "
              "is OFF, so one rig serves any programme, nothing is ever "
              "concurrent, and the market cannot push back. The search "
              "is refused rather than run - it would report the ladder's top "
              "rung as a result. See programme_options().")
    # v1.21.0.  The SAME failure by the other route, and until this release it
    # was unguarded: the branch above tests one of the two ways to leave the
    # ladder monotone, and `market_model` is the other.  It was never possible
    # to reach before, because the market term was a flag nothing else keyed
    # off; it is a four-valued selector now and two of the four values leave
    # nothing pushing back on N.
    elif config.optimise_programme_scale and market_mode == "unbounded":
        _warn("nothing_bounds_the_search",
              "     WARN   market_model is 'unbounded' with optimise_programme_scale "
              "ON, so prices never move, no ceiling binds, and every lever "
              "improves with N. The objective is monotone and every row will "
              "run to max_fleet_ships. That is a DIAGNOSTIC, not a result - "
              "read the fleet column as 'where the loop stopped'.")
    elif config.optimise_programme_scale and "fleet_ships" in df.columns:
        f = df["fleet_ships"]
        at_cap = int((f >= config.max_fleet_ships).sum())
        print(f"       Programme chosen: fleet median {f.median():.0f} ship(s), "
              f"max {f.max():.0f}  |  N median {df['programme_missions'].median():.0f}, "
              f"max {df['programme_missions'].max():.0f}  |  "
              f"{int((f <= 1).sum()):,} single-ship")
        if "trips_per_ship" in df.columns:
            binds = df["rig_trip_limit_binds"]
            print(f"       Rig life: {df['trips_per_ship'].median():.0f} trips median "
                  f"(calendar cap {df['rig_trips_calendar_cap'].median():.0f})  |  "
                  f"cycle bound binds on {binds.mean():.1%} of rows")
        if at_cap:
            _warn("rows_at_max_fleet",
                  f"     WARN   {at_cap:,} row(s) ({at_cap/len(df):.1%}) sit AT "
                  f"max_fleet_ships = {config.max_fleet_ships}. The ladder is "
                  f"binding, not bounding - check those rows have a finite "
                  f"market before reading their N as an optimum.")
        # v1.21.0.  The line above has always said "check those rows have a
        # finite market"; under a quantity WALL the run can answer that itself,
        # and it has to, because a wall does not blend the way the elasticity
        # curve did.  A row every ceiling clears is monotone in N again, so the
        # share of rows nothing bound is the real health check on this term.
        #
        # Asked as a QUESTION OF THE POPULATION rather than by naming a
        # destination.  `earth_surface` is the cell this is expected to fire on
        # (its ceilings are terrestrial production, 1e12-1e15 kg/yr, so nothing
        # can bind and it stays monotone in N exactly as it was before this
        # release), but hard-coding that name is the defect calc v1.19.2 fixed:
        # a conditional naming one member of a set instead of asking the set.
        if "market_clearing_fraction" in df.columns:
            bound = int((df["market_clearing_fraction"] < 1.0).sum())
            share = bound / len(df) if len(df) else 0.0
            print(f"       Market ceilings: bound {bound:,} row(s) "
                  f"({share:.1%})  |  median clearing "
                  f"{df['market_clearing_fraction'].median():.4f}")
            if bound == 0:
                _warn("no_ceiling_bound",
                       "     WARN   NO row was bound by a market ceiling, so "
                       "nothing pushed back on programme size anywhere in this "
                       "run. Every N here is the ladder's top rung, not an "
                       "optimum. Expected at earth_surface, whose ceilings are "
                       "world production; anywhere else it means the payloads "
                       "are too small to reach a ceiling, or the destination "
                       "has no annual_market_kg entries.")
            elif share < 0.10 and at_cap:
                _warn("few_ceilings_bound",
                      f"     WARN   only {share:.1%} of rows were bound by a "
                      f"ceiling while {at_cap:,} sit at max_fleet_ships. The "
                      f"unbound rows are monotone in N; read their fleet size "
                      f"as where the loop stopped.")


# ─────────────────────────────────────────────────────────────────────────────
# QUERY UTILITIES
# ─────────────────────────────────────────────────────────────────────────────
def top_profitable(df: pd.DataFrame, n: int = 20) -> pd.DataFrame:
    """Top-N most profitable asteroids."""
    return df.sort_values("profit_usd", ascending=False).head(n)


def filter_viable(df: pd.DataFrame) -> pd.DataFrame:
    """Asteroids where at least one (vehicle × propellant) yields positive profit."""
    return df[df["viable"]].copy()


def lookup_asteroid(df: pd.DataFrame, query: str) -> pd.DataFrame:
    """Find by designation OR name (case-insensitive substring match).

    regex=False, designations and names carry regex metacharacters ("(1)
    Ceres", "1999 RQ36"), which pandas' default regex=True would interpret
    as a pattern: "(1) CERES" silently matched "1 CERES", and a stray
    bracket raised re.PatternError.  Literal substring is what's wanted.
    """
    q = query.strip().upper()
    mask = df["designation"].astype(str).str.upper().str.contains(
        q, na=False, regex=False)
    if "name" in df.columns:
        mask |= df["name"].astype(str).str.upper().str.contains(
            q, na=False, regex=False)
    return df[mask]


def print_preview(catalog: pd.DataFrame, top_n: int) -> None:
    """The best `top_n` bodies, then what won by class, by vehicle and by cost line."""
    # ── Top-N preview ────────────────────────────────────────────────────────
    print(f"\n{'='*95}")
    print(f"    TOP {top_n} MOST PROFITABLE ASTEROIDS")
    print(f"{'='*95}")
    preview_cols = [
        "designation", "name", "spectral_type", "comp_group",
        "estimated_mass_kg", "max_payload_kg",
        "bulk_value_usd_per_kg", "gross_M$", "cost_M$", "profit_M$", "roi",
        "vehicle", "propellant",
    ]
    show = [c for c in preview_cols if c in catalog.columns]
    print(catalog[show].head(top_n).to_string(index=False))

    # ── Summary by composition group ─────────────────────────────────────────
    print(f"\n{'='*95}")
    print("    PROFITABILITY BY COMPOSITION GROUP")
    print(f"{'='*95}")
    if "comp_group" in catalog.columns:
        grp = catalog.groupby("comp_group").agg(
            n             = ("designation", "count"),
            viable_n      = ("viable", "sum"),
            mean_profit_M = ("profit_M$", "mean"),
            best_profit_M = ("profit_M$", "max"),
            mean_roi      = ("roi", "mean"),
        ).sort_values("best_profit_M", ascending=False)
        print(grp.to_string())

    # ── Vehicle / propellant selection summary ───────────────────────────────
    print(f"\n{'='*95}")
    print("    WINNING VEHICLE x PROPELLANT COMBINATIONS")
    print(f"{'='*95}")
    if "vehicle" in catalog.columns and "propellant" in catalog.columns:
        combo = (
            catalog.groupby(["vehicle", "propellant"])
                   .size().reset_index(name="n_asteroids")
                   .sort_values("n_asteroids", ascending=False)
        )
        print(combo.head(15).to_string(index=False))

    # ── Cost-component diagnostic ────────────────────────────────────────────
    # Average dollar breakdown; tells the user WHERE the money is going.
    # If launch dominates → consider a cheaper vehicle; if NRE/hardware
    # dominates → multi-mission amortisation will help; if WACC dominates →
    # shorter mission duration is the lever.  Shows breakdown for viable
    # missions when there are any, else for all evaluated rows so the user
    # can still diagnose what would need to change to become profitable.
    cost_cols = [c for c in catalog.columns if c.endswith("_cost_usd")]
    viable_df = catalog[catalog["viable"]]
    diag_df, label = (viable_df, "viable missions") if not viable_df.empty else (catalog, "ALL evaluated (no viable mission yet — try cheaper hardware / multi-mission NRE / Starship)")
    print(f"\n{'='*95}")
    print(f"    AVERAGE COST BREAKDOWN  ({label}, USD)")
    print(f"{'='*95}")
    if cost_cols and not diag_df.empty:
        means = diag_df[cost_cols].mean().sort_values(ascending=False)
        bar_scale = means.max() / 50 if means.max() > 0 else 1
        for col, val in means.items():
            bar = "█" * max(1, int(val / bar_scale))
            cat = col.replace("_cost_usd", "").replace("_", " ")
            print(f"  {cat:25s} {bar:<52s}  ${val:>15,.0f}")
