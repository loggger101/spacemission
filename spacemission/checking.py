# -*- coding: utf-8 -*-
"""The checks a run makes of its tables and settings, and the list of what it warned of.

Every warning goes through `_warn`, which prints it and keeps it in `_WARNINGS`,
by a code; the manifest beside the result carries the list (`writing.py`).  There
is one list, whichever module warns: clear it, never replace it.

`ready.py` asks which columns are there before a run starts, with the standard
library alone; these read the loaded tables.  A comment that names versions.md, a
master version or `TRANSPORT_CONFIG` means economicspace's.
"""

from typing import Callable, Dict, List

import pandas as pd

from . import _runtime, ready
from .cargo import _DETAILED_COL, _MAKEUP_COL, _PHASES_COL, _parse_phases
from .loading import _CATALOG_PROVENANCE
from .settings import CalcConfig


_WARNINGS: List[dict] = []         # this run's, for its result's manifest


def _warn(code: str, *lines: str) -> None:
    """Print a warning, and keep it for the manifest beside the result.

    A run that goes on after a warning writes a file that looks like any other,
    and the log it was said in is thrown away.  `code` is a name to test for,
    so nobody has to search for the words.
    """
    print("\n".join(lines))
    said = " ".join(lines).split()                  # its first word is WARN or FAIL
    _WARNINGS.append({"code": code, "text": " ".join(said[1:])})


# ─────────────────────────────────────────────────────────────────────────────
# CROSS-MODULE INTEGRITY CHECK
# ─────────────────────────────────────────────────────────────────────────────
def market_config_check(config: CalcConfig) -> None:
    """Refuse a `surplus_price_fraction` outside [0, 1] (v1.22.0).

    A surplus is mass sold PAST a market ceiling, so a fraction above 1.0 says
    a kilogram is worth more for being unsellable, which is not a market model
    anyone means.  It is refused rather than clamped for the reason
    `_market_mode` refuses an unrecognised `market_model`: a silent fallback
    here prices a whole campaign against a model nobody chose, and the only
    symptom is numbers that look slightly generous.

    🚨  AND IT IS NOT MERELY MEANINGLESS, IT INVERTS AN INVARIANT.  The tiered
    knapsack identifies a phase's full-price tier as the first time that phase
    is reached, which is the same question as "the dearer of its two tiers"
    only while the discount is at most full price.  Above 1.0 the discounted
    tier sorts first and draws the market allowance, and the capped load comes
    out worth MORE than the uncapped one -- measured at 1.5 as 945,000 against
    an uncapped 900,000.  That is exactly what `verify.py` check 7 exists to
    catch, so it must not be reachable by configuration.

    Negative is refused on the same line and for a duller reason: it would pay
    the programme to overproduce.
    """
    frac = float(getattr(config, "surplus_price_fraction", 0.0))
    if not 0.0 <= frac <= 1.0:
        raise ValueError(
            "surplus_price_fraction must be between 0.0 and 1.0, not %r. "
            "It is what a kilogram past a market ceiling fetches as a "
            "fraction of the full price; 0.0 is v1.21.0's hard wall and 1.0 "
            "removes the ceiling entirely." % (frac,))
    if getattr(config, "surplus_price_curve", False):
        if not float(config.demand_elasticity) > 0.0:
            raise ValueError("surplus_price_curve needs a demand_elasticity above 0, not %r."
                             % (config.demand_elasticity,))
        if not config.price_engineered_hold:
            raise ValueError("surplus_price_curve needs price_engineered_hold: the mix "
                             "that is re-picked under a ceiling knows only a flat fraction.")


