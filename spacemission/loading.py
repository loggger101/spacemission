# -*- coding: utf-8 -*-
"""Reading the tables of Stages 1 to 3 for a run: each CSV, the opt-in cache of the
parsed catalog, a split catalog put together again, and the switches that decide
which phase and which price column the model sees.

    >>> from spacemission import calc, loading
    >>> tables = loading.load_all_catalogs(calc.CONFIG)

No arithmetic of the model is here, and none of the model is imported.  Which
columns it reads is `ready.py`; whether they are fit is `checking.py`.  A comment
that names versions.md or a master version means economicspace's.
"""

import ast
import csv
import io
import os
import sys
from typing import Any, Dict, Tuple

import numpy as np
import pandas as pd

from . import ready
from .cargo import (_DETAILED_COL, _MAKEUP_COL, _NET_PRICE_COL, _PHASES_COL,
                    _REFINING_COLS, _SOLD_AS_COL)
from .settings import CalcConfig


# ─────────────────────────────────────────────────────────────────────────────
# CATALOG LOADER  (reads Module 1, 2, 3 CSVs)
# ─────────────────────────────────────────────────────────────────────────────
def _load_csv(path: str, label: str, cache: bool = False) -> pd.DataFrame:
    """Read a CSV with friendly error reporting.

    ⚠️  v1.17.7: `low_memory=False`, and it is about DETERMINISM rather than
    memory.  The default reader infers each column's dtype from CHUNKS, so the
    dtype it lands on depends on how the values happen to be distributed across
    them, which is the same "the dtype depends on the data" hazard that cost
    NEOWISE four releases, one level lower down.  It also emitted
    `DtypeWarning: Columns (3,22) have mixed types` on every single load of the
    1.55 M-row catalog (`is_neo` and `source_jpl`, both bool-plus-NaN), and a
    warning that always fires is a warning nobody reads; this file's own rule
    against suppressing warnings in `catalog.py` cuts the same way here: remove
    the cause so a real one stands out.

    ⚠️  Taken only because it was MEASURED neutral, not because it looks safe:
    on the real 1,555,667-row catalog, single-pass against chunked inference
    gives **0 of 46 columns with a different dtype and 0 with a different
    value**.  A dtype change here would propagate into the mass cascade, which
    is exactly the class of "harmless cleanup" this file keeps declining, so
    if the catalog's schema changes, re-measure before assuming it still holds.

    `cache` (the asteroid catalog only): read through `_read_catalog_csv`,
    which serves the same frame from `ECONOMICSPACE_CATALOG_CACHE` when set.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"{label} not found at {path}: has the upstream module been run?"
        )
    if cache:
        df, how = _read_catalog_csv(path)
    else:
        df, how = pd.read_csv(path, low_memory=False), ""
    print(f"       {label:28s} {len(df):>7,} rows  <-  {path}")
    if how:
        print(f"       {'':28s} {how}")
    return df


# ─────────────────────────────────────────────────────────────────────────────
# master v1.99.9: the parsed asteroid catalog, cached between runs (opt-in)
# ─────────────────────────────────────────────────────────────────────────────
# At calc 1.49.9 parsing the 2.5 GB catalog was about 41 s of every cell, in
# the parent before the pool starts, and every cell of a campaign parses the
# same file.  With `ECONOMICSPACE_CATALOG_CACHE` naming a directory, the frame
# `pd.read_csv(path, low_memory=False)` returned is pickled there, and the next
# run unpickles it while a thread hashes the CSV: about 8 s in all.
#
# 🚨  THE FRAME IS THE CONTRACT, NOT THE FILE: a pickle round-trips every
# float bit for bit and every Python object as its own type, so a hit hands
# the loader exactly the frame `read_csv` would.  An entry is trusted only
# when its record names the CSV's sha256 NOW and the pickle's own sha256 as
# read, under the same pandas, numpy and Python (a pickle is not portable
# across them: pandas 3 parses text as `str`, pandas 2 as `object`); anything
# else reads the CSV and rewrites the entry.  The record is removed before an
# entry is rewritten and written after it, so a pickle a crash left behind is
# never trusted.  `checks/catalog_cache_check.py` holds all of this.
#
# Off unless the variable is set.  Point it at a LOCAL directory you own: an
# entry is 0.6 GB for a split catalog, and for one with every column 1.6 GB under
# pandas 2 and 3.3 GB under pandas 3 (it pickles text as `str`).  It is
# unpickled, so never at a shared or synced one.  Each catalog's older entries
# are deleted when a new one is written.
_CATALOG_CACHE_ENV = "ECONOMICSPACE_CATALOG_CACHE"
_CATALOG_CACHE_FORMAT = 1       # bump when what an entry holds changes


def _file_sha256(path: str) -> str:
    """The sha256 of a file, read 16 MB at a time."""
    import hashlib  # noqa: PLC0415  (only here)
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 24), b""):
            h.update(chunk)
    return h.hexdigest()


class _HashingFile:
    """A binary file that hashes every byte read or written through it (the
    methods pickle calls; no `peek`, so no byte is seen twice)."""

    def __init__(self, fh, h):
        """Wrap `fh`; `h` is the hashlib object every byte goes through."""
        self._fh, self.h = fh, h

    def read(self, n=-1):
        """`fh.read`, hashed."""
        b = self._fh.read(n)
        self.h.update(b)
        return b

    def readline(self, n=-1):
        """`fh.readline`, hashed."""
        b = self._fh.readline(n)
        self.h.update(b)
        return b

    def readinto(self, buf):
        """`fh.readinto`, hashed."""
        n = self._fh.readinto(buf)
        self.h.update(memoryview(buf).cast("B")[:n])
        return n

    def write(self, b):
        """`fh.write`, hashed."""
        self.h.update(b)
        return self._fh.write(b)


def _catalog_cache_prefix(path: str) -> str:
    """Every entry of one CSV starts with this: its name and a hash of its
    full path, so two catalogs of one name in two folders keep apart."""
    import hashlib  # noqa: PLC0415  (only here)
    where = os.path.normcase(os.path.abspath(path)).encode("utf-8")
    return "%s.%s." % (os.path.basename(path),
                       hashlib.sha256(where).hexdigest()[:12])


def _catalog_cache_stem(path: str, cache_dir: str) -> str:
    """The cache entry's path without its suffix: the CSV's name, folder,
    size and mtime, and the versions a pickle of its frame depends on."""
    st = os.stat(path)
    return os.path.join(cache_dir, "%s%d.%d.pandas-%s.numpy-%s.py%d%d.f%d" % (
        _catalog_cache_prefix(path), st.st_size, st.st_mtime_ns,
        pd.__version__, np.__version__, sys.version_info[0],
        sys.version_info[1], _CATALOG_CACHE_FORMAT))


def _read_catalog_csv(path: str) -> Tuple[pd.DataFrame, str]:
    """`pd.read_csv(path, low_memory=False)`, from the cache where it holds it.

    Returns the frame and a line saying where it came from ("" with the cache
    off).  A cache that cannot be read or written costs a parse, never a run.
    """
    import hashlib  # noqa: PLC0415  (only here)
    import pickle  # noqa: PLC0415
    import threading  # noqa: PLC0415
    cache_dir = os.environ.get(_CATALOG_CACHE_ENV, "").strip()
    if not cache_dir:
        return pd.read_csv(path, low_memory=False), ""
    stem = _catalog_cache_stem(path, cache_dir)
    box: Dict[str, Any] = {}

    def _hash() -> None:
        """The CSV's sha256 into `box`, or the exception that stopped it."""
        try:
            box["sha"] = _file_sha256(path)
        except BaseException as exc:          # re-raised below, on this thread
            box["err"] = exc

    hasher = threading.Thread(target=_hash, name="catalog-sha256")
    hasher.start()
    df = record = got = None
    try:
        with open(stem + ".sha256", encoding="ascii") as fh:
            record = fh.read().split()
        with open(stem + ".pkl", "rb") as fh:
            hf = _HashingFile(fh, hashlib.sha256())
            df = pickle.load(hf)
            if fh.read(1) == b"":                 # every byte was the pickle's
                got = hf.h.hexdigest()
    except Exception:                         # absent, partial or unreadable
        df = None
    hasher.join()
    if "err" in box:
        raise box["err"]
    sha = box["sha"]
    if (isinstance(df, pd.DataFrame) and got is not None
            and record == ["csv", sha, "pkl", got]):
        return df, f"parsed copy from {_CATALOG_CACHE_ENV} (csv sha256 {sha[:16]})"
    df = pd.read_csv(path, low_memory=False)
    try:
        _write_catalog_cache(path, stem, df, sha)
        how = f"parsed and saved to {_CATALOG_CACHE_ENV} (csv sha256 {sha[:16]})"
    except OSError as exc:
        how = f"parsed; {_CATALOG_CACHE_ENV} not written ({exc})"
    return df, how


