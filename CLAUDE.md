# CLAUDE.md: working in this repo

The rules that will bite you, the invariants, and the decisions that look wrong
and are not. `spacemission/calc.py` is the model and `rust/es_core` the same
search in Rust; `loading.py`, `checking.py` and `writing.py` are the run around
it. `stage4.py` runs it from here, and
[economicspace](https://github.com/loggger101/economicspace) runs it everywhere
else.

| file | is the authority for |
|---|---|
| [`README.md`](README.md) | what this is, how to run it and how to verify a change |
| [`MODEL.md`](MODEL.md) | what the model does, charges for, declines and cannot capture |
| [`CITATIONS.md`](CITATIONS.md) | the works behind the model's own constants and comments |
| [`CHANGELOG.md`](CHANGELOG.md) | releases of this package |
| [`rust/es_core/CHANGELOG.md`](rust/es_core/CHANGELOG.md) | releases of the Rust engine |
| [`rust/es_core/README.md`](rust/es_core/README.md) | what the Rust ports, what it measured, and its gate |
| economicspace's [`versions.md`](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md) | every calc release up to 1.50.0, every superseded number and every full run's figures |
| economicspace's [`LESSONS.md`](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/LESSONS.md) | how most of these rules were learned (frozen 2026-10-17) |

**The code moved from economicspace with its comments unchanged.** A comment
that names `versions.md`, `LESSONS.md`, `run_pipeline.py`, `master.py`, or the
README's wall clocks means economicspace's, the first two as linked above, at
the tag that holds them whole; one that names MODEL.md or
CLAUDE.md means the files here.

## Before you touch anything

- **Take a baseline on a clean tree before editing the model:**
  `py verify.py baseline --tag <current>`, then edit, then
  `py verify.py check --tag <current>`. Never edit `spacemission/` while a
  `verify.py` run or a gate is going: its workers import it as they start.
- **The tables come from economicspace's Stages 1 to 3**, read from the
  checkout beside this one (README, "Verifying a change"). Never run one of
  those stages to test something here: each overwrites the tables every
  baseline was measured on. Nothing here writes into that folder, and
  `stage4.py` refuses to.
- **Gate and shadow runs work in copies outside a synced folder**
  (`gate/make_workdir.sh`, `checks/install_prices.py` for another destination).
- **Run `py check_docs.py`** (about a second, no tables) after touching a
  document, a setting, a pin or a printed number.
- Ask the machine for its interpreter (`py -0`) and never type a version into a
  document. The synced-folder rules (conflict copies, phantom changes, never
  `git stash`) are in economicspace's
  [CLAUDE.md](https://github.com/loggger101/economicspace/blob/main/CLAUDE.md#environment)
  and hold here too; `.githooks/` is opt-in, `git config core.hooksPath .githooks`.

## The package and who runs it

- **economicspace's `modules.calc` IS this module**, by `sys.modules`: a name
  set on one is set on the other, and `master.CALC_CONFIG` is `calc.CONFIG`.
  Harnesses there and in the sister repositories set private names (the
  `_NATIVE_*` switches), so never turn that into a copy.
- **A switch lives in calc, and what left calc is handed its value.** A name
  imported from `loading.py`, `checking.py` or `writing.py` is a second name for
  one object: setting it on calc does not reach the code over there. So
  `writing.py` takes the engine as an argument, calc reads `_ES_CORE`,
  `_NATIVE_FRAME_BUILD` and `_NATIVE_CSV` at each call, and `_WARNINGS` is
  cleared, never replaced (`tests/test_run_files.py`).
- `tests/test_consumer_contract.py` lists every name economicspace, spacesheet
  and spaceruns read. Removing or renaming one is a breaking release: change
  the reader first.
- `spacemission/_runtime.py` holds what must happen before the model's own
  code: UTF-8, the spawned worker's silence, the default folder, and what an
  application tells the model
  (`register()`: its Stage 1 to 3 modules, for `stamp_check`, and its commit,
  for the result's manifest). Run from here, nothing registers, and both
  answer "nothing to compare with".
- **Nothing here installs a package.** pip does, or economicspace's own guard.
- `spacemission/__init__.py` imports no model, because a worker imports
  `spacemission.calc` alone. numpy and pandas are all that loads
  (`tests/test_runtime.py`): the tables carry everything else a run needs, so
  no release of spacecost or spacevalue can stop one.
- The environment variables kept their names (`ECONOMICSPACE_RUST`,
  `ECONOMICSPACE_CATALOG_CACHE`, `ASTEROID_PIPELINE_*`): scripts and scheduled
  jobs set them.

## Releases and stamps

Current: calc `1.52.0`, spacemission `0.7.0`, es_core `1.1.0` (checked by `check_docs.py`).

- **Changing any number a run produces means bumping `pipeline_version`.**
  Bumping it does not mean a number moved. Comments, docstrings and console
  text are not output: no stamp.
- `spacemission.__version__` moves with every release here, stamp or not, and
  has a `CHANGELOG.md` entry; the entry carries the measurement that argues the
  release, the config fields and output columns it adds, and the stamp. That
  schema half is what says whether an archived CSV can answer a question.
- **A release is three steps**: merge here, push the tag `vX.Y.Z`, repin in
  economicspace, which releases a master version of its own for it. Nothing is
  built. `release.yml` makes the GitHub release once `tests.yml` and `rust.yml`
  have passed on that commit and the engine it names is published.
- **A change to the Rust is a release of the engine too, and it goes first.** In
  the same pull request: raise `version` in `rust/es_core/Cargo.toml`, run
  `py rust/es_core/source_id.py --write`, and write its
  [CHANGELOG](rust/es_core/CHANGELOG.md) entry and README's file names. Once
  merged, push the tag `engine-X.Y.Z`: `rust.yml` builds it for each system, tests
  those files and publishes them. When they are there, push `vX.Y.Z`; the repin
  then also names the new files and their checksums.
- A failed run publishes nothing: fix it and release the next number. Never move a
  tag.
- **What says which Rust a build is from is its fingerprint** (`es_core.SOURCE`,
  held to `ES_CORE_SOURCE` by `_runtime.another_build`), never its version or its
  commit: a build by hand has whatever version the file said, and most commits
  leave the Rust alone. A comment edited there counts, so it waits for the next
  real change.
- Measured runtimes are economicspace's (`run_times.py`, held to the log of the
  run that took them by its check 9). Nothing here prints one.

## The Rust engine

Stage 4's search runs from Rust by default wherever es_core is installed, and
must stay **bit-identical** to the Python (`ECONOMICSPACE_RUST=0` forces Python,
`=1` requires Rust). A change to any ported part is ported in the same release,
never routed around, and re-runs `rust/es_core/gate/`. A harness that means
Python sets `=0`, since unset means Rust.

## Defaults that moved: reproducing an older number

A configure-nothing run today is not what any 2026-09 table measured. Each
flag below is bit-identical to the release before it when set to the old
value, and no combination reproduces a 2026-09 cell on today's **inputs**
(catalog, Stage 2 prices and spacecost tables all moved too; the frozen sets
are under `frozen/` in spacesheet).

| release | field | now | old |
|---|---|---|---|
| calc 1.17.0 | `use_beneficiation`, `optimise_programme_scale` | True | False |
| calc 1.20.0 | `charge_insurance` | False | True |
| calc 1.21.0 | `market_model` | `capacity_cap` | `elasticity` |
| calc 1.22.0 | `sell_surplus_at_discount` | True | False |
| calc 1.22.0 | `model_reliability`, `model_learning_curve`, `apply_wacc_compounding` | False | True |
| calc 1.23.0 | `max_mining_fraction` | 1.0 | 0.05 |
| calc 1.24.0 / 1.25.0 / 1.26.0 | `model_mineral_phases`, `model_refinery`, `model_detailed_phases` | True | False |
| calc 1.27.0 / 1.28.0 | `repair_settled_overshoot`, `damp_sizing_loop` | True | False |
| calc 1.29.0 | `launch_capacity_rtol` | 1e-9 | 0.0 |
| calc 1.32.0 | `model_isru_processing` / `isru_processing_usd_per_kg` | True / 0.0 | False / 50.0 |
| calc 1.45.0 | sixteen General_Research method flags (versions.md master v1.73.0 lists them; `verify.RESET_FIELDS` holds them) | True | False |
| calc 1.50.0 | `search_ep_layout`, `finish_settle_repairs` | True | False |
| calc 1.51.0 | `concentration_narrowing_rounds` / `refine_every_fleet_size` | 4 / True | 0 / False |
| calc 1.52.0 | `size_ep_on_flown_load`, `search_rig_size`, `search_burn_time`, `search_load`, `surplus_price_curve`, `allow_development_hardware`, `land_on_rockets` | True | False |
| calc 1.52.0 | `model_full_makeup`, on tables that carry `comp_makeup` and `sold_as` | True | False |
| calc 1.52.0 | `vehicle_access` | `"on_sale"` | `"any"` |
| calc 1.52.0 | `max_launches_per_ship` / `reuse_ships` / `programme_launch_years` | 8 / True / 30.0 | 1 / False / 0.0 |

Traps in that table:
- `apply_wacc_compounding` off makes `model_programme_calendar` (still True)
  charge nothing; it is left True deliberately and the run banner says which
  state it is in.
- Turning `model_learning_curve` off makes a programme **worse** (it is a
  discount), and it is exactly inert at N = 1, so a single-mission headline
  cannot check it. The same is true of the duty-cycle and calendar terms.
- `model_reliability_growth` is True and inert; it only shapes reliability.
- `max_mining_fraction` is invisible on beneficiated cislunar cells; a
  reproduction that checks only those passes without it.
- Insurance is off for **scope** (correct and not asked), the tanker charge
  (`charge_tanker_flights` with `escape_direct_launch`) is gated off because it
  is **wrong** here. Never add either to MODEL.md's corrections list.
- An upfront cost line is worth about twice its face (contingency and the
  upfront WACC multiplier); an end-of-mission line its face.

## The model: load-bearing assumptions (do not "fix")

- **`delivery_destination` must be the one the prices are for.** `CONFIG`
  defaults to `earth_surface` while the tables on disk are usually `cislunar`,
  and `destination_check()` only warns. `stage4.py` and economicspace's
  `preflight()` refuse a mismatch (`ready.mismatch`); any other entry point
  must ask that too, or set the destination explicitly and look for
  `destination_mismatch` in the result's manifest. The
  prices **and** the routed market ceilings are per destination, and the wrong
  table raises nothing. How to read a row of it is in economicspace's
  CLAUDE.md, "Reading a Stage 2 row".
- **Cislunar is cheaper to reach than LEO** (an NRHO capture only binds the
  orbit, at low perigee: `_cislunar_capture_dv_km_s`). **Mars is its own
  heliocentric transfer**, not a scaled Earth return. Airless destinations
  ignore `use_aerocapture_return`; elsewhere aerocapture and propulsive capture
  are both priced per asteroid.
- **Surface delivery is chained per stage** (`_DELIVERY_LEGS`, from spacecost);
  never lump it into one burn. Surface prices are marginal-transport lower
  bounds that include building the expended stages; surfaces rising while
  orbits fell under spacecost v0.4.0 is correct.
- **spacecost's `TUG_ISP_S` is 465 s while the hydrolox row says 452**, and the
  GEO deorbit burn is 1,490 m/s against a row of 1,488: both are asserted at
  import rather than derived, because deriving them moves published prices.
  That is a release with a re-measurement, never a tidy-up.
- **`cargo.py` is what a hold is worth** (phases, refinery, market ceilings, the
  payload knapsack), in Python and, for the knapsack, in
  `rust/es_core/src/cargo.rs`. A change that moves one float, re-associating an
  expression included, is a calc release: `tests/test_cargo_golden.py` replays
  recorded calls for the last bit, and is re-recorded only with such a release,
  never to pass. A refinement moves a number only where a **source** moves it.
- **Cargo rules not to "fix":** the payload mix is a fractional knapsack
  (`optimal_payload_mix`, greedy by $/kg, provably optimal); a mineral is
  worth the better of its price and its yields (`_phase_value`), in the phase
  walk only; inseparable phases sell as one product (`_INSEPARABLE`), and a
  phase is split only where a process separates it; the composition residual
  is valued at a bulk-silicate floor; ISRU water is the water phase, not the
  ice fraction. `caps=None` must stay bit-identical to the unbounded walk (the
  sizing path calls it so); `caps` is keyed by market (`phase_market_key`) and
  consumed as spent.
- **The mission architecture is searched per asteroid** (vehicle, propellant,
  return mode, ISRU, rendezvous apsis, concentration ratio, power source, rig size).
  Add a new choice to the search, never as a catalog-wide `CalcConfig` global,
  then check never-worse. The apsis is searched (a rule cost 18.5 km/s where
  perihelion needs 12.1); the rig's size is searched outside the combo loop, one
  whole search a size from the best key in hand, so every bound is still proved
  at one rig (`_search_rigs`); the concentration ratio is searched and the search
  always includes **not concentrating** (`beneficiate=False`, which is not
  ratio 1.0).
- **Never-worse**: beneficiated <= raw and searched <= N = 1 at one rig, and a
  searched rig <= the one size, row by row, max
  exactly 1.0 where it declines. A widened search making the reported answer
  worse means it optimises something other than what it reports
  (`verify.py` check 5). `selection_key` is lexicographic: profit if any
  candidate is profitable, else cost/revenue.
- **The plant feeds back into the rocket equation** (payload -> feed -> power
  -> mass -> payload), solved by fixed-point iteration in `evaluate_combo`.
  Solar falls 1/r^2; past 3.46 AU an RTG can win, capped by Pu-238 supply
  (`rtg_max_power_w`). Never price the EP array off the RTG row.
- **Tank mass scales with volume** (`tank_kg_per_L` per storage class);
  `t(R - 1) >= 1` means the tank cannot close and the candidate is infeasible.
- **Delta-v is per asteroid.** If `max_payload_kg`, `vehicle` or `propellant`
  collapse to one value across a catalog, `use_per_asteroid_dv` is off or the
  elements are not reaching Stage 4. EP needs `dv_penalty_factor`.
- **Extraction is rate-limited** by `max_mining_duration_yr`; the haul is
  derived from whichever cap binds and is **not searched**, so a binding cap
  sizes the mission (sweep it and look for the plateau).
- **`trips` is a property of the mission, not the body** (it depends on the
  stay, which depends on the ratio): never cache it per body.
- **M-types are not bare metal cores** (Psyche ~3.8-3.9 g/cm^3); do not
  restore 0.80/5.30.
- **Composition fractions sum to strictly under 1** in every real class; the
  residual is valued at a bulk-silicate floor. Check the property, never type
  the interval (it has been wrong at birth and stale since).
- **A raw refinery is dearer per kg than Stage 2's deduction** (its plant works
  a 0.25-year stay, not a fifteen-year life), so the refinery helps
  concentrating missions and hurts raw ones. Not a defect.
- **ISRU water is the water phase**, not the ice fraction
  (`_row_water_fraction`); CO2 and ammonia are not hydrolox. An ISRU
  mission's electric stage burns the return fuel too, and is sized on it since
  calc 1.52.0 (`size_ep_on_flown_load`); before, on a placeholder load with none.
- **A default run produces zero viable missions.** That is the answer, not a
  regression.

## Reading a result without fooling yourself

| quantity | it is | it is NOT |
|---|---|---|
| the objective | `total_cost_usd / gross_value_usd` | a column (there is no `cost_revenue_ratio`) |
| a cell's winner | the row minimising it | `df.iloc[0]` (the frame is sorted by `profit_usd`) |
| `r` in never-worse | lower setting over higher, e.g. benef / raw | the reciprocal |
| "median improvement" | `median(1 - r)` | `median(1/r - 1)` (1.7x larger) |

- **Quote a population median before claiming the model changed.** Winners
  move far more than populations, and an unchanged winner is not an unchanged
  cell (one release moved 1.14% of rows with the winner the same float).
- **Ask what a sample could have detected.** A clean 65-row sample cannot see a
  1% population shift; a hash says `MATCH` without saying how many rows backed
  it.
- **THE SAMPLING RULE: a sample predicts full-catalog runtime, a ratio between
  two settings, or memory to no better than a factor of ~5, in either
  direction.** Budget from a measured full run of the same cell. Never compound
  per-release ratios; a contiguous slice is worse than a stride sample; timing
  two builds in separate sessions measures the session (interleave them in one
  process). A wall clock, ratio or count is true only of the release and
  catalog it names.
- **A diagnostic inherits the shape of the term it watched.** When a term
  changes, check the diagnostics still **vary**: `saturation_multiplier` is
  identically 1.0 under `capacity_cap`, `unsold_payload_kg` reads 0 since calc
  1.22.0 (the mass is in `surplus_payload_kg`). A column built by subtraction
  needs a floor (milligram), not `> 0`.
- **Survivor-property columns undercount a constraint**: a ceiling can change
  the winner while no winning row is bound.
- **Tightening a constraint can improve a searched row** because the fleet
  ladder is coarse-then-refine, not exhaustive: since calc 1.51.0 it prices
  every size in the best rung's bracket and none outside it. Settle it with a
  fixed-programme comparison (revenue is monotone there) before calling a
  defect.
- **A finer inner search can worsen a row**: a better fleet at one ratio moves
  the centre the next search closes in on. Count the worse rows of a search
  change, and trace them, before calling it an improvement.
- **`earth_surface` searched cells sit at `max_fleet_ships` on every row**: they
  are the ladder's top rung, not optima.
- **A count is not a test of a gate.** "Zero survive" is a population fact;
  test whether one wins. An unreachable branch is not a verified branch.
- **A share measured under a defect is the defect's share.** Re-measure the
  population at the current release before sizing a change by it.
- **When every mass in a cascade is off by the same fraction**, look for what
  set the payload, not the biggest term downstream. Masses agreeing to 1e-5
  under fifty differing columns means the search landed elsewhere (usually a
  dial read from the live config), not broken arithmetic.
- **When a candidate disappears, name the guard that refused it** (trace which
  `return None` fired under `sys.settrace`) before naming the term that moved
  it. Adding mass or Delta-v never makes a mission fit.

## Comparing two runs, and what counts as evidence

Comparing two runs (`samebytes.frames` does all of this and `verify.py` calls
it; use it rather than writing a new harness, and read verify.py's header list
of past harness bugs first):
- Print a hash **and** a column diff. When they disagree the hash is right and
  the comparator is broken; "every cell differs at once" is the tell.
- Strip **both** provenance columns, `pipeline_version` and `catalog_date`
  (midnight falls mid-run on long cells).
- In comparisons only, `read_csv(float_precision="round_trip")`. **Never** in
  Stage 4's loader, where it would move every number.
- Compare by position (frames come back sorted by the objective), treat `""`
  and NaN as equal, test text columns with `dtype.kind in "OU"` (pandas 3 reads
  them as `str`, not `object`).
- When a release adds a column, hash the **shared** column set and name it
  (`samebytes.frames.shared_hash`; check 1 prints it when the columns differ).
- Set `delivery_destination` explicitly; a row's rig is its `mining_rig_kg`, and
  `mining_hardware_kg` where it has no such column; join never-worse pairs at a **matched** row cap.
- A config field that cells can differ on joins `run_cell`'s explicit resets,
  or every later cell inherits the previous one's value.
- `verify.py` builds cells into `.verify/scratch/` (`output_dir`);
  `input_dir` is untouched. `build_profitability_catalog` writes its CSV as a
  side effect, so any harness that calls it must redirect `output_dir` or it
  replaces the live catalog.

What counts as evidence:
- **Releases are argued from bit-identity.** A refactor that reorders float
  operations changes the proof even when it changes nothing visible; these
  were measured and refused for that reason: sorting the phase table at
  source, rearranging `bracket > 0`, `pd.read_csv(engine="pyarrow")`, a faster
  CSV writer. A change that only **evicts** (bounding a pure-function memo) is
  free. `y * 365.25 * 24.0` is not `y * 8766.0`; keep the model's association.
- **A check that cannot run never says it passed**, and a skip that fires on
  every run is a check that does not exist. Ask how often it fires.
- **Feed a new check a wrong answer before trusting its clean line.** Plant the
  failing case; for a register, also plant a value-neutral literal, the one
  case older guards cannot see.
- **A check is only a check on what it reads.** Ask what the largest thing is
  that it could be mistaken for covering, and read whole tables, not one row.
- Never put `date.today()` on one side of a comparison and a literal on the
  other.
- Validate every anchor of a patch before editing, then edit, then write.

## The worksheet

[spacesheet](https://github.com/loggger101/spacesheet) re-derives one mission
from the equations and holds it to the row this model wrote. **Before merging a
model change**, run its `py verification_sheet.py --check` against an
economicspace checkout with this branch installed, on a row the branch wrote.
That checkout installs the engine it pins by itself: empty its
`requirements-rust.txt` first, or a branch that changed the Rust loses its own
build to the published one.
If an equation changed, its change is ready first and merges just after; a
clean run that exits 3 means only that its `DERIVES_CALC` is to be raised. The
names it reads are in `tests/test_consumer_contract.py`: rename or drop one
there first. `rust.yml` runs the check on Linux.

## Code traps a reader will re-introduce

- `_combo_can_close` and `max_return_payload_kg` are one algebra in two
  places; change one, re-run the pruned-vs-unpruned diff (`verify.py` check 2).
  The pre-filter's second stage runs at pass 1's `structure_frac`; with
  `damp_sizing_loop` on it sizes the EP stage off the **floor** (full-vehicle
  outbound load plus the empty return vehicle, less 1%), except under ISRU.
  Pass 1 and that stage are `_pass1_cascade` and `_ep_stage_floor`, which the
  combo bound reads too; a change there is a change to both pruners. Under
  `size_ep_on_flown_load` the stage is `_flown_stage_floor`'s for both, and its
  proof is the refusal of a burn past `_BURN_RTOL`: change one, re-prove the
  other. Claiming no stage there made a run with a searched rig 7 to 15 times
  as long.
- **A cost the model stops charging makes the engine's `reach.rs` wrong, and
  nothing in Python shows it**: that test has no twin here. After such a change
  build it with `--features audit_reach` and fly thousands of asteroids at every
  destination (`checks/reach_destinations.py`): a test wrong on one in 1,200
  passed 150 at each.
- **The engine takes it that a longer window never earns less for the same load**
  (`flat.rs`, `rising`), and skips sales by it. Another curve for what a hub pays past its
  yearly limit needs that proof again, or `rising` false for it.
- **One rig stands for them all in the question which designs can still win**
  (`_every_rig`; A RANGE OF RIGS in `reach.rs`): as light as the lightest, as fast as the
  heaviest. A cost or a limit that a bigger rig makes better has to be given to that one
  too, or `ask` in `_search_settings` turned off, or designs are passed over in silence.
- **Two electric units are split on `bare_ret_kg`, the return fuel less what the return
  unit takes for itself**, which looks like a slip and is the least they can weigh
  (`_ep_units_kg` has the proof). `_flown_stage_floor` is the same least, so a split that
  weighs more is also slower: the closer test stops ruling missions out.
- **Two missions compared before their loads are searched need a margin**
  (`_HOLD_WITHIN`, `_SUPPLY_WITHIN`): the load search helps a bigger hold or a reactor
  ship more. A change that helps only one side shows up as a few asteroids getting worse.
- A pre-filter proven against the loop is not proven against the problem: the
  prune and the loop can be wrong together and check 2 cannot see it.
- A damped loop must converge; an undamped one may fly its last pass. At step
  1.0 it assigns, never blends. A strict `>` on a quantity solved to sit on the
  constraint needs `launch_capacity_rtol`.
- Adding candidates to a coarse-then-refine search can make rows worse: refine
  around the best unrepaired rung too.
- `want_phase` is a short circuit inside the one walk; `totals_only` is an
  early return with `total_cost` final before it; the prologue tuple's order is
  load-bearing; `hardware_cost`, `spacecraft_book_value` and `upfront_lines`
  stay summed term by term.
- A cached `None` needs a sentinel; NaN and None normalise to one key; use
  `factorize`, not `unique` plus a dict; give each expanded row its own list;
  memo on config **values**, never `id(config)`; never memoise a warning path.
- `maxsize=None` is safe only when you can name the key space's ceiling;
  otherwise bound it.
- **The search compares candidate KEYS** (`_cand_key`, calc 1.49.1) and evaluates
  only the winner in full. A chooser that reads another field of a candidate
  must add it to `_CAND_KEY_FIELDS` and the key, or it reads a default off
  every key; `_check_winner` sees winners only.
- **`sum()` over floats is compensated** (CPython 3.12+, Neumaier); a Rust
  port of a Python `sum` uses `evaluator::py_sum`, never a plain loop.
- **The ladder's fleet refinement reads the UNFILTERED fleet ladder**
  (`_programme_ladder_cached`'s, built before the body-resource budget
  drops rungs); calc passes it to Rust (`fleet_ladder`, calc 1.49.3) rather
  than letting Rust derive it from the rungs it was given.
- **A search candidate Rust evaluates whole runs none of calc's Python**
  (calc 1.49.4, `es_core.M3fHandle`): a harness wrapping
  `_evaluate_combo_at_ratio` or anything under it sees only hand-backs.
  check 8 reads `_ES_FRAME_HOOK`; `calc._NATIVE_FRAME = False` or
  `ECONOMICSPACE_RUST=0` restores the Python path.
- **es_core parses each combo once a run** (calc 1.49.15, `_m3f_combo_static`):
  an entry of `_m3f_combo_dicts` that a body can change goes in the per-body
  half, or every body after the first reads the first one's.
- **A native winner is evaluated from its last repair** (calc 1.49.16, `_link`):
  a new argument a repair passes itself, or a field a frame writes on a repaired
  answer, joins `_link` in the evaluator and in calc, or the row loses it.
- **A body's handle is derived from the run's** (calc 1.49.17, `_native_body`):
  an entry of `_m3f_body_dicts` read off the body joins `with_body` too, and a
  Delta-v leg or constant joins `src/dv.rs`. `body_ab.py` and `dv_ab.py` see a
  wrong field that no winner feels; `loop_ab.py` does not.
- **Stage 4's CSV is written by `es_core.write_csv`** (calc 1.49.9), byte-identical
  to `to_csv(index=False, lineterminator="\r\n")`. A dtype or an object cell
  `writing._native_csv_columns` cannot name hands the whole frame to pandas; teaching
  it a new one needs `rust/es_core/csv_ab.py` on frames that carry it, under
  both pandas 2 and 3 (pandas 3 builds text columns as `str`).
- **Stage 4's result frame is built by `es_core.records_columns`** (calc 1.49.11):
  exact-float, bool and int64 columns natively, every other column through
  pandas' own `convert_object_array`, assembled by `arrays_to_mgr`, so the
  frame is `pd.DataFrame(results)`'s. Rows whose keys differ fall back to
  pandas; a change to `writing.records_frame` or a pandas upgrade re-runs
  `rust/es_core/records_ab.py` under both pandas versions.
- **A split catalog is told by its columns** (`ready.split`), never by a setting,
  and is joined once, in `loading._load_asteroids`. Nothing else may read a `comp_*`
  column from the file: read the frame, or go through `with_composition`, which
  refuses another build's table and a class it lacks. A composition column the
  model starts to read goes on `ready.READS` like any other.
- **`ECONOMICSPACE_CATALOG_CACHE`** (calc 1.49.10, off unless set) hands Stage 4
  a pickle of the parsed catalog, trusted only while the CSV's and the
  pickle's sha256 match under the same pandas, numpy and Python. Never a
  synced or shared folder (it is unpickled); a change to `_read_catalog_csv`
  re-runs `checks/catalog_cache_check.py` under both pandas versions. It is
  keyed by the catalog's path, so each new input folder writes another copy.
- **A last repair stands in only for a refusal** (calc 1.50.0): an optional
  repair is solved without it from the top (`_may_finish`), and a refinement
  centre skips a rescued rung (`_exact`). Discarding a rescued answer on the
  way out is too late: it has already beaten the ordinary one inside. A held layout is not a bound on the pass-by-pass one, so all
  three solves stay where one candidate is solved alone. The ratio's search goes by
  layout instead since calc 1.52.0, one stage and then two units (`_layouts_searched`,
  `search_each` in `frame.rs`): a change to either is made in both, and a third place
  that solves a layout's candidates is a second answer to which one flies.
- **A capped rung the Rust ladder sells never enters `cap_by_programme`**
  (calc 1.49.2): calc seeds the winner's entry from the ladder's answer, so
  a change to how `_price_programme` builds that entry changes both.
- `AsteroidContext` holds only what does not vary with the candidate.
  Non-electric candidates skip the stage-2 solver.
- **Market ceilings never reach the sizing path**: `_cargo_water_kg` calls
  `optimal_payload_mix` inside the power solve with `caps=None`, which must stay
  bit-identical to the unbounded walk. `caps` is keyed by **market**
  (`phase_market_key`) and consumed as spent; pass a dict you own. The tiered
  walk assumes the full-price tier comes first, so `surplus_price_fraction` is
  clamped twice and refused above 1.0 by `market_config_check`; the tier ledger
  is written before the `take <= 0` skip.
- `DELIVERY_ARCHITECTURES` answers per-destination questions
  (`window_phasing_au`, asserted total). Never write a conditional that names
  one destination; ask the table.
- `destination_check`, `stamp_check` and `schema_check` are diagnostics: they
  name the stale file and the behaviour it reverts. Do not weaken them into
  generic warnings. Read Stage 4's loader row counts after a Stage 3 change.
- **A warning is said through `_warn(code, ...)`**, which prints it and keeps it
  for the result's manifest; `tests/test_warnings.py` finds one that is only
  printed. The manifest is written after the last of them.
- **A column the model starts to read goes in `ready.READS`**, or an older
  table without it moves the answer in silence. `tests/test_ready.py` holds the
  list to the source against `tests/table_columns.json`, and `verify.py` holds
  that file to the tables.
- **A column a destination's prices never have goes in `ready.LEAVES_OUT`**, or
  every run there is called stale and spaceruns archives none of them.

## Correctness invariants

- Never build a merge key by stringifying a float column (`"3.0"` joins
  nothing); go through `Int64`. Read `designation` with `dtype={"designation":
  str}`; `.astype(str)` afterwards gives `"69260.0"`. Bugs whose dtype is
  inferred from the data pass on small slices and fail at scale.
- `str.contains(..., regex=False)` in every lookup.
- Never `.astype(bool)` on a column a row could leave blank (it reads `"False"`
  and NaN as True); use `_truthy(series, default=...)` or `.ne(True)`.
- TPS mass is inside the rocket-equation cascade; the return-capsule volume cap
  binds; propellant made on site is never billed at the propellant table's
  price (it pays processing energy and a plant on the rig since calc 1.32.0).
- `hardware_total_kg == mining_rig_kg + power_system_kg +
  ep_system_kg + refinery_kg + isru_plant_kg` (`verify.py` check 4). A mass
  with no price, or a price with no mass, is defect class 1: look there first.
- A reference row must describe one physical article (argon once had a
  liquid's density and a gas's zero boil-off).
- A floor applied before an add-back is not a floor on the sum.

## Adding a destination

economicspace's CLAUDE.md has the whole list, repository by repository; the part
here is a `DELIVERY_ARCHITECTURES` row (with `window_phasing_au`), the return
legs in the per-asteroid Delta-v table, the capture Delta-v, and the column in
MODEL.md's "What it costs to get there". `checks/bound_destinations.py` then runs at the
new one.

## Settings, documents and printed text

- The config is a dataclass instantiated once; edit the field default, never
  the instance. **A field's comment is its help in economicspace's dashboard**:
  the block directly above it (stopping at a blank line, banner or bare rule)
  plus a one-line trailing comment. A block explains only the field under it,
  and `check_docs.py` fails on a field with none.
- **When a number changes, grep for the superseded claim**, not only the
  digits, in the documents and in comments, `--help` text and banners.
- **Printed strings are ASCII** (Windows cp1252 stdout crashes on anything
  else, box drawing included). Comments, docstrings and data strings keep their
  characters.
- `lineterminator="\r\n"` is pinned in every CSV writer and in `verify.py`
  because every recorded hash is a hash of CRLF; never "clean it up".
  Bit-identity across hosts is not promised: `platform_check.py` says whether
  hashes are comparable.
- **A check that finds a document wrong is fixed by a checker or a deletion**,
  not by a correction. Name a list; do not state its length unless a check
  holds the count.

## Measured and declined

Count the calls before optimising the callee, price the per-call cost rather
than the redundancy factor, and re-measure the remainder after taking the
cheap items; the ranking changes. Each of these looks like a win and is closed:

| item | verdict |
|---|---|
| inlining `builtins.max`, `integrity_check`'s second factorize, a `viability_only` path in `max_return_payload_kg`, the prologue hoist | each under ~2% of a run |
| Parquet instead of CSV | real (19.7 s to 2.1 s) and not taken: it changes Module 1's output contract |
| quarter ceilings (`Qm/4`) | declined: calibrating a cost model to a desired output. A capacity and a curve's scale parameter are different meanings of one float |
| `nickel-iron`'s missing market ceiling | declined until `earth_surface` is re-run |
| ISRU methalox (Sabatier, carbon route) | declined: bound by the rig cap; carbon gasification has no source |
| a GPU port | the RTX 2080 Ti is 7.6x slower than the CPU at fp64 `exp`; fp32 breaks bit-identity |
| an exhaustive fleet ladder | declined; calc 1.51.0 prices the best rung's whole bracket, which was the best of all 64 sizes on 99.5% of 6,881 bodies or more, for about a fifth of the rungs |
| a finer first sweep (`concentration_search_steps` 25) | gains less than calc 1.51.0's four rounds of narrowing, for five times the extra time or more |
| memoising `_hold_refining` | bit-identical, and no wall-clock gain: its repeated calls are the cheap early returns |
| sorting combos by their bound | makes ties depend on the order; the highest bound alone goes first instead (calc 1.49.12) and gets most of what an order could |
| remembering candidates already evaluated | 47 of 1.8 million repeat one |
| remembering `programme_options` and the fleet ladder per (trips, dials) in es_core | bit-identical, and no wall-clock gain on a 4,000-row searched sample; a native profile charged them about 5%, which identical-code folding misattributes |
| refusing a search that finds nothing before its candidates run | its candidates are refused for not converging near a fixed point a few kilograms above zero, not for being infeasible, so no certificate predicts the refusal |
| pre-sizing es_core's and spacevalue's per-candidate Vecs, and the phase view on the stack (M13) | bit-identical, and no wall-clock gain on a 4,000-row searched sample in ABBA order; AB order credited the second build with the session's warm-up |
| what a perfect guess would still save calc 1.52.0 (measured as if known, 2026-12-30) | each body's best rig size searched first: 0.5% to 2%, 6% at `lunar_surface`, 9% at `earth_surface`; each search begun at its best ratio: 8% to 10%. No rule comes near either |
| a sharper question in `reach.rs`, or skipping ratios by the ore grade alone | 6% and 10%, for a proof each |
| es_core built for x86-64-v3 | bit-identical; 0% to 4% on the plain build. On one tuned to a recorded run it is 4% slower, at seven destinations of eight |
| asking which designs can win once more, of only the rigs a step from the best | costs what it saves: those rigs are where the designs left are close |
| the yearly limit of a hub, line by line in `reach.rs` | closes almost none of the gap between what it asks and what is flown: 0.780 to 0.788 of it. What stops a long programme is that the rock runs out, which it knows now |
| flying the usual rig before the configured one | about 5%, and other answers for a few asteroids |
| one electric stage or two units picked before the solve, by what each weighs at the load | 22% faster, and 309 missions of 4,678 worse, by up to four times, with 70 lost |
| the load search held to the layout that won | 1% to 2%, within the noise |
| keeping each setting's grid of combos longer | it is rebuilt about 260 times a process and not once a search: a second in all |

**Branch-and-bound over combos is in** (calc 1.41.0, `_combo_key_bound`,
`prune_dominated_combos`). It is exact only while the bound is admissible, and
that is a proof, term by term, in its docstring; never approximate a term. An
output hash cannot certify it (a floor 1.6x too high left a sample's hash
unchanged), so `verify.py` check 8 asserts it on every solve and every rung and
must catch a planted floor. A change to a cost line, pass 1's inputs or the
knapsack re-proves the term it touches; the proof covers WACC off only. The
highest-bound combo is searched first (the seed, calc 1.49.12): before its
place a slot is skipped only on `seed_key > bound`, strict, or a tie's winner
moves. `_payload_bound` (calc 1.49.14) prices the cost at the payload flown and
rests on the settled launch check, never on the loop converging. **A bound right
at cislunar can be wrong elsewhere**: after any change to one, run
`checks/bound_destinations.py`, since `verify.py` sees one destination.

**So is branch-and-bound over programme rungs** (calc 1.42.0,
`_rung_gross_ceiling`, `prune_dominated_rungs`): the rung's cost exact, its
capped sale at a ceiling, the ladder's best rung as the incumbent. The ceiling
is the uncapped load's POSITIVE-price value, not `gross_base`: the knapsack
fills through negative prices and a raw hold's `gross_base` prices the residual
differently, and either can put a capped sale above it. Check 8 audits every
capped sale; a change to the knapsack, `_capped_sale_value` or the capacity
branch re-proves it.
