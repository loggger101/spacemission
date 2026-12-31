# -*- coding: utf-8 -*-
"""The Rust engine's closer test at every destination, by searching what it rules out.

    python rust/es_core/source_id.py --write
    python -m maturin build --release -m rust/es_core/Cargo.toml --features audit_reach -o DIR
    (install DIR's wheel in an environment of its own)
    python checks/reach_destinations.py [--rows N] [--dest NAME ...] [--set NAME=VALUE ...]

`reach.rs` says which missions cannot beat the one in hand, and nothing flies
them.  It has no twin in Python, so a no that is wrong shows nowhere: the run
just ends on a worse mission.  An engine built with `audit_reach` flies them
all the same and stops at the first that would have won; this flies that engine
over a stride of the catalog, everything at its default but what `--set` says.

**A few hundred asteroids are not enough.**  In 2026-12 a test that was wrong
on one asteroid in 1,200 passed 150 at each destination.  6,000 at each take
about 45 minutes on 12 processes.

A stop names the mission and not the asteroid; `--rows 1` and up finds it, or
a print in `calc.evaluate_asteroid`.  Prices are read as
`checks/bound_destinations.py` reads them, and nothing installed is written.
"""
import argparse
import contextlib
import dataclasses
import io
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def main() -> int:
    """Fly each destination; 0 only if the engine checks itself and none stopped."""
    from bound_destinations import MODEL, installed_release, price_table
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rows", type=int, default=6000)
    ap.add_argument("--dest", nargs="+", default=list(MODEL.DELIVERY_ARCHITECTURES))
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--set", nargs="+", default=[], metavar="NAME=VALUE",
                    help="settings to change, as the config spells them")
    ap.add_argument("--input", default=MODEL.CONFIG.input_dir,
                    help="the folder Stages 1-3 installed into")
    a = ap.parse_args()
    if not getattr(MODEL._ES_CORE, "AUDIT_REACH", False):
        print("NOT VERIFIED: this engine was not built with --features audit_reach")
        return 2
    changed = {}
    for pair in a.set:
        name, value = pair.split("=", 1)
        now = getattr(MODEL.CONFIG, name)
        changed[name] = value == "True" if isinstance(now, bool) else type(now)(value)
    release, bad = installed_release(a.input), 0
    with tempfile.TemporaryDirectory() as tmp:
        for dest in a.dest:
            config = dataclasses.replace(
                MODEL.CONFIG, delivery_destination=dest, eval_row_cap=a.rows, eval_row_sampling="stride",
                parallel_workers=a.workers, input_dir=a.input, output_dir=tmp,
                mineral_catalog_file=price_table(a.input, release, dest), **changed)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    df = MODEL.build_profitability_catalog(config)
            except TypeError as e:
                if "audit_reach" not in str(e):
                    raise
                bad += 1
                print("%-14s FAIL  %s" % (dest, e), flush=True)
                continue
            if not len(df):
                bad += 1
            print("%-14s %s  %d of %d asteroids close" % (dest, "OK  " if len(df) else "NOT VERIFIED", len(df), a.rows),
                  flush=True)
    print("%d of %d destinations failed" % (bad, len(a.dest)) if bad else "nothing ruled out would have won")
    return int(bad > 0)


if __name__ == "__main__":
    sys.exit(main())