def _write_catalog_cache(path: str, stem: str, df: pd.DataFrame,
                         sha: str) -> None:
    """Write one entry (record removed, pickle, record), each file through a
    rename, and delete this CSV's other entries (other sizes or mtimes)."""
    import hashlib  # noqa: PLC0415  (only here)
    import pickle  # noqa: PLC0415
    cache_dir = os.path.dirname(stem)
    os.makedirs(cache_dir, exist_ok=True)
    if os.path.exists(stem + ".sha256"):
        os.remove(stem + ".sha256")
    tmp = "%s.pkl.%d.tmp" % (stem, os.getpid())
    with open(tmp, "wb") as fh:
        hf = _HashingFile(fh, hashlib.sha256())
        pickle.dump(df, hf, protocol=5)
    os.replace(tmp, stem + ".pkl")
    tmp = "%s.sha256.%d.tmp" % (stem, os.getpid())
    with open(tmp, "w", encoding="ascii", newline="\n") as fh:
        fh.write("csv %s\npkl %s\n" % (sha, hf.h.hexdigest()))
    os.replace(tmp, stem + ".sha256")
    st = os.stat(path)
    mine = _catalog_cache_prefix(path)
    keep = "%s%d.%d." % (mine, st.st_size, st.st_mtime_ns)
    for name in os.listdir(cache_dir):
        if name.startswith(mine) and not name.startswith(keep):
            try:
                os.remove(os.path.join(cache_dir, name))
            except OSError:
                pass