def destination_check(catalogs: Dict[str, pd.DataFrame], config: CalcConfig,
                      architecture: Callable[[str], dict]) -> None:
    """Verify Module 2 priced the material for the destination Module 4 flies to.

    This is the one cross-module mismatch that silently produces a
    plausible-looking but meaningless answer.  Module 2 stamps every row with
    the destination it priced for; if that disagrees with the architecture
    this module is about to cost, the run pairs (say) cislunar-depot prices
    with a re-entry-capsule mission; exactly the inconsistency the
    destination field exists to prevent.

    `architecture` is `calc.delivery_architecture`, asked for the label.
    """
    minerals = catalogs.get("minerals")
    if minerals is None or "delivery_destination" not in minerals.columns:
        _warn("destination_unknown",
              "     WARN   Module 2 catalog carries no `delivery_destination` "
              "column (pre-v1.3.0) - cannot verify pricing matches this "
              "mission architecture.  Re-run Module 2.")
        return

    stamped = str(minerals["delivery_destination"].iloc[0]).strip().lower()
    mine    = str(config.delivery_destination).strip().lower()
    if stamped == mine:
        arch = architecture(mine)
        print(f"     OK  Delivery destination '{mine}' - {arch['label']}")
        return

    _warn("destination_mismatch",
          "     FAIL  DESTINATION MISMATCH - the prices and the mission disagree.",
          f"          Module 2 priced the material for : {stamped}",
          f"          Module 4 is flying it to         : {mine}",
          "        -> Every profit number in this run is meaningless.  Set both",
          "          MINERAL_CONFIG.delivery_destination and",
          "          CALC_CONFIG.delivery_destination to the same value and",
          "          re-run Module 2 before Module 4.")


def phase_price_check(catalogs: Dict[str, pd.DataFrame]) -> bool:
    """Every mineral phase the catalog names has a Stage 2 price (v1.24.0).

    Defect class 1 in its purest form: a phase with a mass in the catalog and
    no row in Stage 2 would be skipped by the valuation, and its mass would
    fall into the residual at the bulk-silicate floor -- troilite valued as
    rock, CO2 ice as rock -- with nothing anywhere saying so.  So a missing
    phase REFUSES the run, naming each phase and both ways out, rather than
    producing a hybrid of the two models that nobody designed.

    True when there is nothing to check: no phase column (an older catalog,
    or `model_mineral_phases` off).  v1.26.0: whichever of the columns
    `load_all_catalogs` kept.
    """
    asteroids = catalogs["asteroids"]
    col = next((c for c in (_MAKEUP_COL, _DETAILED_COL, _PHASES_COL)
                if c in asteroids.columns), None)
    if col is None:
        return True
    names: set = set()
    for text in asteroids[col].dropna().unique():
        if isinstance(text, str) and text:
            names.update(phase for phase, _frac in _parse_phases(text))
    priced = set(str(n) for n in catalogs["minerals"]["name"])
    missing = sorted(names - priced)
    if not missing:
        print(f"     OK  Mineral phases: {len(names)} named by the catalog, "
              f"all priced by Stage 2")
        return True
    print(f"\nFAIL  {len(missing)} mineral phase(s) in the catalog's {col} have "
          f"no Stage 2 price: {missing}")
    if col == _MAKEUP_COL:
        print("     Stage 2 at mineral_value 1.26.0 or later prices them.  Either "
              "re-run Stage 2 (it installs the pinned price release), or set "
              "CALC_CONFIG.model_full_makeup = False to read "
              "comp_phases_detailed.  Aborting.")
    elif col == _DETAILED_COL:
        print("     Stage 2 at mineral_value 1.12.0 or later prices them.  Either "
              "re-run Stage 2 (it installs the pinned price release), or set "
              "CALC_CONFIG.model_detailed_phases = False to read comp_phases.  "
              "Aborting.")
    else:
        print("     Stage 2 at mineral_value 1.11.0 or later prices them.  Either "
              "re-run Stage 2 (it installs the pinned price release), or set "
              "CALC_CONFIG.model_mineral_phases = False for the four-fraction "
              "model.  Aborting.")
    return False


