# spacemission

The best mission to each asteroid, and what it costs. Given a table of
asteroids, a table of what their minerals sell for and a table of what can fly
there, it searches the missions that could fetch a load home from every body:
which vehicle and propellant, which route, how much ore and how far to
concentrate it, what powers the rig, whether to make propellant on site, and
how many ships to fly how many times. The rocket equation sizes each one, every
kilogram and service in it is billed, and the row written is the best of them.

It is Stage 4 of
[economicspace](https://github.com/loggger101/economicspace), which builds the
three tables it reads, runs it, and holds the results. **No asteroid pays for
its own mission at today's prices**, and that is the answer the model gives,
not a fault in it; economicspace's README has the current figures.

What the model does with a kilogram, what it charges for, what it declines to
charge for and what it cannot capture is in [MODEL.md](MODEL.md).

## Contents

- [Installing it](#installing-it)
- [Running it](#running-it)
- [Reading `profitability_catalog.csv`](#reading-profitability_catalogcsv)
- [The Rust engine](#the-rust-engine)
- [Verifying a change](#verifying-a-change)
- [Two version numbers](#two-version-numbers)
- [Layout](#layout)
- [Where it came from](#where-it-came-from)
- [Citations and licence](#citations-and-licence)

## Installing it

```bash
pip install git+https://github.com/loggger101/spacemission@v0.1.0
```

It needs Python 3.12 or later, numpy, pandas below 3.1 and
[spacevalue](https://github.com/loggger101/spacevalue), which decides what a
hold is worth. spacevalue is pinned to one release, because another release of
it is another model: importing `spacemission.calc` beside a different one is
refused, with the command that fixes it.

economicspace installs the tag it pins by itself, so there is nothing to
install here if that is what you run.

## Running it

From economicspace, Stage 4 is this package and nothing changes: its launchers,
its command line and its dashboard all run it.

On its own it needs the tables economicspace's Stages 1 to 3 write. In a clone
beside an economicspace checkout that has them:

```bash
python stage4.py --destination cislunar --inputs ../economicspace/asteroid_pipeline --output out
```

That is 400 asteroids spread over the whole belt, flown with raw ore and one
mission each, in about a minute. `--preset full` is the model's own defaults on
every asteroid, which takes hours; it asks first. The flags are the ones
economicspace's `run_pipeline.py` has for Stage 4, so a command line written
for one works in the other, and `python stage4.py --help` lists them.

It refuses to start when the prices in the folder are for another destination
than the one asked for, when a table is missing, and when the output would land
in an economicspace checkout's own `asteroid_pipeline`, where the result is
somebody's finished run.

From Python:

```python
import spacemission.calc as calc

calc.CONFIG.input_dir = "../economicspace/asteroid_pipeline"
calc.CONFIG.output_dir = "out"
calc.CONFIG.delivery_destination = "cislunar"   # what the prices are for
calc.CONFIG.eval_row_cap = 400
frame = calc.build_profitability_catalog(calc.CONFIG)
```

Guard that with `if __name__ == "__main__":` in a script. A run starts worker
processes, and on Windows each one imports the script that started it.

Every setting is a field of `calc.CalcConfig`, and the comment above a field
says what it does.

## Reading `profitability_catalog.csv`

One row per asteroid; the best mission found for it, across vehicle ×
propellant × return mode × propellant sourcing × rendezvous apsis ×
concentration ratio, sorted by `profit_usd` descending. Note that the *file*
is sorted by profit while the *search* that produced each row optimises
`selection_objective` (cost/revenue by default); those are different questions
and the sort order is the less useful of the two.

Two columns, **`pipeline_version` and `catalog_date`**, are provenance and must
be stripped before comparing two runs; `PROVENANCE` in `verify.py` is the
authoritative list. The column total is deliberately not written here. Ask the
file: `len(pd.read_csv(path, nrows=1).columns)`.

The ones to look at first:

| Column | Meaning |
|--------|---------|
| `designation`, `name`, `spectral_type`, `comp_group` | Which asteroid, and what it's made of |
| `viable` | `profit_usd > 0`. The headline filter |
| `profit_M$`, `gross_M$`, `cost_M$` | Same numbers as the `_usd` columns, in millions, for reading |
| `roi` | `profit / total_cost` |
| `usd_per_kg_cost` | Mission cost per kg actually returned, the cleanest cross-asteroid comparison |
| `vehicle`, `propellant`, `isp_s` | The winning combination |
| `aerocapture_return`, `isru_return` | The architecture the search chose **for this asteroid** |
| `rendezvous_apsis` | `aphelion`, `perihelion` or `reference`, which apsis the transfer meets the target at, resolved against the destination |
| `isru_propellant_kg`, `isru_feed_kg` | Return propellant made on site, and the rock dug to make it. That feed comes off the throughput and mineable-mass budgets before any ore is loaded |
| `isru_plant_kg`, `isru_processing_power_w` | The plant that makes that propellant, and its draw (calc v1.32.0). The plant is in `hardware_total_kg` and the rig's cost; the draw is in `processing_power_w`. Both 0.0 unless the propellant has to be processed, which is hydrolox |
| `dv_out_m_s`, `dv_ret_m_s` | Per-asteroid Δv from its own orbital elements, including any low-thrust penalty |
| `dv_penalty_factor` | 1.0 for chemical, 1.5 for electric; electric can't fly impulsive burns |
| `max_payload_kg` | Material actually returned, after the mining-fraction, rocket-equation, volume and throughput caps |
| `mining_duration_yr` | Time at the asteroid to dig that payload; floors at `station_keeping_floor_yr` |
| `throughput_cap_kg`, `throughput_fits` | Most the rig could dig in `max_mining_duration_yr`, and whether that bound bit |
| `bulk_value_usd_per_kg` | Stage-2 prices × Stage-1 composition × PGM enrichment |
| `volume_fits` | `False` means the capsule volume cap bound the payload, not the mass budget |
| `m_launch_kg`, `m_outbound_prop_kg`, `m_return_prop_kg`, `m_at_asteroid_kg`, `tps_mass_kg` | The mass cascade |
| `m_dry_return_kg` | Return-vehicle dry mass actually flown, the 500 kg base plus `return_structure_frac_of_payload` of the haul. Compare it to `max_payload_kg`: a ratio far above ~7:1 means something has gone slack |
| `ep_system_kg`, `ep_power_w`, `ep_system_cost_usd` | The electric stage: its mass, its power and its price |
| `*_cost_usd` | The cost cascade, line by line: launch, outbound and return propellant, hardware, mining rig, power system, EP stage, tankage, tanker flights, capsule, heat shield, ops, recovery, liability, licensing, launch insurance, NRE, autonomy NRE, contingency. **Do not add up every column**: `hardware_cost_usd` is already the sum of the mining rig, capsule, power system, EP stage and tankage columns, `launch_cost_usd` already holds the tanker flights, and `total_cost_usd` and the time buckets in the next row are totals too. `liability_cost_usd` and `launch_insurance_cost_usd` are **0.0** unless `charge_insurance` is set; the columns stay so a charged run and an uncharged one have the same schema |
| `upfront_cost_usd`, `ongoing_cost_usd`, `end_of_mission_cost_usd`, `wacc_multiplier*` | Cost by time bucket, and the WACC factor applied to each. ⚠️  Every `wacc_multiplier*` is **1.0** unless `apply_wacc_compounding` is set, which is off by default since calc v1.22.0. With it set the rig's salvage sits in the end bucket, so `end_of_mission_cost_usd` can be negative |
| `saturation_multiplier`, `market_clearing_fraction`, `unsold_payload_kg`, `surplus_payload_kg` | What the market did to the load. The first is a PRICE multiplier and is 1.0 in every model but `elasticity`; the rest are quantity. `market_clearing_fraction` is the share of the assembled load's gross value that cleared, `surplus_payload_kg` is mass sold past a ceiling at `surplus_price_fraction`, and `unsold_payload_kg` is mass that earned nothing. The last two are exclusive: which one carries the mass is `sell_surplus_at_discount`, and `verify.py` check 7 asserts it |
| `p_success`, `p_mining`, `learning_curve_factor` | ⚠️  All **1.0** by default since calc v1.22.0. `model_reliability` and `model_learning_curve` are off, so these read as "no discount applied" rather than as a measurement |
| `programme_missions`, `fleet_ships`, `missions_per_ship`, `trips_per_ship`, `programme_span_yr`, `programme_calendar_multiplier` | The programme the search chose. N = fleet x campaigns-per-ship, and `trips_per_ship` is what the rig's two bounds allow. ⚠️  The calendar multiplier is 1.0 whenever the cost of capital is off, because it is time-value |
| `pipeline_version`, `catalog_date` | Which version of Stage 4 produced this row, and when |

`spacemission.calc.preview()`, which is what economicspace's
`python modules/calc.py` runs, also prints a top-20 table, a breakdown by
composition group, the winning vehicle × propellant combinations, and a bar
chart of where the money goes.
That last one is the fastest way to see which lever matters: launch-dominated
means try a cheaper vehicle, NRE-dominated means amortise across missions,
WACC-dominated means shorten the mission. ⚠️  The last of those cannot happen
under the calc v1.22.0 defaults, where the cost of capital is off and every
WACC multiplier is exactly 1.0.

Every mineral price column carries a `_usd_per_kg` suffix, prices are
normalised to USD/kg on the way in, everywhere, so the unit is never in
question downstream.

## The Rust engine

The search is written twice: in Python, in
[`spacemission/calc.py`](spacemission/calc.py), and in Rust, in
[`rust/es_core`](rust/es_core/README.md), which answers the same questions with
the same bits and is many times faster (economicspace's README has the measured
wall clocks). Rust is used wherever it is installed; without it the Python runs
and says so.

```bash
pip install maturin==1.9.6
pip install -r requirements-rust.txt
```

It needs a Rust toolchain (rustup, and on Windows the MSVC Build Tools).
`ECONOMICSPACE_RUST=0` forces the Python and `=1` refuses to start without the
Rust; the names of the environment variables stayed when the code moved.

## Verifying a change

Almost every release is argued from **bit-identity**: the claim is not "the
numbers look right", it is "these are the same floats, and here is the hash".
`verify.py` is those checks. It needs a checkout, installed with what the
checks use, and the catalogs in `asteroid_pipeline/` as any run does. Take a
baseline on a clean tree **before** editing:

```bash
pip install -e ".[test]"
python verify.py baseline --tag before
```

It builds four cells, raw and beneficiated, each with the programme search off
and on, and keeps their CSVs and hashes under `.verify/`. Then make the change
and compare:

```bash
python verify.py check --tag before
```

| # | check | catches |
|---|---|---|
| 1 | bit-identity vs the baseline | any change to any number, column by column and by hash |
| 2 | each pruner on vs off | the pre-filter and the solver drifting apart (they are two statements of one algebra), or the combo or rung bound skipping a candidate that would have won |
| 3 | serial vs 8 workers | a worker seeing different reference data from its parent |
| 4 | mass ledger | a kilogram in the rocket equation with no price in the ledger |
| 5 | never-worse | a search optimising something other than what it reports |
| 7 | market ceilings | a capacity ceiling that pays rather than costs, and the three market columns swapping meanings: `saturation_multiplier`, `unsold_payload_kg` and `surplus_payload_kg` |
| 8 | bounds | a bound that is not admissible: the combo bound asserted on every solve and every programme rung, and the rung ceiling on every market-capped sale, with pruning off; it must also catch a planted floor 1.6x too high and a planted ceiling 1.6x too low |

Number 6 recomputes economicspace's Stage 2 table, so it stayed there, as
`verify_stage2.py`; the number is not used again here.

`python verify.py invariants` runs 4, 5, 7 and 8 and needs no baseline;
`--cells` takes a subset. The tables are read from the folder
`ASTEROID_PIPELINE_OUTPUT_DIR` names, else from the economicspace checkout
beside this one (`ECONOMICSPACE_DIR` names another), and that folder is never
written to.

🚨  **`check` refuses a baseline taken over a modified model.** Baseline a tree
that already carries the change and check 1 compares the change with itself and
prints **MATCH** on every cell. Pass `--allow-dirty-baseline` only when the edit
really was unrelated.

⚠️  A full `check` builds about twenty cells and takes roughly half an hour,
most of it check 2, which runs the search unpruned. Iterate with

```bash
python verify.py check --tag before --skip prune parallel
```

which is about five minutes and still catches any change to any number, then
run the full set once before committing.

**Add to `verify.py` rather than starting another harness**, and read its
header's list of past harness bugs before writing a comparison of your own.

The rest, each on its own:

| | what it answers |
|---|---|
| `checks/bound_destinations.py` | check 8 at all eight destinations. A bound right at one can be wrong at another; run it after any change to a bound |
| `rust/es_core/gate/gate_all.sh` | the whole Rust gate: every ported part against the Python, and every planted fault caught. [Its README](rust/es_core/README.md) says how to run it |
| `check_docs.py` | the documents still describe the code: counts, links, tables, pins, stamps and measured wall clocks, in about a second |
| `tree_check.py` | the files on disk are the ones git holds; every harness runs it first |
| `platform_check.py` | whether this computer can reproduce the recorded hashes. A difference in the last bit is not a fault |
| `python -m pytest` | the package, the command line and the small tools |

CI runs the tests and `check_docs.py` on Windows and Linux, and on Linux
(x86-64 and arm64) builds the Rust and holds it to the Python on the same
computer. It takes the tables from economicspace's Stages 1 to 3. **It says
nothing about whether a number moved**: the baselines are not in the
repository, so that stays a check you run before committing.

## Two version numbers

- `spacemission.__version__` counts releases of this package, and is what an
  application pins. [CHANGELOG.md](CHANGELOG.md) has them.
- `calc.CalcConfig.pipeline_version`, now `1.50.0`, is the model's own line. It
  is stamped into every row, and moves when a release can move a number a run
  produces. It carried on from economicspace's, whose
  [versions.md](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#module-changelogs)
  has every release up to the move, and the measurements behind them.

A run also writes `profitability_catalog.manifest.json` beside its result, with
the commit of the engine and of the application that ran it.

## Layout

```
spacemission/          The package
    calc.py            The model: its settings, the search, the cost cascade
    _runtime.py        Encoding, worker quiet mode, the folders, the
                       spacevalue pin, and what an application registers
stage4.py              Run the model from here
verify.py              The checks every change to the model runs
checks/                Checks run on their own:
    bound_destinations.py     the bounds at every destination
    cargo_golden.py           records the calls spacevalue's tests replay
    catalog_cache_check.py    the opt-in catalog cache against the CSV
    composition_range.py      a body re-priced under each class it could be
    install_prices.py         make a folder price another destination
rust/es_core/          The Rust engine, its measurements and its gate
runtimes/              The log behind the wall clocks calc.py quotes
check_docs.py          The documents still describe the code
tree_check.py          Does the disk hold what git says it holds?
platform_check.py      Can this computer reproduce the recorded hashes?
requirements-lock.txt  The versions the published numbers were measured on
tests/                 What pytest runs
MODEL.md               What the model does, charges for, declines, cannot capture
CLAUDE.md              How to edit it safely: the rules and the closed questions
CITATIONS.md           The works behind the model's own constants
CHANGELOG.md           Releases of this package
```

## Where it came from

This was `modules/calc.py` in
[economicspace](https://github.com/loggger101/economicspace), with the harnesses
around it, until December 2026. It moved without changing a bit, and its
history moved with it. The rest of that pipeline had already left the same way:
[AsteroidCatalog](https://github.com/loggger101/AsteroidCatalog) builds the
asteroids, spacevalue the prices, and
[spacecost](https://github.com/loggger101/spacecost) the vehicles, propellants
and burns.

Two sister repositories read it. [spacesheet](https://github.com/loggger101/spacesheet)
works one mission out again from the equations and holds it to the row this
model wrote, and [spaceruns](https://github.com/loggger101/spaceruns) runs the
full catalogs and keeps the record of them.

## Citations and licence

The code is MIT ([LICENSE](LICENSE)). [CITATIONS.md](CITATIONS.md) has the works
behind the constants and assumptions in the model itself. The asteroid data and
the prices carry conditions of their own, which economicspace's
[CITATIONS.md](https://github.com/loggger101/economicspace/blob/main/CITATIONS.md)
sets out: a result published from them owes those citations.
