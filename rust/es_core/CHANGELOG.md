# Changelog of es_core

The releases of the Rust engine, each under a tag `engine-X.Y.Z` with one file for
each kind of computer and their `SHA256SUMS`. The model that uses it has
[its own](../../CHANGELOG.md), and names the engine it wants by version and by the
fingerprint of its source (`spacemission.ES_CORE_VERSION`, `ES_CORE_SOURCE`).

An engine never moves a number on its own: it gives the bits calc.py's Python gives,
and `gate/` holds it to them. So an entry here says what the Rust does, and the
measurement of a changed model is in the model's changelog.

## 1.1.0 - 2027-01-01

For spacemission 0.7.0.

- `LoopGrid.run` takes `start_key`, the best key already in hand, and answers only
  with a better mission. The rig-size search runs the loop once a size. Without it
  the loop is as it was.
- `planted_start_defect`, the gate's fault in it.
- With `size_ep_on_flown_load`, the sizing loop solves for the electric stage that
  pushes itself where the load does not fill the rocket, and the burn time of two
  stages is the sum of their two burns. A loop that backed off and is still closing in
  when its passes run out doubles its step and gets as many again. A mission whose stage
  burns more than 1% past its time is refused, and the pre-filter and the combo bound
  read the least stage that follows from it (`prefilter::flown_stage_floor`). Without
  the switch nothing differs.
- `Prefilter` takes `separate_ep_units` and `carry_ep_home` with the settings it had.
- A `surplus_price_fraction` below zero is minus a demand elasticity: the price then goes
  on falling past a ceiling (`cargo::surplus_ceilings`). Above zero nothing differs.
- `mission_cost_prologue` takes `landing` and `m_payload`: a landing stage inside the return
  vehicle's mass, at a price of its own (`cost::landing_discount`). `None` is as before.
- A ship may go up in several launches. The combo takes `launches`, the cost step also
  `freight`, `k_ret`, `r_ret`, `p_ship_back` and the three `ship_*` settings, for a ship
  that flies again from a depot, and the ladder `launch_slots`, for rigs that follow one
  another. One launch, no freight and no slots is as before.
- A hold may come up in pieces. The combo takes `hold_piece_m3`, `hold_most` and
  `hold_over`: what a piece takes, how many there may be, and how many another combo
  already answers for. Each piece is a launch, and has to arrive. One piece and nothing
  over is as before.
- `planted_hold_defect`, the gate's fault in it.
- The hold's refining answers the kilograms the plant works on and the water in the cargo
  besides its energy, which is what lets rock go through it.
- `gate/`'s adapters read all of it from calc's own values.
- Faster, with the same answers:
  - `flat.rs`: with no learning curve, no interest and no reliability a rung of the
    programme ladder costs a constant and two divisions, so the constant is worked out once
    for every fleet that shares it. The general code answers for everything else.
  - `repeats.rs`: a solve is not made again where nothing in it read the one input that
    changed, the engines' layout or the ratio asked for.
  - `reach.rs`: once a mission is in hand, each combo the bound leaves open is asked again
    whether any mission it can fly is better, one stretch of digging at a time. A no is
    never searched. Inside a search each ratio is asked the same, and one that can neither
    be the best nor say where to look next is not priced (`frame::Solver::settled`).
  - Only the cheap half of a combo's bound is worked out for every combo, and the rest
    where the closer test says yes. The bound itself is what it was, and calc's Python
    twin of it is held to the same bits.
  - The combos wait in a heap and not in a sorted list, since few are ever reached.
  - A candidate's steps hand on structs of numbers (`numbers!`) and not lists of names and
    values, and names are borrowed. `every_input_is_filled_once` holds the structs to the
    loop's inputs.
  - A rung of the ladder is not sold where a sale already made over a longer window, which
    never earns less, could not win either (`Book::at_most`, whose comment has the proof).
    It settles four sales in five. `flat_ladder_is_the_ladder` fails if it settles one that
    wins, or almost none.
  - Where a repeated solve already knows that one electric unit flies both ways, the two
    separate ones are not worked out; the lightest thing in a load is found once a body, the
    ships of a line of launches are counted and not walked, and names are compared by where
    they are kept first.
  - `LoopGrid.run(slow=...)` asks which combos can beat a key at any rig of a range and burn
    time, and searches nothing; `run(only=...)` looks at those alone (`Left`). calc asks once
    a hold and power supply, and again of what is left when the key is a tenth better.
  - The loop works out the second half of a combo's bound only where the closer test has no
    answer. It ruled out next to nothing more, and the better first guess it gave saved less
    than it cost.
  - `search_each` searches the ratio for one electric stage and for two units apart, as
    calc does, and `Reach` prices only the layout a candidate holds. So one question
    leaves out the whole search for the other. Asking it at each ratio instead cost as
    much as the solve it saved.
  - The closer test knows that the rock runs out: a programme digs no more than the body
    has (`body_kg`), so a long one of big loads has fewer missions to spread what it pays
    once over. Worth 4% to 5% at `lunar_surface` and `earth_surface`, and little elsewhere.
  - `audit_reach` also stops at a winner that was ruled out by the key a search starts from.
    One that went first was flown and said nothing. `planted_range_defect` is the gate's
    fault for the range.
  - A repair that no ratio changes is worked out once a search, and `M3fHandle.on_rig` gives
    a body's handle for another rig without reading the body again.
- **Two electric units are solved outright** (`stage_on_flown_load`), at the split that weighs
  least with the return unit's own ride counted. It was a secant over the split, of up to
  30 solves, for a pair that weighed more. Changes results, as calc's does.
- `Won.loads`, calc's search over the load a mission carries, in one call.
- `audit_reach`, a build that searches what `reach.rs` rules out as well and stops the run
  if any of it wins, and `planted_reach_defect`, the gate's fault in it. `reach.rs` has no
  twin in Python: this is what holds it, flown by `checks/reach_destinations.py`, which asks
  `es_core.AUDIT_REACH` whether it was built so.

## 1.0.0 - 2026-12-26

The first release of its own, for spacemission 0.6.0.

- `es_core.SOURCE`, the fingerprint of the source it was built from (`build.rs`).
- Nothing else differs from the engine released with spacemission 0.5.0.

The history before that is the model's: spacemission's changelog, and economicspace's
[versions.md](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md)
from master v1.77.0 on.