def integrity_check(catalogs: Dict[str, pd.DataFrame], config: CalcConfig) -> None:
    """Verify every mineral named by Module 1 is priced by Module 2.

    This catches the silent failure where a future Module 1 taxonomy edit
    introduces a new mineral that Module 2 has no row for, without this
    check, those minerals would simply not contribute to value (silently).
    """
    print("\n  Integrity check - Module 1 <-> Module 2 mineral coverage ...")

    asteroids   = catalogs["asteroids"]
    mineral_set = set(catalogs["minerals"]["name"].astype(str))

    if "comp_minerals" not in asteroids.columns:
        _warn("minerals_unchecked",
              "     WARN  asteroid catalog has no `comp_minerals` column - skipping check")
        return

    # Every unique mineral name the asteroid catalog references.
    #
    # v1.17.4: over the DISTINCT compositions rather than over every row.  This
    # walked 1.55 million lists: 6.2 million generator steps and 1.55 million
    # `set.update` calls, ~4 s, to build a set of twelve names out of the
    # twenty-five distinct compositions the taxonomy can produce.  Same finding
    # as `_parse_minerals_column` directly above it, and found the same way.
    #
    # A list is not hashable, so the distinct compositions are keyed as tuples
    # and `factorize` reduces them to one entry per composition present.
    #
    # ⚠️  The `isinstance` guard is the OLD loop's guard, kept and not folded
    # into a bare `.map(tuple)`.  `load_all_catalogs` hands this column over
    # already parsed, but nothing forces a caller to, and `tuple()` of the
    # UNPARSED string explodes it into one entry per character, which would
    # report a screenful of one-letter minerals as missing from Module 2.  A
    # loud false alarm in the check that exists to be trusted is still a
    # failure, and skipping non-lists is what the row-by-row walk did.
    referenced = set()
    _, comp_uniques = pd.factorize(
        asteroids["comp_minerals"].map(
            lambda v: tuple(v) if isinstance(v, list) else None),
        use_na_sentinel=False,
    )
    for mins in comp_uniques:
        if isinstance(mins, tuple):
            referenced.update(str(m) for m in mins if m)

    missing = referenced - mineral_set
    extra   = mineral_set - referenced

    if missing:
        _warn("minerals_unpriced",
              f"     FAIL  {len(missing)} mineral(s) named by Module 1 but ABSENT in Module 2:",
              *(f"          * {m}" for m in sorted(missing)),
              "        -> Module 4 will treat these as zero-value contributions.")
    else:
        print(f"     OK  All {len(referenced)} referenced minerals are priced by Module 2")

    if extra:
        # Not an error; Module 2 prices elements (Au, Pt, …) that Module 1
        # doesn't name directly.  Just informational.
        print(f"     NOTE   Module 2 prices {len(extra)} extra rows not named by Module 1 "
              f"(expected: elements + ice + bulk categories)")

    schema_check(config)
    # The VALUE half of the same question: schema_check asks whether the
    # columns and rows are present, stamp_check asks whether the file was
    # written by the Module 3 in this process.  A catalog can pass the
    # first and fail the second, which is exactly the v1.12.0 argon case.
    stamp_check(catalogs)


def schema_check(config: CalcConfig) -> None:
    """Warn when an upstream table predates the columns and rows this module reads.

    Each one fails SILENTLY when missing, because the code that reads it is
    written to tolerate an older table.  Tolerating it quietly is how a run
    ends up flying every propellant tank for free and reporting a number that
    looks like a result.  `ready.py` has the list, for every table; the one
    that was here until spacemission 0.2.0 had nine of the 72 columns.
    """
    stale = ready.gaps(config)
    if not stale:
        return
    _warn("stale_tables",
          f"\n     WARN  The input is STALE - {len(stale)} column(s)/row(s) "
          f"this version reads are missing:",
          *(f"          * {name}: {what}  ->  {does}" for name, what, does in stale),
          "        -> The stage that writes a file rebuilds it from its pin and "
          "overwrites it, so copy asteroid_pipeline/*.csv first. Until then, "
          "the numbers below are not comparable to any committed figure.")


