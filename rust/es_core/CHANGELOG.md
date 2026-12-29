# Changelog of es_core

The releases of the Rust engine, each under a tag `engine-X.Y.Z` with one file for
each kind of computer and their `SHA256SUMS`. The model that uses it has
[its own](../../CHANGELOG.md), and names the engine it wants by version and by the
fingerprint of its source (`spacemission.ES_CORE_VERSION`, `ES_CORE_SOURCE`).

An engine never moves a number on its own: it gives the bits calc.py's Python gives,
and `gate/` holds it to them. So an entry here says what the Rust does, and the
measurement of a changed model is in the model's changelog.

## 1.1.0 - 2026-12-27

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
- A hold may come up in pieces. The combo takes `hold_piece_m3`, `hold_most`,
  `hold_entry_m3` and `hold_over`: what a piece takes, how many there may be, what it is
  behind a heat shield, and how many pieces another combo already answers for. Each piece
  is a launch, and has to arrive. One piece and nothing over is as before.
- `planted_hold_defect`, the gate's fault in it.
- The hold's refining answers the kilograms the plant works on and the water in the cargo
  besides its energy, which is what lets rock go through it.
- `gate/`'s adapters read all of it from calc's own values.

## 1.0.0 - 2026-12-26

The first release of its own, for spacemission 0.6.0.

- `es_core.SOURCE`, the fingerprint of the source it was built from (`build.rs`).
- Nothing else differs from the engine released with spacemission 0.5.0.

The history before that is the model's: spacemission's changelog, and economicspace's
[versions.md](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md)
from master v1.77.0 on.