def _parse_minerals_list(cell):
    """Round-trip `comp_minerals` from CSV string back to a Python list.

    Module 1 writes a list-of-strings to CSV; pandas reads it back as a
    string like "['phyllosilicates', 'magnetite']".  We use ast.literal_eval
    because it safely handles None / NaN / empty-list / nested-quotes
    without exec'ing arbitrary code.
    """
    if cell is None or (isinstance(cell, float) and np.isnan(cell)):
        return []
    if isinstance(cell, list):
        return cell
    try:
        result = ast.literal_eval(cell)
        return list(result) if isinstance(result, (list, tuple)) else []
    except (ValueError, SyntaxError):
        return []


def _parse_minerals_column(col: pd.Series) -> pd.Series:
    """`_parse_minerals_list` over a whole column, priced by DISTINCT value.

    v1.17.4.  Composition is assigned from the spectral taxonomy, so this
    column takes **25 distinct values over the full 1,555,667-row catalog**, 
    and it was being `ast.literal_eval`'d once per ROW.  1.55 million parses to
    produce twenty-five answers, measured at **~28 s**: more than the 862 MB
    CSV read that precedes it, more than `integrity_check`, and more than the
    entire mission search on any sample-sized run.

    Nobody had profiled the LOAD.  Every performance release in this project
    (`1.10.1`, `1.14.1`, `1.14.2`, `1.17.1`, `1.17.2`) went after the search,
    because that is where a full-catalog run spends its hours, and a fixed
    ~30 s that a full run can ignore is most of the wall clock of the 150- and
    400-row cells this project actually verifies itself on.

    Same shape as every other memo here (`_OPS_CACHE`, `_PHASE_ORDER_CACHE`,
    `_ops_sizing_constants`): the loop was never the cost, the repetition was.

    ⚠️  Each row gets its OWN list rather than a shared one.  Nothing in this
    module mutates the column; `integrity_check` is its only reader and it
    only iterates, but a 62,000-way alias on a mutable object is exactly the
    quiet kind of trap this repo keeps finding, and 1.55 M list copies cost
    ~0.4 s against the ~28 s the parse cost.  Buy the safety.

    `factorize` rather than `unique` + `map` because it is total: NaN is a
    code like any other, so a missing composition cannot fall through a dict
    lookup that `nan != nan` would break.
    """
    codes, uniques = pd.factorize(col, use_na_sentinel=False)
    parsed = [_parse_minerals_list(u) for u in uniques]
    return pd.Series([list(parsed[c]) for c in codes],
                     index=col.index, name=col.name)


# Which module WRITES each catalog, by its name in the `modules` package.
# `stamp_check` reads this to compare a CSV against the code that produced it;
# before v1.19.1 it compared every one of them against Module 3, so `asteroids`
# (1.1.0) and `minerals` (1.7.1) could never match and the check fired on every
# run.
#
# The owning module is asked of the application (`_runtime.owner`), never
# imported: under economicspace all three are already loaded, and an engine
# run on its own has none of them, so its comparisons are skipped.  See
# `stamp_check`.
_CATALOG_PROVENANCE: Dict[str, Tuple[int, str]] = {
    "asteroids":   (1, "catalog"),
    "minerals":    (2, "mineral_value"),
    "vehicles":    (3, "transportation"),
    "propellants": (3, "transportation"),
    "delta_v":     (3, "transportation"),
    "ops":         (3, "transportation"),
}


