# -*- coding: utf-8 -*-
"""Run the model from this repository, on tables economicspace built.

    py stage4.py --destination cislunar --output OUT
    py stage4.py --destination cislunar --inputs ../economicspace/asteroid_pipeline --output OUT
    py stage4.py --help

OUT holds the tables to read and gets the result, as with economicspace's
`run_pipeline.py --output`; `--inputs` reads them from another folder.  The
flags are the ones run_pipeline.py has for Stage 4, with the same defaults, so
a command line written for it works here.

It refuses to write into the `asteroid_pipeline` of an economicspace checkout:
the result there is somebody's finished run.  Exit codes: 0 done, 1 declined,
2 refused.
"""
import argparse
import csv
import os
import sys
import time

import spacemission.calc as calc

# What each preset sets.  `full` is the model's own defaults, held to the
# dataclass by tests/test_stage4.py.
PRESETS = {
    "quick": dict(eval_row_cap=400, use_beneficiation=False,
                  optimise_programme_scale=False),
    "standard": dict(eval_row_cap=20_000, use_beneficiation=False,
                     optimise_programme_scale=False),
    "full": dict(eval_row_cap=0, use_beneficiation=True,
                 optimise_programme_scale=True),
}
ASK_ABOVE = 50_000


def whole(text):
    """An int of 0 or more; a negative row cap is misread, not refused, further in."""
    value = int(text)
    if value < 0:
        raise argparse.ArgumentTypeError("%r is negative; use 0 for no cap" % text)
    return value


def share(text):
    """A float from 0 to 1."""
    value = float(text)
    if not 0.0 <= value <= 1.0:
        raise argparse.ArgumentTypeError("%r is outside 0.0 to 1.0" % text)
    return value


# (flag, the field it sets, how it is read, help)
VALUES = (
    ("--rows", "eval_row_cap", whole,
     "rows to evaluate, spread evenly over the catalog; 0 = every row"),
    ("--workers", "parallel_workers", whole, "worker processes; 0 = auto"),
    ("--market-model", "market_model", str,
     "what a delivered kilogram sells for and how much of it clears"),
    ("--surplus-fraction", "surplus_price_fraction", share,
     "what a kilogram past a market ceiling fetches, of full price"),
)
# (flag that sets it True, flag that sets it False, the field, help)
SWITCHES = (
    ("--beneficiated", "--raw", "use_beneficiation",
     "concentrate the ore before flying it, or fly it as mined"),
    ("--search", "--no-search", "optimise_programme_scale",
     "search fleet size and campaigns, or price one mission per body"),
    ("--surplus-sales", "--no-surplus-sales", "sell_surplus_at_discount",
     "sell or abandon what is past a market ceiling"),
    ("--reliability", "--no-reliability", "model_reliability",
     "discount revenue by the chance the mission works"),
    ("--learning-curve", "--no-learning-curve", "model_learning_curve",
     "apply a learning curve to recurring hardware"),
    ("--cost-of-capital", "--no-cost-of-capital", "apply_wacc_compounding",
     "compound up-front costs at the cost of capital"),
)
FIELDS = tuple(v[1] for v in VALUES) + tuple(s[2] for s in SWITCHES)


def build_parser():
    """The command line, from the two tables above."""
    p = argparse.ArgumentParser(prog="stage4", description=__doc__.split("\n")[0])
    p.add_argument("--preset", choices=sorted(PRESETS), default="quick",
                   help="starting point for rows, ore and search (default: quick)")
    p.add_argument("--stages", default="4", help="accepted for run_pipeline.py's sake; 4 only")
    p.add_argument("--destination", choices=sorted(calc.DELIVERY_ARCHITECTURES),
                   help="where the material is sold; must be what the prices are for")
    p.add_argument("--inputs", help="folder of tables to read (default: --output)")
    p.add_argument("--output", required=True, help="folder for the result")
    for flag, field, read, text in VALUES:
        choices = list(calc.MARKET_MODELS) if field == "market_model" else None
        p.add_argument(flag, dest=field, type=read, choices=choices, help=text)
    for on, off, field, text in SWITCHES:
        pair = p.add_mutually_exclusive_group()
        pair.add_argument(on, dest=field, action="store_true", default=None, help=text)
        pair.add_argument(off, dest=field, action="store_false", default=None)
    p.add_argument("--yes", "-y", action="store_true",
                   help="do not ask before a run over %s rows" % format(ASK_ABOVE, ","))
    return p


