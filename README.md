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
- [Three version numbers](#three-version-numbers)
- [Layout](#layout)
- [Where it came from](#where-it-came-from)
- [Citations and licence](#citations-and-licence)

## Installing it

```bash
pip install git+https://github.com/loggger101/spacemission@v0.7.0
```

It needs Python 3.12 or later, numpy and pandas below 3.1, and nothing else.

economicspace installs the tag it pins by itself, so there is nothing to
install here if that is what you run.

## Running it

From economicspace, Stage 4 is this package and nothing changes: its launchers,
its command line and its dashboard all run it.

On its own it needs the tables economicspace's Stages 1 to 3 write. The asteroid
catalog can be whole, or split as Stage 1 installs it: `asteroid_catalog.csv` with
each body's class, and `catalog_composition.csv` with what each class is made of.
The model finds out which from the columns, and loads the same bodies from either.
In a clone beside an economicspace checkout that has them:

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

## The settings that move the answer

Every setting is a field of `calc.CalcConfig`, defined in
[`spacemission/settings.py`](spacemission/settings.py), and the comment above a
field says what it does and why it has its default. These are the ones to know
about first. From economicspace they are fields of `MASTER_CONFIG.calc`, and
its dashboard shows every one there is.

| Setting | Default | Effect |
|---------|---------|--------|
| `delivery_destination` | `"earth_surface"` | **Read [Where the material is sold](MODEL.md#where-the-material-is-sold) before changing.** Where the cargo is sold: it decides the mission's architecture, and it has to be the destination the price table was made for |
| `use_beneficiation` | `True` | Return concentrate instead of run-of-mine ore. Charges the extra dig time, processing energy and solar-array mass. **Default since calc v1.17.0**; almost every historical table is `False`. See [Beneficiation](MODEL.md#beneficiation) |
| `beneficiation_recovery` | `0.90` | Fraction of the valuable phase reporting to concentrate |
| `max_concentration_ratio` | `50.0` | Safety cap on feed:concentrate. The purity bound normally binds first |
| `concentration_search_steps` | `7` | Ratios in the coarse sweep of how hard to concentrate, before one refinement pass |
| `concentration_narrowing_rounds` | `4` | Rounds that then close in on the best ratio, each pricing the middle between it and its nearest priced neighbours. **Since calc v1.51.0**; `0` is the search before it, to the bit |
| `use_per_asteroid_dv` | `True` | Δv from each asteroid's own orbital elements. `False` gives every asteroid the same Δv |
| `search_rig_size` | `True` | Give each asteroid the mining rig that makes its best mission, between `rig_size_min_kg` and `rig_size_max_kg`, instead of `mining_hardware_kg` for all. Several times the run time. **Default since calc v1.52.0**; `False` flies the one size. See [The size of the rig](MODEL.md#the-size-of-the-rig-is-searched) |
| `mining_hardware_kg` | `2_000` | The rig's mass, and with the search on the size it tries first |
| `rig_size_min_kg` | `500.0` | The smallest rig the search may pick. A judgement, and ordinary asteroids feel it |
| `rig_size_max_kg` | `32_000.0` | The largest |
| `size_ep_on_flown_load` | `True` | Size the electric stage on the fuel the mission burns. **Default since calc v1.52.0**; `False` is the earlier model, whose engine is far too small wherever the return fuel is made at the asteroid. See [Low-thrust trip time](MODEL.md#gaps-in-what-the-model-charged-for) |
| `search_burn_time` | `True` | Give each asteroid the burn time that makes its best mission, between `burn_time_min_yr` and `burn_time_max_yr`, instead of `ep_target_thrust_yr` for all. **Default since calc v1.52.0**; `False` burns the one time. See [the searches](MODEL.md#so-are-the-burn-time-the-power-supply-and-the-load) |
| `ep_target_thrust_yr` | `3.0` | How long an electric stage may burn, and with the search on the time it tries first |
| `burn_time_max_yr` | `5.87` | The longest burn the search may pick, the most any spacecraft has done. Most missions go to it, because waiting is nearly free here |
| `allow_development_hardware` | `True` | Let missions fly what is being built and has not flown: a reactor, and four engines. **Default since calc v1.52.0** |
| `search_load` | `True` | Try smaller loads than the mission could carry. **Default since calc v1.52.0** |
| `land_on_rockets` | `True` | Set cargo down on the Moon or Mars with a rocket stage carried along for it, not with the engine of the cruise. **Default since calc v1.52.0**; `False` lands on the ion engine. See [Landing](MODEL.md#landing-is-done-by-a-rocket) |
| `mars_landed_fraction` | `0.30` | How much of what enters the air of Mars is cargo on the ground, the same share goods from Earth are priced with. `0` works it out from the heat shield and landing fuel |
| `vehicle_access` | `"on_sale"` | Who has to be able to book the rocket. `"any"` adds NASA's SLS and the sold-out ones, as before calc v1.52.0; `"open"` keeps those any buyer can book |
| `max_launches_per_ship` | `8` | How many launches may fill one ship at a depot in low orbit. **Default since calc v1.52.0**; `1` is one launch a ship. See [Fuel depots](MODEL.md#fuel-depots-and-ships-that-fly-again) |
| `hold_in_pieces` | `True` | Give a ship filled by several launches a hold in as many pieces, joined in orbit. Orbits only. **Default since calc v1.52.0**; `False` keeps it to one fairing |
| `hold_fairing_share` | `0.25` | How much of a rocket's fairing a piece of the hold may take. A judgement with no source |
| `reuse_ships` | `True` | Refit and refuel the ship where it sells its cargo, and fly it again. Orbits only. **Default since calc v1.52.0**; `False` builds a ship for every trip |
| `programme_launch_years` | `30.0` | How many years a programme may go on launching, with a new rig when the last wears out. **Default since calc v1.52.0**; `0` ends it with its first rigs |
| `mining_rate_kg_per_day_per_kg_rig` | `0.10` | Extraction throughput per kg of rig; caps payload and sets time at the asteroid |
| `max_mining_duration_yr` | `3.0` | Ceiling on time at the asteroid, binds how much you can return |
| `nre_recurring_overlap_fraction` | `0.30` | Development share already inside the per-kg recurring rate; `0.0` books both in full |
| `eval_row_cap` | `0` | Stage-4 evaluation cap; `0` evaluates every row. |
| `eval_row_sampling` | `"stride"` | How a cap picks rows. `"stride"` samples the whole belt evenly; `"head"` is the pre-v1.13.0 innermost-N behaviour |
| `parallel_workers` | `0` | Stage-4 worker processes. `0` picks a count from the CPU count and the amount of work; `1` forces the single-core path. See [Parallel evaluation](https://github.com/loggger101/economicspace/blob/main/README.md#parallel-evaluation) |
| `max_mining_fraction` | `1.0` | Share of asteroid mass one mission may remove. `1.0` puts the whole body on the table and leaves the dig rate, the capsule volume and the rocket equation to bound the haul |
| `use_aerocapture_return` | `True` | Makes aerocapture *available*. Trades return Δv for a TPS mass penalty (15% of payload); Stage 4 prices both and flies whichever pays, per asteroid |
| `use_isru_return_propellant` | `True` | Makes ISRU *available* at bodies whose composition supplies the propellant, with the extra rock dug, timed and charged |
| `model_isru_processing` | `True` | Charge the energy and the plant that turn the feed into propellant: Stage 3's `isru_processing_wh_per_kg` (hydrolox 15,200 Wh/kg, electrolysis and liquefaction) goes through the array, and the plant (Stage 3's "ISRU propellant plant throughput") rides with the rig at the rig's rate. **Default since calc v1.32.0**; `False` is the earlier model to the bit. See [What the model charges for](MODEL.md#what-the-model-charges-for) |
| `isru_processing_usd_per_kg` | `0.0` | A flat $/kg on propellant made on site. **Retired at calc v1.32.0**: it was an unsourced `50.0` that `model_isru_processing` now charges as energy and plant, and it was billed on water ISRU, which processes nothing. `50.0` with `model_isru_processing = False` reproduces v1.31.0 |
| `operational_propellants_only` | `True` | Restrict the search to propellants that have flown, and those `allow_development_hardware` adds. `False` admits every development and concept row of Stage 3: nuclear thermal, VASIMR, fusion, Orion pulse |
| `model_tank_mass` | `True` | Put propellant tankage in the rocket equation. Tank mass scales with volume, so this is what stops low-density propellants flying their tanks for free |
| `allow_rtg_power` | `True` | Let the processing plant use radioisotope power where it is lighter than solar (past 3.46 AU), capped by `rtg_max_power_w` |
| `charge_tanker_flights` | `True` | Charge the orbital-refuelling flights a vehicle's escape payload assumes |
| `model_mineral_phases` | `True` | Sell a body as the MINERALS it is made of (Stage 1's `comp_phases`) rather than as four coarse fractions: each phase at the better of its own price and the value of its elements. **Default since calc v1.24.0**; `False` is the earlier model to the bit. See [What the rock is made of](MODEL.md#what-the-rock-is-made-of) |
| `model_refinery` | `True` | Fly the refinery (its energy through the array, its plant with the rig) and value every phase before Stage 2's refining deduction, instead of taking an estimated plant out of the price. **Default since calc v1.25.0**; `False` is the earlier model to the bit. See [What the rock is made of](MODEL.md#what-the-rock-is-made-of) |
| `model_detailed_phases` | `True` | Read Stage 1's `comp_phases_detailed` rather than `comp_phases`: the metal as the kamacite, taenite, tetrataenite and cohenite a class holds, the sulfide by species (pyrrhotite, pentlandite, niningerite, oldhamite, daubreelite), and the phosphates and CAI oxides named. **Default since calc v1.26.0**; `False` is the earlier model to the bit. See [What the rock is made of](MODEL.md#what-the-rock-is-made-of) |
| `model_full_makeup` | `True` | Read Stage 1's `comp_makeup` instead: every mineral of the asteroid's type, adding up to the whole of it. **Default since calc v1.52.0**; `False`, or tables without the columns, is the detailed phases above. See [All of it](MODEL.md#all-of-it-by-mineral-and-by-element) |
| `refine_rock` | `False` | Also try melting the rock for its oxygen and metals, and keep it where it pays. It has not, at the published plant. See [Taking the rock apart](MODEL.md#taking-the-rock-apart) |
| `charge_insurance` | `False` | Charge Module 3's two insurance premiums: a $1.5M third-party liability flat and launch insurance at 10% of (launch + spacecraft book value). **Off since calc v1.20.0** because a premium is priced off an underwriter's book rather than off a mass; every table measured before it is a `True` run. See [What the model deliberately does not charge for](MODEL.md#what-the-model-deliberately-does-not-charge-for) |
| `optimise_architecture_per_asteroid` | `True` | Search return mode and propellant sourcing per target rather than fixing them catalog-wide |
| `selection_objective` | `"cost_revenue_ratio"` | What the per-asteroid search maximises. `"profit"` restores pre-v1.10.0 behaviour |
| `return_structure_frac_of_payload` | `0.15` | Return-vehicle structure as a fraction of the haul, on top of the 500 kg base |
| `nre_amortization_missions` | `1` | Programme size N. With the search on it is the FLOOR rather than the answer |
| `optimise_programme_scale` | `True` | Search programme size and fleet size per asteroid instead of setting N. **Default since calc v1.17.0.** It changes the question the run answers, so most historical tables are `False`, at N = 1. See [Programme scale](MODEL.md#programme-scale) |
| `market_model` | `"capacity_cap"` | What a delivered kilogram sells for and how much of it clears. `"capacity_cap"` holds price constant and clips quantity at Stage 2's `annual_market_kg`; `"single_mission"` pins N = 1; `"elasticity"` is the v1.14.0 demand curve; `"unbounded"` is a diagnostic. **Default since calc v1.21.0**, replacing the `model_market_saturation` flag. See [The market model](MODEL.md#what-the-model-charges-for) |
| `demand_elasticity` | `0.5` | How fast a price falls as more is sold. Read by `surplus_price_curve`, for the cargo past a ceiling, and by the `"elasticity"` market model, for all of it |
| `sell_surplus_at_discount` | `True` | Sell what is past a market ceiling at a discount instead of abandoning it. **Default since calc v1.22.0**; `False` is v1.21.0's hard wall, which is what the 2026-09 campaign measured. Ceilings still bound the programme, because the marginal kilogram past one is worth strictly less than the one before it. See [The market model](MODEL.md#what-the-model-charges-for) |
| `surplus_price_fraction` | `0.5` | What a kilogram past a ceiling fetches, as a fraction of the full price. Read ONLY when `sell_surplus_at_discount` is `True`; `0.0` reproduces the wall |
| `surplus_price_curve` | `True` | Let the price go on falling the further past the ceiling the cargo goes, down a curve of `demand_elasticity`, instead of the flat fraction above. **Default since calc v1.52.0** |
| `max_fleet_ships` | `64` | Where the fleet ladder stops. Rows piling up against it mean their payloads have no finite market, not that bigger is better; the run says so |
| `programme_search_steps` | `8` | Rungs in the coarse fleet sweep, before one refinement pass. Same idiom as `concentration_search_steps` |
| `refine_every_fleet_size` | `True` | What that pass prices: every fleet size between the rungs on either side of the best one. **Since calc v1.51.0**; `False` is the four sizes it priced before, to the bit |
| `model_rig_trip_limit` | `True` | Cap rig life in duty CYCLES as well as calendar years. Inert at N = 1 |
| `model_programme_calendar` | `True` | Charge the calendar a programme actually spans: the NRE and rig are bought once and carried across every campaign. Inert at N = 1; also what makes the programme search two-dimensional |
| `contingency_fraction` | `0.20` | Flat contingency on the cost cascade |
| `apply_wacc_compounding` | `False` | Cost of capital: compound up-front costs over the mission, bucketed by when each is incurred, at Module 3's 10% WACC. **Off since calc v1.22.0** because a discount rate is a statement about whose money this is, which is outside a marginal-cost model; it also silences `model_programme_calendar`, whose multipliers are exactly 1.0 at a zero rate. See [What the model deliberately does not charge for](MODEL.md#what-the-model-deliberately-does-not-charge-for) |
| `model_reliability` | `False` | Multiply expected revenue by `P(launch) x P(cruise) x P(mining)` while charging every cost in full. **Off since calc v1.22.0**: two of those three are assumptions about a machine nobody has built, and multiplying the answer by them buries them in every headline. A default run now answers what it costs IF IT WORKS |
| `model_reliability_growth` | `True` | Let `p_mining` grow across a programme under the Duane model rather than sitting at the first-of-kind figure. Inert while `model_reliability` is off |
| `model_learning_curve` | `False` | Apply a learning curve to recurring hardware across a programme. **Off since calc v1.22.0**: it is a statement about a factory's learning, fitted to programmes that built dozens of articles, and this one prices the marginal physics. Exactly inert at N = 1 either way |
| `learning_curve_rate` | `0.85` | Crawford unit-curve rate: each doubling of cumulative production cuts the nth unit's cost to this. Read ONLY when `model_learning_curve` is `True` |

⚠️  **`use_isru_return_propellant` and `use_aerocapture_return` mean
"available", not "mandatory".** Stage 4 prices every feasible combination per
asteroid and flies the one that pays, so these do not force an architecture on
the catalog. ISRU is additionally gated on physics: the propellant has to be
makeable from what the body is actually made of, and the rock it takes is dug,
timed and charged like any other feed.

"Makeable" is not only hydrolox. Electrolysing water into cryogenic hydrogen
and oxygen is the *hardest* thing you can do with asteroid water; a steam
rocket boils it and thrusts on the vapour at **1.00 kg of water per kg of
propellant** against hydrolox's 1.286, with no electrolyser, no liquefaction
and no cryogenic tank, and buys that at 190 s of specific impulse against 452.
Which trade wins varies by body, so it is resolved in the per-asteroid search.
Stage 3 states the feed ratio and the feed material on each propellant row.

Since calc v1.32.0 it also states what turning the feed into propellant
costs, and hydrolox pays it: **15.2 kWh per kg** to split the water and
liquefy both gases, on top of the 3.2 kWh/kg of liberating it, and a plant
the size of **one kilogram per 7.28 kg of propellant a year**. Charged, it
wins no sampled row at any destination. The ISRU that wins is water burnt as
it comes. See [What the model charges for](MODEL.md#what-the-model-charges-for).

🚨  **The dangerous corner is ISRU on *and* aerocapture off**, and what closes
it is `return_structure_frac_of_payload`. Without a payload-proportional term
in the cascade nothing scales with returned mass, the launch-mass constraint
goes slack, and a 30 km body "returns" 7.4e14 kg in a 500 kg capsule for a
fictional $7.8e17 profit. **Set that field to `0.0` and the corner reopens.**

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
| `landing_stage_kg` | The rocket stage, or on Mars the entry system, that sets the cargo down (calc v1.52.0). It is inside `m_dry_return_kg`, and 0.0 where nothing lands |
| `m_dry_return_kg` | Return-vehicle dry mass actually flown, the 500 kg base plus `return_structure_frac_of_payload` of the haul, and what lands it. Compare it to `max_payload_kg`: a ratio far above ~7:1 means something has gone slack |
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

It has releases of its own, ready-made, one file for each kind of computer, for
Python 3.12 and later. Nothing has to be compiled:

| computer | file |
|---|---|
| Windows, Intel or AMD | `es_core-1.1.0-cp312-abi3-win_amd64.whl` |
| Linux, Intel or AMD | `es_core-1.1.0-cp312-abi3-manylinux_2_28_x86_64.whl` |
| Linux, ARM | `es_core-1.1.0-cp312-abi3-manylinux_2_28_aarch64.whl` |

```bash
pip install https://github.com/loggger101/spacemission/releases/download/engine-1.1.0/es_core-1.1.0-cp312-abi3-win_amd64.whl
```

`SHA256SUMS`, beside them, has each file's checksum; pip checks it if the
address ends in `#sha256=` and that number.

Most releases of the model leave the Rust alone, so one engine serves several of
them. `spacemission.ES_CORE_VERSION` is the one this model uses. Every build also
has a fingerprint of the Rust it was made from, and one made from any other is not
used, whatever its version says: the run says why, and the Python runs.

On another kind of computer, or after changing the Rust, build it from a
checkout. That needs a Rust toolchain (rustup, and on Windows the MSVC Build
Tools):

```bash
pip install maturin==1.9.6
pip install -r requirements-rust.txt
```

After changing the Rust, also run `python rust/es_core/source_id.py --write`. It
puts the new fingerprint where the model reads it.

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
| 9 | columns | a table with a column the tests do not know of, which the model could start to read with nothing warning that an older table lacks it |

Number 6 recomputes economicspace's Stage 2 table, so it stayed there, as
`verify_stage2.py`; the number is not used again here.

`python verify.py invariants` runs 4, 5, 7, 8 and 9 and needs no baseline;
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
| `checks/reach_destinations.py` | the Rust engine's closer test, which has no twin in Python: an engine built to do so flies what the test rules out. Run it after any change to `reach.rs` or to what a mission pays |
| `rust/es_core/gate/gate_all.sh` | the whole Rust gate: every ported part against the Python, and every planted fault caught. [Its README](rust/es_core/README.md) says how to run it |
| `check_docs.py` | the documents still describe the code: counts, links, tables, pins and stamps, in about a second |
| `tree_check.py` | the files on disk are the ones git holds; every harness runs it first |
| `platform_check.py` | whether this computer can reproduce the recorded hashes. A difference in the last bit is not a fault |
| `python -m pytest` | the package, the command line and the small tools |

CI runs the tests and `check_docs.py` on Windows and Linux, and on Windows and
Linux (x86-64 and arm64) builds the Rust and holds it to the Python on the same
computer. The files a release carries are the ones that passed there. It takes
the tables from economicspace's Stages 1 to 3. **It says
nothing about whether a number moved**: the baselines are not in the
repository, so that stays a check you run before committing.

## Three version numbers

- `spacemission.__version__` counts releases of this package, and is what an
  application pins. [CHANGELOG.md](CHANGELOG.md) has them.
- `calc.CalcConfig.pipeline_version`, now `1.52.0`, is the model's own line. It
  is stamped into every row, and moves when a release can move a number a run
  produces. It carried on from economicspace's, whose
  [versions.md](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#module-changelogs)
  has every release up to the move, and the measurements behind them.
- `spacemission.ES_CORE_VERSION` is the Rust engine's, and moves only when the
  Rust does. [Its own CHANGELOG](rust/es_core/CHANGELOG.md) has its releases.

A run also writes `profitability_catalog.manifest.json` beside its result: the
commit of the engine and of the application that ran it, the version and
fingerprint of the Rust that ran (null when the Python did), which tables it read
(each one's stamp and size, its sha256 except for the bodies', and its release
where a manifest beside it says so), and every warning the run printed, each
with a `code` to test for.

## Layout

```
spacemission/          The package
    calc.py            The model: the search and the cost cascade
    loading.py         Reading the tables, and the opt-in cache of the catalog
    checking.py        What is wrong with them, and the list of a run's warnings
    writing.py         The result, its manifest, and what a run prints of it
    settings.py        Every setting, its default and what it is for
    trajectory.py      Delta-v from an orbit to each destination and back
    cargo.py           What a hold is worth: the phases a rock is sorted into,
                       the refinery, market ceilings, the best load
    dials.py           Which settings a screen should show, and their limits
    ready.py           Which tables a run reads, and what stops or spoils one
    economy.py         The solar_system destination: programmes to all of them at once
    _runtime.py        Encoding, worker quiet mode, the folders, and what an
                       application registers
stage4.py              Run the model from here
verify.py              The checks every change to the model runs
checks/                Checks run on their own:
    bound_destinations.py     the bounds at every destination
    reach_destinations.py     what the engine's closer test rules out, flown
    cargo_golden.py           records the calls tests/test_cargo_golden.py replays
    cargo_codec.py            how those calls are written down and read back
    catalog_cache_check.py    the opt-in catalog cache against the CSV
    composition_range.py      a body re-priced under each class it could be
    install_prices.py         make a folder price another destination
rust/es_core/          The Rust engine, its measurements and its gate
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
asteroids, [spacevalue](https://github.com/loggger101/spacevalue) the prices, and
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