def with_composition(asteroids: pd.DataFrame, table: pd.DataFrame) -> pd.DataFrame:
    """`asteroids` with the columns `table` has for each body's class.

    What a class is made of is the same for every body in it, so a catalog
    release has it once, in a table, beside a catalog a fifth of the size of
    the whole one (AsteroidCatalog's working.py).  Joined, they are the columns
    the whole catalog has, each of the same type and to the last bit.

    Raises ValueError where the table is another build's or lacks a class: a
    body without a composition would be worth nothing, and say nothing.
    """
    for stamp in ("catalog_date", "pipeline_version"):
        ours, its = (sorted({str(value) for value in frame[stamp].unique()})
                     for frame in (asteroids, table))
        if ours != its:
            raise ValueError("the composition table is not this catalog's: %s is %s in it, and %s "
                             "in the catalog" % (stamp, ", ".join(its), ", ".join(ours)))
    kinds = asteroids[ready.CLASS]
    at = pd.Index(table[ready.CLASS]).get_indexer(kinds)
    if (at < 0).any():
        raise ValueError("the composition table has no composition for: %s" % ", ".join(
            sorted({str(kind) for kind in kinds[at < 0].unique()})))
    return asteroids.assign(**{name: table[name].array.take(at) for name in table.columns
                               if name not in asteroids.columns})


def _load_asteroids(config: CalcConfig) -> pd.DataFrame:
    """The asteroid catalog, whole, or split and put together again."""
    asteroids = _load_csv(os.path.join(config.input_dir, config.asteroid_catalog_file),
                          "Module 1 asteroid catalog", cache=True)
    if not ready.split(asteroids.columns):
        return asteroids
    return with_composition(asteroids, _load_csv(
        os.path.join(config.input_dir, config.composition_file), "Module 1 compositions"))


def _price_table(config: CalcConfig) -> pd.DataFrame:
    """Stage 2's table for where the cargo is sold.

    The solar system's has every hub's rows, and a run to one of them, or to them
    all, reads each hub's alone: a column's type is decided by all the rows read
    together, so they are parsed again as the table Stage 2 installs for that hub.
    """
    path = os.path.join(config.input_dir, config.mineral_catalog_file)
    minerals = _load_csv(path, "Module 2 mineral catalog")
    if ("delivery_destination" not in minerals.columns
            or minerals["delivery_destination"].nunique() < 2):
        return minerals
    here = str(config.delivery_destination).strip().lower()
    with open(path, encoding="utf-8-sig", newline="") as fh:
        header, *rows = csv.reader(fh)
    at = header.index("delivery_destination")
    rows = [row for row in rows if row[at].strip().lower() == here]
    if not rows:
        raise ValueError("%s has no prices for %s; it has them for %s" % (
            path, here, ", ".join(minerals["delivery_destination"].unique())))
    text = io.StringIO(newline="")
    csv.writer(text).writerows([header] + rows)
    text.seek(0)
    print(f"       {'':28s} {len(rows):>7,} of them for {here}")
    return pd.read_csv(text, low_memory=False)


def _before_refining(minerals: pd.DataFrame, config: CalcConfig) -> pd.DataFrame:
    """The refinery switch, decided HERE for the same reason as the phase switch.

    v1.25.0.  With it on, the minerals table's price column
    becomes the price BEFORE Stage 2's refining deduction, and the net
    figure is kept beside it for the one decision that still reads it: which
    way each mineral is sold.  Every reader of `price_usd_per_kg` then sees
    the gross price without being told, which is the point: the knapsack,
    the market sale and the reported value all value what the flown
    refinery produces.  A Stage 2 table without the columns (older than
    mineral_value 1.11.0, or priced for `earth_surface`) leaves it off.
    """
    if not (getattr(config, "model_refinery", True)
            and all(c in minerals.columns for c in _REFINING_COLS)):
        return minerals
    minerals = minerals.copy()
    minerals[_NET_PRICE_COL] = minerals["price_usd_per_kg"]
    minerals["price_usd_per_kg"] = minerals["price_before_processing_usd_per_kg"]
    print("       model_refinery on: prices before the refining "
          "deduction; the refinery is flown")
    return minerals


def load_prices(config: CalcConfig) -> pd.DataFrame:
    """One hub's prices, as `load_all_catalogs` has them, for tables already loaded."""
    return _before_refining(_price_table(config), config)