def stamp_check(catalogs: Dict[str, pd.DataFrame]) -> bool:
    """Compare the version STAMPED in each upstream CSV against the module that
    WROTE it.  Returns True when they agree or cannot be compared.

    This closes the half of the staleness problem `schema_check` cannot see.
    That one asks whether the columns and rows this module reads are PRESENT;
    it passes cleanly on a catalog whose VALUES are a release out of date,
    because editing a density or a boil-off rate leaves the schema identical.

    It is not a hypothetical.  During v1.12.0 the argon rows were rewritten,
    Stage 3 was re-run, the CSV did not actually land, and two full-catalog
    runs plus a determinism sweep were measured against the table that was
    being replaced.  Nothing anywhere said so.  The documented mitigation was
    to read Stage 4's row counts against what Stage 3 said it wrote, by eye,
    every time -- which is the kind of habit that works until the day it
    matters.

    What makes this checkable at all is that Stage 3 already stamps its
    `pipeline_version` into every CSV it writes, so the file records the code
    that produced it.  Comparing that to the live module turns "changing any
    number means bumping the version" from a rule someone has to remember into
    one the pipeline enforces on the way past.

    ⚠️  It is a DIAGNOSTIC, not an import.  The other three modules are in this
    process only when `master.py` imported them, which is the normal path.
    A standalone `calc.py` run has no way to know what Module 1, 2 or 3
    currently says, so each comparison it cannot make is skipped rather than
    invented.  That is deliberate: the modules hand off through CSVs on disk
    and must not grow an import edge for a warning.

    🚨  v1.19.1 FIXED WHAT THIS COMPARED, AND IT HAD BEEN WRONG SINCE v1.17.8
    SHIPPED IT.  Every frame in `catalogs` was compared against
    `TRANSPORT_CONFIG`, including `asteroids` (written by Module 1) and
    `minerals` (Module 2).  Those can never equal a transportation version, so
    the check fired on **every run**, named the wrong module, and then advised
    "Re-run Stage 3", which is the one action CLAUDE.md documents as destroying
    every `verify.py` baseline you hold.  A check that cries wolf toward a
    destructive remedy is worse than no check, and this one had been doing it
    for two releases.  See `_CATALOG_PROVENANCE`.

    ⚠️  A LAG HERE IS OFTEN DELIBERATE, which is why the wording below reports
    rather than instructs.  catalog v1.1.1 and transportation v1.12.1 both
    changed no CSV byte and deliberately did NOT re-run their stage; their
    release notes say so.  This cannot tell that apart from a write that failed
    to land, because both look like "the file predates the module".  It reports
    the fact and names where the answer is.
    """
    stale, unknown = [], []
    for key, df in sorted(catalogs.items()):
        if df is None or "pipeline_version" not in getattr(df, "columns", ()):
            continue
        provenance = _CATALOG_PROVENANCE.get(key)
        if provenance is None:
            unknown.append(key)           # load_all_catalogs' assert should
            continue                      # have caught this; say so anyway
        stage, owner = provenance
        module = _runtime.owner(owner)
        live = getattr(getattr(module, "CONFIG", None), "pipeline_version", None)
        if not live:
            continue                      # standalone run: nothing to compare
        for stamped in sorted({str(v) for v in df["pipeline_version"]
                               .dropna().unique()}):
            if stamped != str(live):
                stale.append((key, stage, stamped, str(live)))

    if unknown:
        _warn("stamps_unchecked",
              f"\n     WARN  stamp_check has no provenance entry for "
              f"{', '.join(unknown)}; those files were NOT checked.")

    if not stale:
        return not unknown

    _warn("different_build",
          f"\n     WARN  {len(stale)} upstream CSV(s) were written by a "
          f"different build of the module that owns them:",
          *(f"          * {key}.csv stamped {stamped} - "
            f"Stage {stage} in this process is {live}"
            for key, stage, stamped, live in stale))
    print("        -> The columns and rows are all present, so nothing else "
          "will complain, but a reference VALUE may be a release out of date.")
    print("        -> This may be DELIBERATE. Several releases changed no CSV "
          "byte and chose not to re-run their stage; read the release note in "
          "economicspace's versions.md before acting on this.")
    print("        -> If you do re-run Stage 2 or 3, it rebuilds from its pin "
          "(the price release, the recorded fuel quotes) and overwrites its "
          "CSV, and every verify.py baseline taken against the old one stops "
          "reproducing. Copy asteroid_pipeline/*.csv first. Stage 1 installs "
          "the pinned catalog release; it is a no-op when that release is "
          "already installed.")
    return False