def live_folder(path):
    """The economicspace checkout's `asteroid_pipeline` that `path` is in, or None."""
    while True:
        parent, name = os.path.split(path)
        if (os.path.normcase(name) == "asteroid_pipeline"
                and os.path.exists(os.path.join(parent, "master.py"))):
            return path
        if parent == path:
            return None
        path = parent


def missing_inputs(config):
    """The files the model will read that are not there."""
    tables = os.path.join(config.input_dir, config.transportation_subdir)
    paths = [os.path.join(config.input_dir, config.asteroid_catalog_file),
             os.path.join(config.input_dir, config.mineral_catalog_file)]
    paths += [os.path.join(tables, name) for name in (
        config.launch_vehicles_file, config.propellants_file,
        config.delta_v_segments_file, config.operational_costs_file)]
    return [path for path in paths if not os.path.isfile(path)]


def priced_for(config):
    """The destination the price table on disk is for, from its first row."""
    path = os.path.join(config.input_dir, config.mineral_catalog_file)
    with open(path, encoding="utf-8", newline="") as fh:
        return (next(csv.DictReader(fh), None) or {}).get("delivery_destination")


def refusal(config, output):
    """Why this run must not start, as printable text, or None."""
    live = live_folder(output)
    if live:
        return ("%s is an economicspace checkout's own folder, and the result in\n"
                "it is somebody's finished run.  Name another --output, and read the\n"
                "tables from there with --inputs." % live)
    gone = missing_inputs(config)
    if gone:
        return ("These tables are not there (--inputs names the folder; economicspace's\n"
                "Stages 1 to 3 write them):\n  " + "\n  ".join(gone))
    stamped = priced_for(config)
    if stamped and stamped != config.delivery_destination:
        return ("The prices in %s are for %s, and this run would fly to %s:\n"
                "every profit in it would be meaningless.  Use --destination %s, or\n"
                "tables priced for %s." % (config.input_dir, stamped,
                                           config.delivery_destination, stamped,
                                           config.delivery_destination))
    return None


def confirmed(rows):
    """Ask before a run that takes minutes to hours; no console is a no."""
    print("\n  %s is a long run." % ("The whole catalog" if not rows
                                     else "%s rows" % format(rows, ",")))
    try:
        return input("  Type 'run' to continue: ").strip().lower() == "run"
    except EOFError:
        print("\n  Nobody to ask.  Pass --yes to run it unattended.")
        return False


def main(argv=None):
    """Set the config from the command line, refuse what cannot work, run it."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.stages.strip() != "4":
        parser.error("this repository is Stage 4; economicspace's run_pipeline.py "
                     "runs Stages 1 to 3")
    config = calc.CONFIG
    output = os.path.abspath(args.output)
    config.output_dir = output
    config.input_dir = os.path.abspath(args.inputs) if args.inputs else output
    if args.destination:
        config.delivery_destination = args.destination
    chosen = dict(PRESETS[args.preset])
    chosen.update({field: getattr(args, field) for field in FIELDS
                   if getattr(args, field) is not None})
    for field, value in chosen.items():
        setattr(config, field, value)

    why = refusal(config, output)
    if why:
        print("\n" + why + "\n")
        return 2
    rows = config.eval_row_cap
    if (not rows or rows > ASK_ABOVE) and not args.yes and not confirmed(rows):
        return 1
    os.makedirs(output, exist_ok=True)
    print("  %s, from %s\n  into %s" % (config.delivery_destination, config.input_dir, output))
    print("  " + ", ".join("%s=%s" % item for item in sorted(chosen.items())))
    start = time.time()
    calc.build_profitability_catalog(config)
    print("  Stage 4 done in %.0f s" % (time.time() - start), flush=True)
    return 0


if __name__ == "__main__":        # a worker re-imports this file
    sys.exit(main())