def load_all_catalogs(config: CalcConfig) -> Dict[str, pd.DataFrame]:
    """Load and lightly normalise the three upstream catalogs."""
    print("\n  Loading upstream catalogs ...")

    transport_dir = os.path.join(config.input_dir, config.transportation_subdir)

    catalogs = {
        "asteroids": _load_asteroids(config),
        "minerals": _price_table(config),
        "vehicles": _load_csv(
            os.path.join(transport_dir, config.launch_vehicles_file),
            "Module 3 launch vehicles",
        ),
        "propellants": _load_csv(
            os.path.join(transport_dir, config.propellants_file),
            "Module 3 propellants",
        ),
        "delta_v": _load_csv(
            os.path.join(transport_dir, config.delta_v_segments_file),
            "Module 3 Δv segments",
        ),
        "ops": _load_csv(
            os.path.join(transport_dir, config.operational_costs_file),
            "Module 3 operational costs",
        ),
    }

    # v1.19.1: the provenance map must name every catalog and no others, or
    # `stamp_check` silently stops checking whichever one was added without it.
    # Asserted here rather than in the check, because HERE is where the two can
    # drift apart: this dict is the definition and the map is the description.
    assert set(catalogs) == set(_CATALOG_PROVENANCE), (
        "load_all_catalogs and _CATALOG_PROVENANCE disagree about: %s"
        % sorted(set(catalogs) ^ set(_CATALOG_PROVENANCE)))

    # v1.24.0: the phase switch is decided HERE, once, rather than in every
    # function that values a body.  With it off the column is gone, so each of
    # them takes the pre-1.24.0 branch, and no entry point that loads through
    # this function can run half of each model.
    #
    # v1.26.0: and which of the two phase columns, decided the same way.  At
    # most ONE survives this block, so every reader downstream asks
    # `_row_phases_text` and gets the column the run chose, never a mix.
    asteroids = catalogs["asteroids"]
    # calc 1.52.0: the full makeup first, where both tables have it, and gone
    # everywhere else, so that what follows is what it was.
    if _MAKEUP_COL in asteroids.columns:
        full = (getattr(config, "model_mineral_phases", True)
                and getattr(config, "model_full_makeup", True))
        priced = _SOLD_AS_COL in catalogs["minerals"].columns
        if full and priced:
            asteroids = asteroids.drop(
                columns=[c for c in (_PHASES_COL, _DETAILED_COL) if c in asteroids.columns])
            asteroids[_MAKEUP_COL] = asteroids[_MAKEUP_COL].astype("category")
            print(f"       full makeup: {_MAKEUP_COL} read, every mineral named")
        else:
            asteroids = asteroids.drop(columns=[_MAKEUP_COL])
            print("       full makeup not read: " + (
                "switched off" if not full else
                "the price table has no `sold_as` (older than data contract 1.26.0)"))
        catalogs["asteroids"] = asteroids
    detailed = (getattr(config, "model_detailed_phases", True)
                and _DETAILED_COL in asteroids.columns)
    if not getattr(config, "model_mineral_phases", True):
        gone = [c for c in (_PHASES_COL, _DETAILED_COL) if c in asteroids.columns]
        if gone:
            catalogs["asteroids"] = asteroids.drop(columns=gone)
            print(f"       model_mineral_phases off: {', '.join(gone)} ignored, "
                  f"four coarse fractions only")
    elif detailed:
        catalogs["asteroids"] = asteroids.drop(
            columns=[c for c in (_PHASES_COL,) if c in asteroids.columns])
        catalogs["asteroids"][_DETAILED_COL] = (
            catalogs["asteroids"][_DETAILED_COL].astype("category"))
        print(f"       detailed phases: {_DETAILED_COL} read, {_PHASES_COL} ignored")
    elif _PHASES_COL in asteroids.columns:
        if _DETAILED_COL in asteroids.columns:
            catalogs["asteroids"] = asteroids.drop(columns=[_DETAILED_COL])
            print(f"       model_detailed_phases off: {_DETAILED_COL} ignored")
        # ~29 distinct JSON strings across 1.57 M rows: 367 MB as one Python
        # string per row, 1.6 MB as a category (measured on data-2026-09-29),
        # and ~2 s of the read either way.  Same values, so no answer moves;
        # a row still hands `_row_phases` a str, or NaN for Unknown.
        catalogs["asteroids"][_PHASES_COL] = (
            catalogs["asteroids"][_PHASES_COL].astype("category"))

    catalogs["minerals"] = _before_refining(catalogs["minerals"], config)

    # Parse Module 1's comp_minerals list-column back into actual lists
    if "comp_minerals" in catalogs["asteroids"].columns:
        catalogs["asteroids"]["comp_minerals"] = _parse_minerals_column(
            catalogs["asteroids"]["comp_minerals"]
        )

    return catalogs
