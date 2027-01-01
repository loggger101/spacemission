# -*- coding: utf-8 -*-
"""Every setting of the model, with its default and what it is for.

`calc.CONFIG` is the one instance a run reads, and `calc.CalcConfig` is this
class.  Edit a default here, or set the field on `calc.CONFIG` before a run.

A FIELD'S COMMENT IS ITS HELP TEXT.  economicspace's dashboard and spacesheet's
page read the comment block directly above a field, and a one-line comment after
it, out of this file; `check_docs.py` fails on a setting without one.  A block
explains only the field under it, and a history belongs in CHANGELOG.md.

A comment that names a constant or a function means `calc.py`'s, unless it says
otherwise.
"""

from dataclasses import dataclass
from typing import List, Optional

from . import _runtime


# ═════════════════════════════════════════════════════════════════════════════
# ║                                                                           ║
# ║   ★  USER SETTINGS, EDIT THESE TO TUNE THE PIPELINE  ★                  ║
# ║                                                                           ║
# ═════════════════════════════════════════════════════════════════════════════
@dataclass
class CalcConfig:
    """User-editable configuration for the profitability calculator."""

    # ─── INPUTS  (where Modules 1-3 wrote their catalogs) ────────────────────
    input_dir:                str = _runtime.DEFAULT_OUTPUT_DIR
    asteroid_catalog_file:    str = "asteroid_catalog.csv"
    # Read only beside a catalog that has `comp_class` and no composition of its
    # own: what each class is made of, once, where a whole catalog has it on
    # every row.  See ready.split.
    composition_file:         str = "catalog_composition.csv"
    mineral_catalog_file:     str = "mineral_value_catalog.csv"
    transportation_subdir:    str = "transportation"
    # Inside transportation_subdir:
    launch_vehicles_file:     str = "launch_vehicles.csv"
    propellants_file:         str = "propellants.csv"
    delta_v_segments_file:    str = "delta_v_segments.csv"
    operational_costs_file:   str = "operational_costs.csv"

    # ─── OUTPUT ──────────────────────────────────────────────────────────────
    output_dir:               str = _runtime.DEFAULT_OUTPUT_DIR
    output_filename:          str = "profitability_catalog.csv"

    # ─── MISSION HARDWARE (kg) ───────────────────────────────────────────────
    # `m_hardware`     - mining rig + comms + structure that stays at asteroid
    # `m_dry_return`   - return vehicle dry mass (TPS frame + chute + structure,
    #                    NOT the ablative TPS itself which scales with payload)
    # 2,000 kg is an engineering scenario with no published mass budget behind
    # it.  For scale, NASA's RASSOR 2.0 lunar excavator is 66 kg and digs at
    # least 2.7 t of regolith a day (Mueller et al., NTRS 20210011366), a
    # surface robot with no anchoring or mission systems (GR rc-370).
    # With `search_rig_size` on it is the size tried first.
    mining_hardware_kg:        float = 2_000
    # Give each asteroid the rig that makes its best mission, instead of the one
    # above for all of them.  A rig costs and digs in proportion to its mass, so
    # this is also the search over how many rigs a ship carries: two are one of
    # twice the size.  Every size is a search of its own, so a run takes several
    # times as long.  No asteroid gets worse.  Off flies the one size above.
    search_rig_size:           bool  = True
    # The smallest rig that search may pick.  A rig carries its communications and
    # its structure as well as the digger, and those do not shrink much, so this
    # is a judgement and it matters: ordinary asteroids want small rigs.
    rig_size_min_kg:           float = 500.0
    # The largest.  A ship with a hold in several pieces wants more of a rig: 16 tonnes
    # was too little for 56% of the leading missions to `cislunar`, and 32 is for 3%.
    # Nothing checks a rig's own volume against the rocket's fairing.
    rig_size_max_kg:           float = 32_000.0
    # Rounds that close in on the best size after the doublings and halvings.
    # Each halves the spacing, so two leave the sizes a fifth apart.
    rig_size_narrowing_rounds: int   = 2
    # Try loads smaller than the most the mission could carry home, together with
    # how hard to concentrate them.  It works from the best mission found, so it
    # is quick, and no asteroid gets worse.  Off flies the most it can carry.
    search_load:               bool  = True
    # How many times that search halves its steps; four end under 1%.
    load_search_rounds:        int   = 4

    # A FLOOR, not the whole return dry mass: `return_structure_frac_of_payload`
    # adds 15% of the haul on top of it.  Flat 500 kg gave 250:1
    # payload-to-structure against ~1.2:1 to 1.4:1 for Cygnus's cargo module
    # alone (GR rc-423), and nothing else bounded returned mass.  The floor is an
    # engineering scenario.  OSIRIS-REx, a whole sample-return spacecraft, was
    # ~880 kg dry (Bierhaus et al. 2018, Space Sci. Rev. 214:107): a different
    # scope, not a lower bound (GR rc-376).
    return_vehicle_dry_kg:     float = 500

    # ─── RETURN VEHICLE SCALES WITH ITS CARGO  (v1.10.0) ─────────────────────
    # `return_vehicle_dry_kg` was the WHOLE dry mass of the return vehicle, a
    # flat 500 kg however much it carried.  Since the payload is solved for
    # rather than specified, that let the cascade load 125 tonnes of ore into a
    # 500 kg can, a payload-to-structure ratio of 250:1, where a real cargo
    # module runs nearer 1:1.  Nothing caught it because the only
    # other check on returned mass was the launch vehicle's fairing VOLUME,
    # which a dense metal payload never fills.
    #
    # So the 500 kg becomes a floor, the irreducible avionics, comms, beacon
    # and separation hardware, and a structural fraction of the payload is
    # added on top: tankage, primary structure, cargo restraint, the parachute
    # or the berthing mechanism.  0.15 is deliberately at the light end of the
    # real range because the ablative TPS is already carried separately by
    # `heat_shield_frac_of_payload`, and because a purpose-built ore carrier
    # should beat a crew-rated capsule.  Heritage for the range: NASA OIG puts
    # Cygnus's upmass at 3,754 kg a mission and Dream Chaser's at 5,500, with
    # Dragon 2 returning 2,507 kg and disposing of 800 kg in its trunk
    # (IG-18-016, p18).  Orbital's own figures give Cygnus's cargo module
    # (PCM) alone 1,677 kg dry for 2,000 kg of payload (standard) and 1,995
    # kg for 2,700 kg (enhanced), structure 0.84 and 0.74 of payload
    # (Culbertson, Commercial Cargo Operations for the ISS, slide 4; GR
    # rc-423).  They give no whole-vehicle dry mass, so the unsourced
    # ~1,500 kg and 0.40 once quoted here are gone, and 0.15 stays an
    # engineering estimate for a light, unpressurised ore carrier with no
    # like-for-like benchmark.  OSIRIS-REx's SRC is far worse again at
    # sample scale.  Launch-vehicle STAGES, a different ratio (structure over
    # stage), run 0.038-0.45 historically (Motiwala, Mathias & Mattenberger
    # 2014, NTRS 20150000182).
    #
    # The most sensitive of the unsourced inputs: at Cygnus's 0.74 to 0.84 the
    # best mission costs 2.2 to 4.1 times as much for what it earns, by
    # destination (MODEL.md, "Three values kept far from the nearest published
    # figure").
    #
    # Set to 0.0 to restore the pre-v1.10.0 fixed-mass behaviour.  Note that
    # doing so also restores an unbounded payload when ISRU is on and the
    # return is propulsive: with no payload-scaling term anywhere in the
    # cascade, nothing but the volume cap limits the haul.
    return_structure_frac_of_payload: float = 0.15

    # ─── MINING MODEL ────────────────────────────────────────────────────────
    # The share of a body one mission may remove.  1.0 means the whole thing
    # is on the table; the mission is then bounded by what the rig can dig in
    # the time (`mining_rate_kg_per_day_per_kg_rig` x
    # `max_mining_duration_yr`), by the return capsule's volume cap, and by
    # the rocket equation, which is where the real limits live.
    #
    # v1.23.0 raised this from 0.05.  The 5% was a stated conservatism about a
    # first mission to a large body and was never derived from anything; what
    # it did on a real population was act as an accidental PAYLOAD SIZING
    # LEVER, because the haul is DERIVED from whichever constraint binds
    # rather than searched.  On the 400-row raw cislunar cell it bound on 3 of
    # 155 bodies, and on the cell winner (2017 KJ5) it clamped the haul to
    # 117,406 kg, which prices better than the 97,875 kg the mass budget
    # chooses unclamped -- so the cap was improving the headline by forcing a
    # smaller mission, for no physical reason.  Swept on that body: 27.39x at
    # 0.01, 16.10x at 0.02, 9.75x at 0.05, then a flat 10.25x from 0.08 up,
    # the plateau being where the cap stops binding at all.
    #
    # Set it below 1.0 to restore a depletion limit.  A value low enough to
    # bind is a value that SIZES the mission, which is the thing this default
    # stops it doing silently.
    #
    # 1.0 is a no-depletion CEILING for the mission model, not a claim about
    # recoverable reserves: total body mass is not a reserve, and no study
    # gives a one-mission extraction fraction (USGS OFR 2017-1041 adapts
    # resource-assessment methods to asteroids and calls itself a
    # feasibility study; GR rc-491).  `model_body_resource_budget` bounds
    # the eligible resource mass separately.
    max_mining_fraction:       float = 1.0

    # ─── MINING THROUGHPUT  (v1.4.0) ─────────────────────────────────────────
    # Before v1.4.0 the rig could extract any mass instantly: mission duration
    # came only from Δv plus a flat 0.5 yr of station-keeping, whether the
    # mission returned 33 kg or 50 tonnes.  Nothing anywhere connected how
    # much you mined to how long it took.
    #
    # `mining_rate_kg_per_day_per_kg_rig` scales extraction with the rig you
    # actually brought.  0.10 means a 2,000 kg rig moves 200 kg/day of
    # regolith.  There is no flight heritage for sustained asteroid mining, so
    # this is an engineering assumption, not a measurement; it sits here as a
    # single obvious dial rather than being buried as an implicit infinity.
    # For scale, OSIRIS-REx's TAGSAM collected ~122 g in a touch-and-go; a
    # continuous rig is a different machine entirely.  Plant-scale figures,
    # none of which pins the dial: a NIAC thermal-mining design makes 42.0 kg
    # of propellant a year per kg of plant (0.115 kg/day/kg) against 2.3
    # (0.0063) for NASA Langley's excavation-based lunar plant (Sowers 2020,
    # NIAC Phase I report, p88); NASA's IPEx is a 30 kg-class excavator built
    # to move 10,000 kg of regolith (Schuler et al. 2022); a 4.8 kg bucket-drum
    # tool dug 172-778 kg/h in sandbox tests (Giel et al. 2025, arXiv
    # 2511.00492).  They count product, or a tool rather than a whole rig, so
    # they bracket the order of magnitude rather than set it.  The highest
    # whole-system figure is RASSOR 2.0: a 66 kg lunar excavator designed for
    # at least 2.7 t a day, 40.9 kg/day/kg and ~409x this dial (Mueller et al.,
    # NTRS 20210011366), in loose regolith at lunar gravity, a design rather
    # than a flown rate.  0.10 stays under review (GR rc-309).
    mining_rate_kg_per_day_per_kg_rig: float = 0.10
    # Hard ceiling on time spent at the asteroid.  Binds the payload: you can
    # only return what you can dig in this long.  Also keeps ops cost and WACC
    # from compounding over an implausible stay.  An engineering scenario:
    # NASA's Robotic Asteroid Prospector asks for a spacecraft good for 1-5
    # year WHOLE missions (Cohen et al. 2013, NIAC Phase I, p. 65), and states
    # no stay (GR rc-371).
    max_mining_duration_yr:            float = 3.0
    # Floor on time at the asteroid regardless of how little is mined:
    # approach, characterisation, proximity ops, departure phasing.  An
    # engineering floor, not a measured minimum: OSIRIS-REx's proximity
    # operations at Bennu ran Dec 2018 to May 2021, over 2 years, for a sample
    # (Antreasian et al., NTRS 20210025471) (GR rc-372).
    station_keeping_floor_yr:          float = 0.25

    # ─── BENEFICIATION  (v1.5.0) ─────────────────────────────────────────────
    # Terrestrial mines do not ship ore, they ship CONCENTRATE.  Without this
    # the pipeline flies home run-of-mine regolith at bulk grade, which throws
    # away the only lever that does not require a bigger rocket: the rig can
    # dig far more than the rocket can carry (219,150 kg against ~3,300 kg on
    # a default run), and all of that surplus capacity was modelled as idle.
    #
    # With beneficiation on, the rig processes everything it can dig inside
    # `max_mining_duration_yr`, rejects the gangue, and loads only concentrate.
    # Value is then bounded from both sides, which is what keeps it honest:
    #   • by CONTENT   - you cannot recover more than what you processed,
    #                    times the recovery efficiency
    #   • by PURITY    - you cannot make a concentrate richer than the best
    #                    single phase actually present in the body
    #
    # Concentration is not free.  It costs energy (see the two Module 3 energy
    # rows), the energy costs a power plant, the power plant costs mass, and
    # the mass comes straight out of the payload budget through the same
    # rocket equation.  Module 4 solves that feedback rather than ignoring it.
    #
    # ⚠️  DEFAULT TRUE as of v1.17.0, and unlike the flag below this one is
    # safe to flip on a weak-dominance argument rather than on a measurement:
    # `evaluate_combo` always also prices NOT concentrating (via
    # `beneficiate=False`, which is not the same as ratio 1.0; see the
    # concentration search), so turning this on can only widen the option set.
    # A correctly-implemented search cannot get worse for that, which is the
    # never-worse invariant this project checks after every release.
    #
    # Checked anyway, on the full catalog at cislunar (2026-08-11, calc
    # 1.16.0): 650,921 pairs, max benef/raw 1.000000, ZERO exceptions, and
    # 102,765 bodies (15.79%) declining to concentrate at exactly 1.0, the
    # documented signature, never worse and equal wherever it declines.
    #
    # What it costs is TIME, and that is the only reason it was ever off.  The
    # ratio is NOT typed here, and this comment quoted a stale one for two
    # releases while claiming it came from the dict: it read 4.67x (calc
    # 1.17.7) against a banner deriving 3.42x and then 8.11x.  The current
    # figure is what the cells in economicspace's run_times.py divide to, its
    # run banner prints it per configuration, and it has ranged from 7.1x (calc
    # 1.16.0) through 4.67x to the cells measured now.  Re-measure there and
    # every banner that quotes it moves with it.
    # Set False for the raw cell (26.7863x), which is what most of the older
    # tables in versions.md were measured at.
    use_beneficiation:         bool  = True

    # Sell the body as the MINERALS it is made of (v1.24.0), read from Module
    # 1's `comp_phases` column (catalog data contract 1.7.0), instead of as
    # four coarse fractions.  An S-type then carries olivine, two pyroxenes,
    # plagioclase, troilite and chromite rather than one "silicates" row; a
    # C-type its phyllosilicates, magnetite, sulfide and carbonate; an
    # outer-belt body CO2 and ammonia ice as well as water.  Each phase is
    # worth the better of selling it as it is and refining it into its Stage 2
    # yields, and the knapsack can load, and beneficiation concentrate, each one
    # separately.  The four coarse columns are unchanged and the phases add
    # back to them.  False drops the column at load, which is the pre-1.24.0
    # model exactly; a catalog older than contract 1.7.0 has no column and
    # runs that model whatever this says.  It needs Stage 2 at mineral_value
    # 1.11.0 or later, which prices the new phases: an older one is refused.
    model_mineral_phases:      bool  = True

    # Read the DETAILED phases (v1.26.0): Module 1's `comp_phases_detailed`
    # (catalog data contract 1.8.0) instead of `comp_phases`.  The metal stops
    # being one "nickel-iron" and becomes the kamacite, taenite, tetrataenite
    # and cohenite a class actually holds, so an S-type's Ni-rich chondrite
    # metal carries more nickel and platinum per kg than an M-type's; the
    # sulfide stops being one "troilite" and becomes pyrrhotite and
    # pentlandite (a C-type's nickel), or troilite with niningerite, oldhamite
    # and daubreelite (an enstatite body's chromium); and the phosphates and
    # CAI oxides in the residual are named and sold.  Every detailed phase
    # adds back to the `comp_phases` entry it resolves.  False reads
    # `comp_phases`, which is v1.25.0 exactly; a catalog older than contract
    # 1.8.0 has no detailed column and runs that model whatever this says.
    # Needs Stage 2 at mineral_value 1.12.0 or later, which prices the new
    # phases: an older one is refused.  Inert with `model_mineral_phases` off.
    model_detailed_phases:     bool  = True

    # Read what each asteroid is made of in FULL (calc 1.52.0): Stage 1's
    # `comp_makeup` (AsteroidCatalog 0.22.0), every mineral of its class down to
    # the magnesium and iron ends of its olivine, pyroxene and clay, adding to
    # the whole body.  The detailed phases leave up to 40% of a class in an
    # unnamed rest priced as rock; here it has names, and every mineral has its
    # elements.  Each is sold as the commodity it is a kind of: "olivine (Mg)" is
    # olivine.  False reads `comp_phases_detailed`, which is calc 1.51.0 exactly;
    # so does a catalog without the column, or a price table older than data
    # contract 1.26.0.  Inert with `model_mineral_phases` off.
    model_full_makeup:         bool  = True

    # TRY TAKING THE ROCK APART (calc 1.52.0).  Most of an asteroid is rock.
    # Melted, with a current through it, rock gives up its oxygen and leaves its
    # metals: about four tenths of it is oxygen, and the rest mostly silicon,
    # magnesium, iron and aluminium.  The mission carries the plant (7.2 kg of
    # product a year for each kilogram of it, against the refinery's 100) and the
    # power (56 kWh a kilogram), both paid for all the rock melted, whatever is
    # loaded.  The oxygen rides in the cold hold, as water does.  After the best
    # mission selling rock as rock is known, half and all of the rock are tried
    # taken apart, from that mission's rig and burn time, and kept only where they
    # beat it and carry something out of the rock.
    # Off, because it is a third more work and has never won: in 328 tries at four
    # places not one asteroid was better for it at the published plant, and one was
    # at a plant twice as good.  Water and native metal sell into the same markets
    # as rock's oxygen and metal, and only need digging.  Turn it on with a lighter
    # plant in the price table, `rock_plant_kg_per_yr_per_kg`: a nearly free one
    # makes it the best choice for every dry asteroid at a cislunar depot.  Needs
    # `model_refinery` and `model_full_makeup`.
    refine_rock:               bool  = False

    # FLY THE REFINERY (v1.25.0) instead of taking it out of the price.  Stage 2
    # prices a commodity sold in space as "terrestrial + utility x launch cost
    # avoided - the cost of refining it on site", and that last term is a
    # dollar estimate of a plant nobody launches: energy at a capital rate and
    # a plant amortised over a 15-year life.  With this on, every phase is
    # valued BEFORE that deduction and the mission carries the refinery
    # itself.  Its energy (Stage 2's `refining_kwh_per_kg`, for the route each
    # phase is sold by) joins the processing draw that sizes the array, so it
    # is paid for in array mass through the rocket equation; its plant (the
    # hold over Module 3's throughput per kg of plant, over the stay) rides
    # with the mining rig, costed and shared across a programme exactly as the
    # rig is.  Which way a mineral is sold -- as it is, or taken apart -- is
    # still decided on Stage 2's net prices, so this changes who pays and not
    # the choice.  In-space destinations only: at `earth_surface` Stage 2
    # writes no refining columns and the product is refined on Earth.  False
    # is the v1.24.0 model to the bit.
    model_refinery:            bool  = True

    # TRIM THE PAYLOAD rather than refuse the mission when the settled stack
    # overshoots the vehicle (v1.27.0).  The sizing loop stops when every term
    # is within 1% and carries the payload it solved at the previous pass's
    # hardware; the plant is then re-sized at that payload, and if it came
    # out heavier the launch stack can land a fraction of a percent over the
    # vehicle.  Until v1.27.0 that refused the whole candidate, so a mission
    # 0.1% over its rocket was scored as impossible and a far worse one won.
    # With this on, the payload is re-solved against the settled hardware and
    # the candidate priced again at that ceiling, up to three times.  A
    # candidate that fit before is not touched.  False is v1.26.0 to the bit.
    repair_settled_overshoot:  bool  = True

    # BACK OFF rather than refuse when a pass of the sizing loop overshoots
    # (v1.28.0).  Pass 1 solves the payload with no plant and no electric
    # stage aboard, so the stage and the plant pass 2 flies are sized for a
    # payload the mission cannot carry once they are aboard; if that stack no
    # longer closes, the candidate used to be refused, although a smaller
    # payload with a smaller stage and plant closes.  With this on, the loop
    # steps back toward the last pass that closed, halving the step until a
    # stack closes, and keeps iterating from there at the reduced step.  Only
    # a candidate the loop would have refused is touched: one that closed at
    # every pass is priced exactly as before.  False is v1.27.0 to the bit.
    damp_sizing_loop:          bool  = True

    # How far over the vehicle's capacity to LEO a settled launch stack may
    # land and still fly, as a fraction of that capacity (v1.29.0).  The
    # overshoot repair above re-solves the payload so the stack sits EXACTLY at
    # the vehicle's capacity, and the recheck then found it over by a few
    # units in the last place -- 2.9e-11 kg on a 63,800 kg Falcon Heavy -- and
    # refused the mission it had just repaired.  1e-9 is 64 micrograms on that
    # vehicle: far above float residue, far below anything physical.  0.0 is
    # the strict test, and v1.28.0 to the bit.
    launch_capacity_rtol:      float = 1e-9
    # Fraction of the valuable phase that actually reports to concentrate.
    # Terrestrial PGM flotation recovers ~83-94%: batch flotation of eight
    # Platreef ore types gave 83.25-94.37% cumulative PGM + Au recovery
    # (Kabemba, Mutombo & Waters 2025, Minerals 15:701), and the Kell refining
    # step downstream extracts >95% (Liddell et al. 2019, J. SAIMM).  Magnetic
    # separation of a metal phase from silicate gangue is mechanically simpler
    # than flotation but has no microgravity flight heritage at all.
    beneficiation_recovery:    float = 0.90
    # Safety cap on feed:concentrate mass ratio, a scenario for a first
    # autonomous rig.  For comparison, the Rustenburg PGM concentrators ran
    # 59.5:1 to 62.4:1 in 2021-2025 (Sibanye-Stillwater technical report,
    # Table 57), a 1.6-1.7% mass pull against the 2.0% this cap allows (GR
    # rc-388).  The purity bound above usually binds first.
    max_concentration_ratio:   float = 50.0
    # How hard to concentrate is an economic decision, not a setting; see
    # evaluate_combo.  This is how many points the profit sweep samples
    # between "don't concentrate" and "concentrate to pure best phase",
    # plus one refinement pass.  Raising it costs runtime linearly; the rounds
    # below find more for less.
    concentration_search_steps: int  = 7
    # Rounds that then narrow in on the best ratio of that sweep.  Each prices
    # the geometric middle between it and the nearest ratio already priced on
    # either side, so the answer is no longer reported at the sweep's spacing.
    # They only add ratios to the ones the sweep prices.  0 is the search
    # before calc 1.51.0, to the bit.
    concentration_narrowing_rounds: int = 4

    # ─── MODELLING COMPLETENESS  (v1.7.0) ────────────────────────────────────
    # Things the pipeline previously got for free.  They are corrections rather
    # than options, and each one moves numbers; set one to False only to
    # isolate its effect.  Count the block, do not trust a number here: this
    # comment said "Five things" for four releases and the fifth of them, the
    # market term, stopped being a flag at all in v1.21.0.
    #
    # ⚠️  "All default ON" was also true until v1.22.0 and is not now.  The
    # learning curve below defaults OFF, for a reason that is about SCOPE and
    # not about correctness; it is on the second list, with insurance, the cost
    # of capital and mission reliability.  See MODEL.md, "what the model
    # deliberately does not charge for".
    #
    # LOW-THRUST TRIP TIME.  Electric propulsion paid a Δv penalty but flew
    # its burns instantly on power it did not carry.  With this on, the EP
    # stage is sized to complete its thrusting inside `ep_target_thrust_yr`,
    # the array and thruster mass that demands enters the rocket equation,
    # and the thrusting time enters mission duration.  This is what stops a
    # 3,000 s Isp thruster winning a mass cascade it could only fly over
    # decades.
    model_low_thrust_time:     bool  = True
    # Thrusting time the EP stage is sized for.  For scale, NASA's 150 kW
    # solar-electric cargo stage for 50 t to Mars flies the Earth-Mars leg in
    # 975 days (2.7 yr) in its representative case, from C3 = +2 km2/s2, with
    # trip times swept over 600-1,200 days (Sjauw, McGuire & Freeh 2016, NTRS
    # 20160010261).
    # With `search_burn_time` on it is the time tried first.
    ep_target_thrust_yr:       float = 3.0
    # Give each asteroid the burn time that makes its best mission, instead of the
    # one above for all of them: a longer burn needs a smaller engine and panels,
    # and costs years.  No asteroid gets worse.  Off burns the one time above.
    search_burn_time:          bool  = True
    # The shortest burn that search may pick.
    burn_time_min_yr:          float = 1.5
    # The longest, and it decides a lot: waiting is nearly free here unless
    # `apply_wacc_compounding` is on, so many missions go to this limit.  5.87 years
    # is the most any spacecraft has done: NASA's Dawn, by its last ion engine
    # firing in June 2018 (JPL, "Dawn's Engines Complete Firing, Science
    # Continues").  Dawn shared it among three engines; no spare is charged here.
    burn_time_max_yr:          float = 5.87
    # Reject any mission whose total duration exceeds this.  A 40-year
    # round trip is not a mission, it is a bequest.  25 years is a model
    # eligibility cap, not a physical limit; no source sets it (NASA's
    # prospector concept asks for 1-5 year missions; GR rc-412).
    max_mission_duration_yr:   float = 25.0

    # LAUNCH WINDOWS.  Departure needs the target and destination phased,
    # and those alignments recur at the synodic period.  Expected wait after
    # mining completes is half a period.  Counterintuitively this punishes
    # NEAs hardest; their periods are near Earth's, so windows are years
    # apart.
    model_launch_windows:      bool  = True

    # BOUND-WATER LIBERATION.  C/B/D-type "ice" is water locked in
    # phyllosilicates; it has to be baked out at ~700 K, not scooped.  The
    # pipeline was extracting it for free while selling it at full
    # launch-cost-avoided.  Off drops the bake-out draw on ISRU and cargo water
    # alike, in sizing and settlement (v1.35.0); the feed and propellant books
    # are physical and stay.
    model_water_liberation:    bool  = True

    # LEARNING CURVE on recurring hardware.  Only NRE was amortised across a
    # fleet; the rig cost $300k/kg at unit 1 and unit 500 alike.  A Crawford
    # curve at 85% is a judgement (see `learning_curve_rate`).  Has NO effect
    # at nre_amortization_missions = 1, where the cumulative average is the
    # first-unit cost by definition.
    #
    # ⚠️  DEFAULT FALSE as of v1.22.0, and it is a SCOPE decision rather than a
    # claim that the curve is wrong, which is the same objection v1.20.0 made
    # to insurance.  A learning curve is a statement about a factory's learning,
    # fitted to programmes that built dozens to hundreds of articles; this
    # pipeline prices the marginal physics of moving a kilogram and its
    # programme ladder routinely proposes N in the tens.  Charging a serial-
    # production discount on top of that credits the answer with an industrial
    # base the run never modelled, and it runs in the generous direction, which
    # is the direction this module refuses everywhere else.
    #
    # Turning it on restores v1.21.2 exactly at any N, and is exactly inert at
    # N = 1 either way, so every single-mission figure in this project is
    # unaffected by the flip.
    model_learning_curve:      bool  = False
    # Crawford unit-curve rate for the flag above: each doubling of cumulative
    # production cuts the nth unit's cost, not the cumulative average, to this
    # fraction.  0.85 is a judgement: no source here measures a learning slope
    # for spacecraft.  The one measured
    # case, three identical ST-5 spacecraft, fits a constant percentage
    # reduction per unit toward a floor (Chen & McLennan 2004, NTRS
    # 20040035806), and three units cannot pin a rate.  For comparison, launch
    # cost per kg falls ~6% per doubling of cumulative payload within rocket
    # families, 8% after 1995 (Terzi & Nicoli 2026, PNAS Nexus): launch cost
    # against payload, not spacecraft units, so 0.85 stays a scenario (GR
    # rc-385).  Read ONLY when `model_learning_curve` is True; 1.0 disables
    # the curve on its own.
    learning_curve_rate:       float = 0.85

    # MARKET MODEL.  How much of a delivered kilogram actually sells, and the
    # only term in this module that pushes back on programme scale: N improves
    # five things (NRE/N, autonomy NRE/N, the learning curve, the rig's share,
    # p_mining) and this is the sixth.  Remove the pushback and the objective
    # is monotone in N, which is v1.14.0's failure mode returning.
    #
    #   capacity_cap    v1.21.0 default.  Prices are CONSTANT at any volume;
    #                   what bounds a programme is a hard kg/yr ceiling per
    #                   commodity.  Everything up to the ceiling sells at full
    #                   price and everything past it earns nothing, so this is
    #                   a quantity wall rather than a price discount.  The
    #                   payload knapsack sees the ceilings, so a load that caps
    #                   out on iron fills the rest of the hold with whatever is
    #                   next most valuable.  See `capacity_allowance_kg`.
    #   single_mission  Constant prices, N pinned at 1, no programme search and
    #                   no ceiling.  The question every figure measured before
    #                   calc v1.17.0 was answering.
    #   elasticity      The v1.14.0 demand curve, P/P0 = (1+Q/Qm)^(-1/eps).
    #                   ⚠️  It reproduced v1.14.0 to v1.20.0 bit-identically
    #                   until v1.21.1 gave the composition residual the market
    #                   ceiling it was already priced against.  That defect was
    #                   in the curve too, so fixing it moved the curve: the raw
    #                   cislunar cells by +2.36% and +5.82%, the beneficiated
    #                   ones not at all.  It is the v1.14.0 CURVE, not a
    #                   bug-for-bug replay of v1.20.0.
    #   unbounded       Constant prices and no ceiling at all.  A DIAGNOSTIC,
    #                   not a model: every row runs to `max_fleet_ships` and
    #                   the run says so out loud.
    market_model:              str   = "capacity_cap"

    # The elasticity in P/P0 = (1 + Q/Q_market)^(-1/eps).  0.5 is inelastic:
    # doubling world supply quarters the price.  Measured demand for metals is
    # more inelastic still: an IMF panel over 1960-2021 finds copper and zinc
    # close to zero and lead and tin at 0.2-0.3 (Bogmans et al. 2024, IMF WP
    # 2024/077).  Nothing here measures PGM demand, so 0.5 is a judgement, and
    # on the generous side.  Raising it makes the market absorb more before
    # the price moves.
    # Read when `market_model` is "elasticity", where the whole load takes the
    # lower price, and by `surplus_price_curve`, where only the cargo past a
    # ceiling does; everything else holds price flat and bounds quantity instead.
    demand_elasticity:         float = 0.5

    # ─── SURPLUS OVER THE CEILING SELLS, AT A DISCOUNT  (v1.22.0) ────────────
    # `capacity_cap` as shipped in v1.21.0 was a hard wall: every kilogram past
    # a commodity's ceiling earned exactly nothing and was reported as
    # `unsold_payload_kg`.  That is the right shape for a market that refuses
    # the sale outright, and it is too strong for most of the ones in this
    # table.  A destination that can absorb 100 t/yr of water at the quoted
    # price does not become unable to take the 101st tonne; it takes it at a
    # price that clears, which is the whole content of a supply curve sloping
    # down.  Abandoning the mass instead models a market with a cliff in it.
    #
    # True sells the surplus at `surplus_price_fraction` of the full price.
    # Ceilings still bind, because the marginal kilogram past the wall is worth
    # strictly less than the one before it, but that alone does not stop the
    # objective running to `max_fleet_ships`: unlimited surplus at a positive
    # constant price can keep improving with fleet size.  What changes is that
    # it is worth something.
    #
    # ⚠️  It reshapes the BENEFICIATED knapsack as well as the raw sale, and
    # that is the half worth understanding.  A concentrated load chooses what
    # it carries, so the discount puts every phase on the market TWICE: once at
    # full price up to its ceiling, once at the discounted price above it.  The
    # greedy walk then interleaves them, and a rich phase's surplus can outrank
    # a poor phase's full-price allowance, which is the correct answer and is
    # not what a wall would have chosen.  See `optimal_payload_mix`.
    #
    # Set False for the v1.21.0 wall, which is what every cell of the 2026-09
    # campaign was measured on.
    sell_surplus_at_discount:  bool  = True
    # What a kilogram past the ceiling fetches, as a fraction of the full
    # quoted price.  0.5 is "half price", the deliberately round number this
    # flag was added for: there is no market study behind it, so it sits here
    # as one obvious dial rather than being buried as an implicit 0.0.  Read
    # ONLY when `sell_surplus_at_discount` is True, and only under
    # `market_model = "capacity_cap"`; 0.0 reproduces the wall exactly.
    # A SCENARIO DIAL: no price-response or market-clearing evidence for any
    # commodity or destination backs 0.5 (GR rc-465); 0.0 and 1.0 bound it.
    surplus_price_fraction:    float = 0.5
    # Let the price keep falling the further past the ceiling the cargo goes,
    # instead of the flat fraction above.  Each extra kilogram sells at the price
    # that clears it, on a demand curve of `demand_elasticity`; what sold within
    # the ceiling keeps the full price.  At 0.5 the second ceiling's worth of
    # cargo fetches half and everything past it together the other half, so
    # flooding a market stops paying.  A scenario dial like the fraction: nothing
    # measures the elasticity of a market that does not exist yet.  Needs
    # `sell_surplus_at_discount`.  Off is the flat fraction, as calc 1.51.0.
    surplus_price_curve:       bool  = True

    # ─── MODELLING COMPLETENESS, PART 2  (v1.8.0) ────────────────────────────
    # RIG SERVICE LIFE AND TERMINAL VALUE.  The rig was amortised across
    # `nre_amortization_missions` with no upper bound, so a programme could
    # spread one rig across 100 missions of 2 years each: 200 years of duty
    # from a machine chewing rock.  It now has a finite life (Module 3, 15 yr),
    # which CAPS the amortisation, and whatever life is left when the
    # programme ends is credited back at the salvage fraction.
    #
    # The cap is the part that bites: at long stays it makes the rig markedly
    # MORE expensive than the old flat division, not less.  Terminal value is
    # only credited when there is a programme to inherit the rig
    # (nre_amortization_missions > 1), a rig parked at an asteroid nobody
    # returns to is stranded, not an asset.
    model_rig_service_life:    bool  = True

    # MISSION RELIABILITY.  Revenue was certain.  It is not: the launch can
    # fail, the spacecraft can die in transit, and the mining chain has never
    # been demonstrated at all.  Expected revenue is multiplied by
    #     P = p_launch · exp(−T/MTBF) · p_mining
    # while COSTS are still charged in full, which is the conservative and
    # correct treatment; you spend the money either way.  v1.20.0 turned both
    # insurance premiums off and this term is unaffected either way: insurance
    # replaced hardware on failure and never revenue, so there was no double
    # count to remove.
    #
    # ⚠️  DEFAULT FALSE as of v1.22.0, and read what that does and does not
    # say.  It does NOT say the risk is not real.  P is a product of three
    # numbers, and only the first is a measurement: launch reliability is an
    # observed rate over hundreds of flights, cruise survival is an exponential
    # on an assumed MTBF, and `p_mining` is a guess about a machine nobody has
    # ever built.  Multiplying the ANSWER by that guess puts it in every
    # headline ratio while leaving it as legible as the parameter it came from,
    # and the effect is not small: at first-of-kind p_mining the term moves the
    # objective by more than most of the physics in this module.
    #
    # So it becomes a question you ask deliberately rather than a discount
    # baked into the default.  A default run now answers "what does this cost
    # if it works", which is the same framing that makes the two surface
    # delivery prices LOWER BOUNDS, and the risk-weighted question is one flag
    # away.  Set True to restore v1.21.2 and everything measured before it.
    model_reliability:         bool  = False
    # RELIABILITY GROWTH.  The mining chain learns: a programme's second rig
    # is not as likely to jam as its first.  p_mining becomes the FLEET
    # AVERAGE over nre_amortization_missions under the Duane model, capped at
    # a mature ceiling.  Exactly the first-of-kind figure at N = 1.
    # Launch and cruise reliability deliberately do NOT grow; launch vehicles
    # are already mature, and MTBF is a duration exposure, not a heritage
    # question.  ⚠️  INERT while `model_reliability` above is False, which is
    # the default as of v1.22.0: this shapes P, it does not create it.  Left
    # True so that turning reliability back on restores the whole v1.21.2 term
    # rather than half of it.
    model_reliability_growth:  bool  = True

    # CRYOGENIC BOIL-OFF.  Return propellant sits in the tank from launch
    # until the departure burn, years, not hours.  Hydrolox loses ~0.05%/day
    # even with active cooling, which over a 5-year mission means loading 2.5×
    # what the rocket equation says you burn.  Without this, hydrolox wins
    # long missions it could not physically store propellant for.  ISRU return
    # propellant is exempt: it is manufactured at the asteroid on departure.
    model_propellant_boiloff:  bool  = True

    # PROPELLANT TANKAGE (v1.11.0).  A tank's mass scales with the VOLUME it
    # encloses, so leaving it out of the cascade subsidised whichever propellant
    # had the lowest density, which is the same propellant that has the
    # highest Isp, so the error compounded instead of cancelling.  Module 3
    # derives `tank_kg_per_L` per propellant from storage class and density;
    # this flag turns the term on.  Set False to restore v1.10.1 masses.
    model_tank_mass:           bool  = True

    # RADIOISOTOPE POWER (v1.11.0).  Solar is 60 W/kg at 1 AU falling as 1/r²;
    # an RTG is ~5 W/kg everywhere, so they cross at 3.46 AU and a large part
    # of this catalog sits beyond it.  Module 3 has priced RTGs since v1.2.0
    # and nothing read the row, so every main-belt body flew a starved solar
    # array.  Capped because the binding constraint is Pu-238 supply (DOE's
    # goal is ~1.5 kg/yr by 2026, a third of one MMRTG's fuel), not money.
    allow_rtg_power:           bool  = True

    # A SUPPLY cap rather than a money cap.  DOE's goal is 1.5 kg of Pu-238 a
    # year by 2026, and it made 0.77 kg in total over 2018-2021 against 1.5
    # planned; an MMRTG holds 4.8 kg (NASA OIG IG-23-010, p13 and p27).  So a
    # mission wanting more than this goes back to solar and pays the mass.
    rtg_max_power_w:           float = 5_000.0

    # HARDWARE IN DEVELOPMENT (calc 1.52.0).  Lets missions use what is being built
    # but has not flown: a nuclear reactor for the engine and the plant, and the
    # engines Stage 3 lists as in development, except nuclear-thermal and solar-
    # thermal ones, whose own mass and price no table has.  Off flies only what
    # has flown.
    allow_development_hardware: bool = True
    # The part of a reactor's mass that does not grow with its power.  This and the
    # next are the line through two NASA designs, shield, radiator and converters
    # included: 1,162 kg for 8 kW (a Kuiper Belt orbiter; Gibson et al. 2017, NTRS
    # 20170002010, section 6) and 4,928 kg for 40 kW with its 20% margin (a Moon
    # base's; Mason, Poston & Qualls 2008, NASA/TM-2008-215166, Table II).
    reactor_fixed_kg:          float = 220.0
    # And the part that does, a kilowatt.  At 100 kW the two make 12 t; NASA asks
    # for under 15 t (its 2025 fission surface power directive).
    reactor_kg_per_kw:         float = 118.0
    # What a reactor costs a watt.  A SCENARIO: the 2007 NASA and DOE study of that
    # 40 kW Moon reactor is quoted at $423M for each unit after the first, in 2007
    # dollars, about $680M now; the report itself was not read.  Its development,
    # $1.4 billion to the first flight, is not charged.
    reactor_usd_per_w:         float = 17_000.0

    # ─── MODELLING COMPLETENESS, PART 4  (v1.14.0) ───────────────────────────
    # ECLIPSE / NIGHT-SIDE POWER.  `processing_power_w()` computes a CONTINUOUS
    # average draw and the plant was sized straight off it, which assumes the
    # sun never sets on a rig standing on a rotating body.  It does: a surface
    # site is lit about half the time, and asteroid rotation periods run hours,
    # not the 35 minutes of a LEO eclipse.
    #
    # Two separate terms, and only the first is large:
    #   • the array must be OVERSIZED, because the sunlit hours have to run the
    #     load and recharge the store, [(1−f) + f/η]/(1−f) = 2.11× at f = 0.50.
    #     This is a sizing factor, so no W/kg figure could ever have carried it.
    #   • the store itself has to hold the load across the dark period, which is
    #     set by the BODY'S OWN rotation period, so this term is per-asteroid,
    #     and a slow rotator is genuinely a worse place to mine.
    #
    # Exempt: a radioisotope plant (flat output, no night) and the EP array
    # (interplanetary cruise, permanent sunlight).  Both exemptions are physical
    # rather than conservative, and the RTG one has a visible consequence; 
    # eclipse is what finally makes the radioisotope branch worth choosing on
    # more than a rounding number of bodies.
    model_eclipse_power:       bool  = True
    # Median of the 29,288 catalog bodies that have a MEASURED rotation period
    # (2026-08-08).  Used only where the body does not state one, about two
    # thirds of the catalog.  Sub-kilometre bodies run faster (median 6.3 h),
    # so this default is conservative for exactly the small NEAs this model
    # likes: a longer assumed night buys a heavier battery.  For comparison,
    # 1,230 quality-coded bright (H<=11) main-belt bodies have a 10.986 h
    # median (Marciniak et al. 2015, Table 1), a different population (GR
    # rc-382).
    # 10.222 h is a HISTORICAL PRIOR, not the pinned catalog's median: the
    # 2026-08-08 figure names no release and records no filter, so it cannot
    # be reproduced.  The pinned AsteroidCatalog data-2026-12-03 release has
    # 62,248 measured periods with a median of 8.82 h, no filter (Gaia DR4
    # added 16,089; data-2026-11-13 had 46,159 at 8.068 h); 10.222 is 16%
    # longer.  It is kept for the bodies whose
    # period is MISSING, in the conservative direction argued above (a longer
    # night, a heavier battery), and is not meant to represent all measured
    # asteroids (GR rc-579).
    default_rotation_period_h: float = 10.222
    # Slow rotators run to hundreds of hours and a few tumble on ~10,000 h.
    # Sizing a battery for a 40-day night is not an answer, it is a different
    # architecture question (you would fly nuclear, or accept a duty cycle), so
    # the dark period used for STORAGE is clamped and the clamp is reported.
    # 72 h, three days, is a scenario cap, not a battery limit: NASA sized
    # 73-117 h of storage, battery or fuel cell, for the worst lunar south-pole
    # site (Fincannon 2007, NASA/TM-2007-215025) (GR rc-411).
    max_dark_period_h:         float = 72.0
    # A body that spins faster than its lift period, sqrt(3 pi / (G rho)),
    # cannot keep an unconfined loose grain on its equator.  That does not show
    # the whole body has no loose regolith, so declining all of it is a
    # conservative screen (MODEL.md).  On, every candidate on a body whose
    # MEASURED period is shorter than that is declined, and every row reports
    # `spin_lift_period_h`.  A body with no measured period is never
    # declined: the rule would have to guess its spin.  Off by default, which
    # moves no number.  starred-repos F13 is the measurement behind it.
    model_spin_limit:          bool  = False
    # General_Research method candidates, each behind its own flag (v1.36.0 to
    # v1.39.0; versions.md reports what each does to a run).  Since calc
    # 1.45.0 every one of them is ON by default except three:
    # `model_rated_array_cost` (moves the headline, a release of its own),
    # `size_ep_on_flown_load` (on since calc 1.52.0) and
    # `carry_ep_home` (one shared stage).  Since calc 1.47.0 rc-246's other
    # fix, `separate_ep_units`, is on by default and supersedes it.
    # Setting the others False reproduces calc 1.44.0 bit for bit.
    #
    # A raw cargo is dug like any other, at the same Wh/kg, and only a
    # concentrating or ISRU mission sized a plant for it.  On, every extracted
    # kilogram charges the array, in sizing and in settlement alike.
    model_raw_excavation_power: bool = True
    # Module 3's $/W is a price per watt of ARRAY.  Off, the plant is bought at
    # the watts it delivers at the body, so an array whose mass grows with a^2
    # and the night-side oversize costs what one at 1 AU costs.  On, the plant
    # and the EP array are bought at their 1-AU rating, the basis of their mass.
    # A radioisotope plant's output and price do not depend on distance.
    model_rated_array_cost:    bool  = False
    # Off, each return mode flies the apsis with the smaller dv_out + dv_ret,
    # which is not the objective.  On, both go to the mission search and
    # `selection_key` decides, at about twice the candidates.
    offer_both_apsides:        bool  = True
    # Off, a rig's 15-year calendar life counts its stays.  On, it counts
    # elapsed time, stay + (W - 1) x cadence, in the campaign bound and in the
    # salvage credit, so a rig waiting on windows ages while it waits.
    model_rig_calendar_cadence: bool = True
    # Off, a cryogenic hold clipped to the fairing after sizing keeps the boil-off
    # of the longer dig that loop assumed.  On, the mission is solved again with
    # the clipped hold as its ceiling, so fuel and clock describe one mission.  An
    # electric stage sized on the flown fuel (`size_ep_on_flown_load`) is solved
    # again too, or it would be sized for the hold before the clip.
    reclose_volume_capped_hold: bool = True
    # Three more (v1.37.0).
    #
    # Off, a delivery's market window runs to T + (N - 1) x cadence / F, past the
    # T + (W - 1) x cadence the cost calendar sells the last wave at.  On, the
    # market accumulates over the span the programme reports.
    model_market_wave_clock:   bool  = True
    # Off, `max_mining_fraction` bounds one mission and a programme may take the
    # body many times over.  On, N x (feed + ISRU feed) has to fit the body's
    # whole mass: a rung that does not is not priced at this load, and is tried
    # at the smaller load that fits it.  One mission always is priced: this
    # bounds the programme, and the sizing bounds the mission.
    model_body_resource_budget: bool = True
    # Off, the loop's ISRU fuel leaves out the return tank the settled fuel
    # includes, and only throughput is checked at the end, so a mission can dig
    # more than the body holds.  On, both books carry the tank, and a mission
    # over min(mineable, throughput) is solved again at the payload that fits.
    model_isru_feed_budget:    bool  = True
    # Seven more (v1.38.0).
    #
    # Off, a radioisotope plant over `rtg_max_power_w` refuses the candidate at
    # the largest payload it tried.  On, it is solved again at the payload the
    # ceiling allows, down to the shortest stay if the dig is what sets the
    # draw, and is refused only if that cannot be found.
    refit_rtg_ceiling:         bool  = True
    # Off, concentration stops where the hold is pure best-phase, which is the
    # top only while every kilogram sells at full price.  Under ceilings, more
    # feed can still buy the scarcer phases.  On, the search continues to
    # `max_concentration_ratio`, after and in addition to the usual grid.
    search_concentration_past_purity: bool = True
    # Off, a sizing loop that never had to back off flies its twelfth pass even
    # if that pass has not settled, so an oscillating loop reports whichever
    # side of the answer it stopped on.  On, such a candidate is solved again
    # with every pass relaxed half way, and the better of the two flies.
    relax_oscillating_sizing:  bool  = True
    # Off, a body's gravity does not enter its transport budget, so a large one
    # is left for less than it takes to leave its surface.  On, a return offer
    # that with the fastest rotation still falls short of surface escape is
    # withdrawn.  A necessary test: passing it is not a surface-launch design.
    gate_surface_escape:       bool  = True
    # Off, the hold is measured at the parent body's bulk density.  On, a
    # concentrate must also fit at its own phases' densities, unpacked, so a
    # water hold no longer fits at the density of the rock it came from.
    model_cargo_volume:        bool  = True
    # Off, only the returned cargo is held to the fairing.  On, the propellant
    # loaded on Earth must fit it too, at its own density, with the payload
    # solved down until it does.  A necessary test: tank walls, ullage and the
    # stowed hardware take no volume here.
    model_launch_liquid_volume: bool = True
    # Off, boil-off stops at departure and ISRU fuel is exempt, so a capture burn
    # finds all its fuel still in the tank after the cruise home.  On, the fuel
    # for it is carried through the cruise at the propellant's own loss rate.
    model_return_coast_boiloff: bool = True
    # Four more (v1.39.0); the first is on since calc 1.52.0, the second stays off.
    #
    # On, the electric stage is sized on the fuel the mission flies, its own ride
    # included, its burn time is read from that fuel, and a mission whose stage
    # would burn more than 1% past its time is refused.  Off, it is sized on a
    # provisional cascade and reported as burning for `ep_target_thrust_yr`
    # whatever it carries: with fuel made at the asteroid that cascade has no
    # return fuel, so the stage is several times too small, and otherwise it is a
    # full vehicle's.
    size_ep_on_flown_load:     bool  = True
    # Off, the electric stage is one-way hardware, though the same stage is
    # sized for the return burn.  On, it flies home and is in the return mass.
    # `separate_ep_units` supersedes it when both are on.
    carry_ep_home:             bool  = False
    # calc 1.47.0 (General_Research rc-246, the owner's choice of its two
    # fixes): an electric mission may fly TWO units, one per leg.  The
    # outbound unit burns the outbound fuel and stays at the body; the return
    # unit burns the return fuel and flies home in the return mass.  They share
    # `ep_target_thrust_yr`, split to minimise launch mass, so the return unit
    # is the smaller.  Each pass flies the cheaper of that and one shared stage
    # flown home, in launch mass (see `_ep_units_kg`): with a high-Isp return
    # the shared stage usually wins.  Either way no stage that burns on the
    # return leg is left behind.  Off, the one shared stage of earlier
    # releases, one-way unless `carry_ep_home`.
    separate_ep_units:         bool  = True
    # Off, the sizing loop picks one stage or two afresh on every pass, by the
    # launch mass of that pass's loads, and can hold to one that never closes
    # while the other flies.  On, each is also solved to the end on its own and
    # the best of the three missions flies.  Where the stage is sized on the load
    # it flies (`size_ep_on_flown_load`), each has a search of its own for the
    # concentration ratio, and the better of the two flies.
    search_ep_layout:          bool  = True
    # A mission that settles over a ceiling (launch mass, feed, volume, plant)
    # is solved again at the payload that meets it, and that solve can settle a
    # hair over in turn.  Off, it is refused after three.  On, a fourth aims 1%
    # under the ceiling, the tolerance the sizing loop settles to.
    finish_settle_repairs:     bool  = True
    # Off, every flight of a programme is priced with a rig aboard, though F
    # rigs serve N flights and stay where they dig.  On, the N - F repeat
    # flights are priced without one, at the same cargo.  Cargo the freed
    # capacity could carry is not re-solved.
    model_repeat_manifest:     bool  = True
    # Off, a capped market re-picks the mix it prices after the hold is
    # engineered, so the sale can be of cargo the book never flew.  On, the
    # hold that was engineered is what sells.
    price_engineered_hold:     bool  = True

    # VOLATILE CARGO CONTAINMENT.  The pipeline sells water at every in-space
    # destination and charged nothing to keep it from subliming across a
    # four-year cruise.  That was not a rounding term: the best cislunar
    # missions run ~88% water by mass, so the commodity carrying the entire
    # result was the one flying free.  Module 3's "Volatile cargo containment"
    # row (0.05 kg/kg, sealed and shaded hold) is INCREMENTAL to the 0.15 ore
    # restraint already carried by return_structure_frac_of_payload.
    model_volatile_containment: bool = True

    # ORBITAL REFUELLING (v1.11.0).  A vehicle whose escape payload assumes
    # tanker flights has to pay for them.  Starship's own Module 3 notes field
    # has asked for this since v1.4.0, its 27 t to escape EXCEEDS its 21 t to
    # GTO precisely because it assumes refuelling, and until now its escape
    # payload was priced at one $90M launch.
    #
    # v1.12.0: the charge is real but it belongs to the ESCAPE-DIRECT scenario,
    # which is what the Module 3 note actually asked for and which this module
    # does not have.  Stage 4 reads `payload_leo_kg` / `usd_per_kg_to_leo` and
    # nothing else; the vehicle is a LEO lifter and the stack departs on its
    # own outbound stage, so no mission here is ever refuelled, and v1.11.0
    # was billing $1.08B for a capability it never used.  Setting
    # `escape_direct_launch` True re-arms it, and nothing does that yet.
    charge_tanker_flights:     bool  = True

    # Gates the tanker charge above.  Nothing sets it, because this module has
    # no escape-direct architecture to bill: it reads payload_leo_kg and
    # usd_per_kg_to_leo and nothing else.  Kept wired for the day it does.
    escape_direct_launch:      bool  = False

    # INSURANCE (v1.20.0).  OFF because the charge is IRRELEVANT rather than
    # wrong.  ⚠️  It was the ONLY cost flag here defaulting OFF until v1.22.0,
    # which put the cost of capital, mission reliability and the learning curve
    # on the same footing for the same reason; that sentence is corrected
    # rather than deleted because "the one flag that..." is exactly the kind of
    # claim this repo keeps finding outlived by a later release.  Module 3
    # prices two premiums, a $1.5M third-party liability flat and launch
    # insurance at 10% of (launch + spacecraft book value), and both are real
    # money a real programme pays.  They are not what this pipeline asks.  It
    # prices the marginal physics and hardware of moving a kilogram, on the
    # same "industrial scale, no programme overhead" framing that makes the two
    # surface delivery prices LOWER BOUNDS, and a premium is priced off an
    # underwriter's book rather than off a mass, a Delta-v or a kilowatt.  It
    # is also a second statement of a risk the model already carries
    # explicitly: `model_reliability` discounted revenue by P and charged every
    # cost in full.  ⚠️  That term is OFF by default as of v1.22.0, so the
    # sentence above no longer describes a default run; the two are now off
    # together, and turning either on restores it.
    #
    # Set True to restore both lines and to reproduce anything measured on calc
    # 1.19.2 or earlier.  `liability_cost_usd` and `launch_insurance_cost_usd`
    # stay in the CSV either way, at 0.0 when this is off, so no schema moves
    # and a run that charged them is still one column away from one that did
    # not.
    charge_insurance:          bool  = False

    # FAA PER-EVENT FEE (v1.44.0, General_Research rc-337).  Since 2025 an
    # FAA-licensed launch or reentry pays a statutory fee per event (51 U.S.C.
    # 50924): $0.25 per pound of payload, capped at $30,000, at the 2026 values
    # the FAA published (91 FR 21591).  When True, a mission flown on a US
    # vehicle pays it on the launched stack, and one returning to Earth pays it
    # again on the returned cargo.  NASA-operated vehicles fly government
    # missions outside the licence and pay nothing.  Off by default: at the cap
    # it is $60,000 a mission, under the Part 450 compliance line already
    # charged, so it moves no ranking that matters.
    charge_faa_event_fee:      bool  = False
    # The rate per pound of payload, USD.
    faa_fee_usd_per_lb:        float = 0.25
    # The cap per event, USD.
    faa_fee_cap_usd:           float = 30_000.0

    # LAUNCH ACCELERATION (v1.12.0).  Module 3's `max_accel_g` exists to
    # disqualify the kinetic launchers and was read by nothing.  Spacecraft
    # structures qualify to single-digit g and every rocket in the table is
    # 6 g or less; SpinLaunch is 10,000 g, a light-gas gun 30,000, StarTram 30.
    # 15 g leaves every real launcher untouched with margin and excludes all
    # three, which is exactly what the column was added for.
    max_payload_accel_g:       float = 15.0

    # ─── PER-ASTEROID Δv  (v1.4.0) ───────────────────────────────────────────
    # When True, each asteroid's Δv is derived from its own orbital elements
    # (semi_major_axis_au, eccentricity, inclination_deg) by the patched-conic
    # estimator in asteroid_transfer_dv_km_s.  This is what makes the ranking
    # reflect accessibility rather than composition alone.
    #
    # Set False to restore the pre-v1.4.0 behaviour, where every asteroid in
    # the catalog received the same Δv from the two `default_dv_*` fields
    # below.  Rows whose elements are missing or unusable fall back to those
    # defaults automatically either way.
    use_per_asteroid_dv:       bool  = True
    # Sanity ceiling.  Elements arriving mangled from an upstream source can
    # produce absurd transfers; anything above this is clamped rather than
    # allowed to poison the ranking.  Module 3's most expensive reference
    # segment is the 10.5 km/s main-belt transfer.
    max_dv_outbound_m_s:       float = 20_000

    # ─── Δv DEFAULTS (m/s) ───────────────────────────────────────────────────
    # Applied uniformly to every asteroid (v1.3.5, per-target Asterank Δv
    # override removed alongside the Asterank source).  All missions use
    # the Module 3 reference Δv for "average NEA" by default; edit here
    # per-run to model a specific class.
    default_dv_outbound_m_s:   float = 6_500    # avg NEA per Module 3
    default_dv_return_m_s:     float = 5_500    # propulsive return
    # (a default_mission_duration_yr constant used to sit here; nothing read
    #  it once asteroid_mission_duration_yr() began deriving duration from Δv)

    # ─── DELIVERY DESTINATION  (selects the mission architecture) ────────────
    # MUST MATCH Module 2's MINERAL_CONFIG.delivery_destination.  Module 2
    # decides what a kilogram sells for; this field decides what it costs to
    # put it there, and the two are only consistent when they agree.  A
    # mismatch is checked and warned about loudly in build_profitability_catalog.
    #
    #   "earth_surface": re-entry capsule, Earth recovery campaign, full
    #                     launch + re-entry Part 450 licence.  Cheapest return
    #                     Δv (direct entry needs no capture burn at all), but
    #                     the cargo is worth terrestrial commodity prices.
    #   "leo"           - berthed at an LEO depot.  No re-entry, so no capsule,
    #                     no recovery campaign, launch-only licence.  The most
    #                     EXPENSIVE return Δv in the model: circularising into
    #                     LEO means killing the whole arrival hyperbola.
    #   "gto"           - berthed at a refuelling depot in a 28.5 deg
    #                     geostationary transfer orbit.  Capture only BINDS the
    #                     200 km x GEO ellipse, at low perigee where Oberth
    #                     pays, like cislunar; no apogee burn and no plane
    #                     change.  See _gto_capture_dv_km_s for why none is
    #                     charged, and the arrivals that makes optimistic.
    #   "geo"           - berthed at a geostationary servicing depot.  The
    #                     only destination in the model with a customer that
    #                     exists today; MEV-1 and MEV-2 have docked with
    #                     commercial GEO satellites already.  Capture is a
    #                     SEARCH over two geometries, not one formula, and it
    #                     pays 23.44 deg of plane change that no other
    #                     destination does; see _geo_capture_dv_km_s.  The
    #                     market is narrow: a depot refuels satellites, so
    #                     the volatiles hold their value and the structural
    #                     metals lose most of theirs.
    #   "cislunar"      - berthed at an NRHO depot.  Same cost savings as LEO,
    #                     and the cheapest return Δv of the orbital options,
    #                     because capture only has to bind the orbit and the
    #                     burn takes the Oberth benefit at low perigee.
    #   "lunar_surface", landed at a Moon base.  Cislunar capture plus
    #                     2.78 km/s of NRHO→LLO→surface, all propulsive; the
    #                     Moon has no atmosphere to brake against.  Carries a
    #                     $200k/kg lander instead of a berthing adapter.
    #   "mars_surface"  - landed at a Mars base.  NOT an Earth return: the
    #                     heliocentric transfer runs from the asteroid's orbit
    #                     to Mars' (1.524 AU), so the departure burn, arrival
    #                     v_infinity and capture are all separately computed
    #                     (_asteroid_to_mars_dv_km_s).  Many NEAs have aphelia
    #                     out near Mars and are genuinely closer to it than to
    #                     Earth.  Aerocapture is available and worth several
    #                     km/s.
    #   "mars_orbit"    - berthed at a 1-sol Mars-orbit depot (250 x 33,793
    #                     km, NASA DRA 5.0).  The same heliocentric transfer
    #                     as mars_surface, stopped one leg early: capture
    #                     BINDS the ellipse rather than circularising, 0.90
    #                     km/s against 2.10, and nothing lands, so there is no
    #                     descent burn and no lander.  Berthing adapter at
    #                     $60k/kg.  Aerocapture available.
    #
    # See DELIVERY_ARCHITECTURES for what each one actually changes.
    #
    #   "solar_system"  - every one of them but Earth's surface, in one run (calc
    #                     1.52.0).  Each asteroid is tried at each hub and its row
    #                     is its best, with what it came to at the others; then
    #                     programmes are flown to all the hubs at once, in markets
    #                     they share (`economy.py`).  Reads Stage 2's
    #                     `solar_system` table, which has every hub's prices.
    delivery_destination:      str   = "earth_surface"
    # How many programmes the solar system flies, one after another, each the best
    # of what the ones before it left.  Read at `solar_system` only.  The best ratio
    # comes after a few; the rest show what each hub does as its market fills.
    economy_programmes:        int   = 40
    # How many asteroids each hub is offered: its best.  Read at `solar_system` only.
    economy_offers:            int   = 30
    # Where every hub's own finished result is, {} for the hub's name.  A solar system
    # run takes each asteroid's row from them in place of flying it to all seven again:
    # the same bytes, hours sooner.  They must be this model's, on the same catalog and
    # settings; some are flown again to check, which can miss a setting that moves only a
    # few missions.  "" flies everything.
    # Read at `solar_system` only.
    hub_results:               str   = ""
    # How much a hub grows a year while asteroids bring it all it wants: 0.05 is 5%.
    # One that gets half of it grows at half the rate, one that gets nothing stays as
    # it is, and a hub twice the size wants twice of everything.  It is averaged over
    # `programme_launch_years`, because all programmes fly in the same years, and what
    # one programme makes a hub grow by is there for the next one.  0 is a hub that
    # never grows.  An assumption, not a measurement: a hub pays the same whoever
    # brings a good, so no price makes it grow.  It lies between the US space economy
    # of 2012 to 2023, 1.3% a year after inflation (BEA, Survey of Current Business,
    # March 2025, table 1), and a forecast from $630 billion in 2023 to $1.8 trillion
    # in 2035, about 9% (World Economic Forum and McKinsey, 2024).  Read at
    # `solar_system` only.
    hub_growth_per_yr:         float = 0.05

    # ─── WHAT THE PER-ASTEROID SEARCH OPTIMISES  (v1.10.0) ───────────────────
    # Every search in this module, concentration ratio, vehicle, propellant,
    # return mode, propellant sourcing, has to rank candidate missions by
    # something, and until v1.10.0 that something was `profit_usd`.  In this
    # model revenue sits orders of magnitude below cost, so profit is very
    # nearly minus the cost, and maximising it quietly became "pick the
    # cheapest mission", while the project ranked the output by a cost/revenue
    # ratio nothing had optimised.
    #
    #   "cost_revenue_ratio"  maximise profit if any candidate is profitable,
    #                         otherwise minimise cost / revenue.  Default.
    #   "profit"              maximise profit always (pre-v1.10.0 behaviour).
    #
    # See selection_key.
    selection_objective:       str   = "cost_revenue_ratio"

    # ─── PER-ASTEROID ARCHITECTURE SEARCH  (v1.10.0) ─────────────────────────
    # The model has always chosen the launch vehicle and the propellant per
    # asteroid, by profit.  Two other mission-architecture choices were set
    # once for the whole catalog instead, whether to aerocapture, and whether
    # to make return propellant on site, even though the right answer to both
    # varies target by target and for exactly the same reasons.
    #
    # With this on, both become part of the same per-asteroid search: every
    # feasible (return mode × ISRU) combination is priced against every
    # (vehicle × propellant), and the mission that actually gets flown is the
    # most profitable one.  The two flags below stop meaning "do this" and
    # start meaning "this is available"; an option that never pays is simply
    # never chosen.
    #
    # Cost: roughly doubles Stage 4 runtime at destinations where aerocapture
    # is available, and adds a little more on water-bearing bodies where ISRU
    # is feasible.  Set False to price only the config's nominal architecture.
    optimise_architecture_per_asteroid: bool = True

    # ─── AEROCAPTURE  (return via heat shield rather than propulsive) ────────
    # Return Δv is reduced, per asteroid, from its own arrival v_infinity, 
    # but a heat-shield mass overhead is added at the rate from Module 3, and
    # that mass is hauled outbound AND pushed back through the return burn.
    # Only available where the architecture actually enters an atmosphere:
    # earth_surface (direct entry), leo (aerocapture + aerobraking) and
    # mars_surface.  Cislunar and lunar_surface ignore it; see uses_tps().
    use_aerocapture_return:    bool  = True
    # A generic SCENARIO for bodies with unusable elements, not a trajectory:
    # no arrival v-infinity, interface or end orbit stands behind it.  It
    # takes the 5,500 m/s propulsive return fallback to 1,500 m/s (floor
    # 500).  NASA ISPT's 4-5 km/s all-propulsive insertion for NEO return
    # (Aerocapture for Discovery Missions, 2010, p. 12) gives no residual
    # (GR rc-519).  Bodies with usable elements get their own saving.
    aerocapture_dv_savings_m_s: float = 4_000   # fallback only, when elements are unusable
    # TPS mass = 15% of returned payload AT AN 11 km/s EARTH ENTRY, the
    # lunar-return class.  Until calc 1.47.0 it was flat whatever the entry
    # speed, optimistic for every faster return (General_Research rc-134).
    heat_shield_frac_of_payload: float = 0.15
    # Since calc 1.47.0 an Earth entry scales it with its own speed,
    # v_e = sqrt(v_inf^2 + v_esc^2) at a 125 km interface, as
    # frac * (v_e / 11 km/s) ** 1.107.  The exponent is Dec & Braun's
    # ablative sizing tool (AIAA 2006-780, Table 2): one Apollo-shaped capsule
    # needs 8.324 cm of PICA at the stagnation point at 11 km/s and 10.873 cm
    # at 14 km/s, and at fixed geometry and material the shield's mass goes
    # with its thickness: ln(10.873 / 8.324) / ln(14 / 11) = 1.107.  Two
    # points of one design, so above 14 km/s it is an extrapolation, and a
    # mild one: radiative heating climbs faster than this there (Alpert et
    # al. 2024 size for 16.5 km/s).  A Mars aerocapture or entry keeps the
    # flat fraction: CO2 entry at 5-7 km/s is a different regime the two
    # points do not cover.  False restores the flat fraction everywhere.
    scale_tps_with_entry_speed: bool = True
    # The entry speed `heat_shield_frac_of_payload` is quoted at: 11 km/s,
    # Dec & Braun's lunar-return case.
    tps_reference_entry_km_s:   float = 11.0
    # Shield mass goes as entry speed to this power: ln(10.873 / 8.324) /
    # ln(14 / 11) from Dec & Braun's two PICA thicknesses.
    tps_entry_speed_exponent:   float = 1.107

    # ─── ISRU  (return propellant manufactured at the asteroid) ──────────────
    # Return propellant is not hauled outbound; it is electrolysed from mined
    # water.  Available only where that is physically possible, a hydrolox
    # stage at a body with a non-zero ice fraction, and the rock it takes to
    # make it is dug, timed, powered and charged like any other feed.  See
    # isru_feed_kg_per_kg_propellant.
    #
    # v1.10.0 flipped this default from False to True.  It used to be False
    # because it was a blanket switch that handed free propellant to bodies
    # with no water and to propellants nobody can synthesise; now that it is
    # gated on the chemistry and costed on the feed, denying it outright would
    # be modelling every mission as having declined an option a real programme
    # would evaluate.
    use_isru_return_propellant:    bool  = True
    # v1.32.0: making the propellant costs ENERGY and a PLANT, and both are now
    # flown.  Module 3's `isru_processing_wh_per_kg` (hydrolox 15,200 Wh/kg:
    # electrolysis and liquefaction, on top of liberating the water) is added
    # to the power plant the array is sized for, and the electrolysis and
    # liquefaction plant rides on the rig at Module 3's "ISRU propellant plant
    # throughput", costed at the rig's rate exactly as the refinery is.  A
    # propellant used as it comes (water, steam, rock) states 0.0 and pays
    # nothing here.  False restores the v1.31.0 model, in which neither existed.
    model_isru_processing:         bool  = True

    # A flat OPEX per kg of propellant made.  It was $50/kg until v1.32.0 and
    # carried no source; its comment said it paid for electrolysis,
    # liquefaction and cryo storage, which `model_isru_processing` now charges
    # as the energy and the plant they are, and it was billed on water ISRU,
    # which does none of the three.  RETIRED at 0.0, and kept so a v1.31.0 run
    # reproduces with 50.0.  The mining, hauling and water-liberation energy
    # were never in it; they are charged through the feed, the dig time and the
    # power plant.
    isru_processing_usd_per_kg:    float = 0.0

    # ─── COST AMORTISATION & FINANCIAL ───────────────────────────────────────
    # Spacecraft development NRE (~$588M for OSIRIS-REx class).  If 1, the
    # first mission carries the full NRE; raise N to spread across a fleet.
    # N = 1 is a fixed scenario setting, not an estimate of an actual
    # campaign or fleet size (GR rc-647).
    nre_amortization_missions: int   = 1
    # ─── PROGRAMME SCALE AND FLEET SIZE (v1.15.0) ────────────────────────────
    # `nre_amortization_missions` above is N, the programme size, and until
    # v1.15.0 it was an INPUT; the curve of answer-against-N was mapped by
    # re-running the entire pipeline at N = 1, 10, 100.  Three points do not
    # locate an optimum, and since v1.14.0 there IS an interior optimum to
    # locate: making market saturation see the programme's concurrent output
    # turned a monotone curve into one that comes back up.
    #
    # True searches N jointly with vehicle, propellant, return mode, propellant
    # sourcing, rendezvous apsis, power source and concentration ratio, exactly
    # as this module already requires of any architecture axis, and resolves it
    # with `selection_key` like all the others.  `nre_amortization_missions`
    # then becomes the FLOOR of the search rather than the answer.
    #
    # ⚠️  DEFAULT TRUE as of v1.17.0, and this is STILL the one axis in the
    # module that is not a correction.  Everything else on the "stopped giving
    # away" list fixes something the model was getting free; this one changes
    # the QUESTION, from "the best single mission to this rock at N missions"
    # to "the best programme built around it", sizing the fleet, the schedule
    # and N together.  Two different answers to two different questions, and
    # the flag is how you say which you are asking.
    #
    # ⚠️  READ THIS BEFORE QUOTING ANY OLDER TABLE.  Almost every table in
    # versions.md older than calc 1.17.0 is N = 1, so a default run no longer
    # reproduces them; set this False to do that.  This comment
    # used to argue the flip would "silently retire every committed figure at
    # once with no way to reproduce them", and the second half of that was the
    # real objection: the two settings had never been measured side by side on
    # the real population, so OFF was the only anchor anyone had.
    #
    # That is no longer true.  The full cislunar 2x2 was measured on the full
    # 1.55 M-row catalog on 2026-08-11 (calc 1.16.0) and is in versions.md, and
    # the OFF cells reproduce their committed values exactly: 26.7863x raw and
    # 20.5895x beneficiated, both unmoved across four releases.  The N = 1
    # answer is now a recorded measurement rather than a thing you would lose.
    #
    # It is NOT free.  Measured at 2.98x runtime on the full raw cislunar cell
    # on calc 1.16.0 (1,307 s -> 3,890 s); on 1.17.7 it is 1.71x (733 s ->
    # 1,253 s), which was the measured cell every banner quoting this ratio
    # read it from (economicspace's run_times.py holds the current ones).  The
    # cost is real because the 2-D (F, W) search prices 40
    # programmes per surviving candidate against the 1-D ladder's 8.  The
    # sample this release was developed on predicted 1.10x, and v1.15.0's
    # 1-D ladder measured 1.51x; neither carries over.
    #
    # ✅  THE KNOWN GAP THIS COMMENT USED TO DESCRIBE IS CLOSED IN v1.16.0 by
    # `model_programme_calendar` below.  It read: the fleet is only ever the
    # MINIMUM that can fly N missions, because a programme of F ships flying
    # `trips` campaigns each spans `trips × mission_duration` of calendar and
    # nothing charged for it, so buying a second ship only ever added market
    # saturation, and F never wanted to exceed ceil(N / trips).  Fleet size was
    # a one-sided decision.  It is now two-sided, and the search is
    # two-dimensional over (F, W) rather than a ladder over F.
    optimise_programme_scale:  bool  = True
    # Upper bound on the fleet search.  Not a physical limit; it is where the
    # ladder stops.  Market saturation lowers marginal revenue as concurrent
    # output grows, but surplus sold at a constant positive price can leave the
    # objective improving at every fleet size, so an interior optimum is not
    # promised; this exists so such a body cannot run the ladder forever.
    # `build_profitability_catalog` reports how often the winner landed ON this
    # bound, which is the signal that it is binding rather than bounding, and
    # a cap-sensitivity check is what shows an optimum is interior.
    max_fleet_ships:           int   = 64
    # Points in the coarse geometric sweep over fleet size, before the
    # refinement pass.  Same idiom and same reason as
    # `concentration_search_steps`: geometric so the cheap end is sampled as
    # finely as the expensive end, endpoints always evaluated, one refinement
    # pass around the winner.
    programme_search_steps:    int   = 8
    # What that refinement pass prices: every fleet size between the rungs on
    # either side of the best one, so the fleet reported is the best of its
    # bracket and not one the ladder happened to hold.  False is the pass before
    # calc 1.51.0, to the bit: the winner's two neighbours and the two geometric
    # middles, at most four sizes.
    refine_every_fleet_size:   bool  = True
    # v1.15.0.  A rig wears out on DUTY CYCLES as well as on a calendar.
    # "Mining rig service life" is 15 years and this module turned it into a
    # mission count by dividing by the stay, so at a short stay one rig served
    # 12 consecutive campaigns; a bound derived entirely from a figure about
    # not corroding.  Module 3 v1.12.0's "Mining rig maximum trips" is the
    # missing half; `rig_trips_per_ship` takes the min of the two.  False
    # restores the calendar-only cap and reproduces 1.14.2 exactly.
    model_rig_trip_limit:      bool  = True
    # ─── PROGRAMME CALENDAR TIME (v1.16.0) ───────────────────────────────────
    # A programme takes YEARS, and until v1.16.0 it took none of them.  WACC
    # compounds each mission's up-front costs over `mission_duration_yr` and
    # stops, which is right for one mission and wrong for a programme: the bus
    # NRE, the autonomy NRE and the rig are bought ONCE, at t = 0, and then
    # amortised across W campaigns that a single rig can only fly one after
    # another.  Those three lines are carried across the whole programme span
    # and were being compounded over one mission's worth of it.
    #
    # True charges the difference; see `programme_calendar_multipliers` for
    # the derivation and for why the rig's salvage credit is compounded the
    # OTHER way.  Exactly 1.0 at W = 1, so every single-mission figure in this
    # project is untouched, which is every committed figure except the
    # N = 10 / N = 100 curve.
    #
    # It also makes the programme search two-dimensional.  Campaigns-per-ship
    # was not previously a decision, every lever improved with N, so the
    # optimum was always the top of a fleet band, and the calendar charge is
    # the term that pushes back.  See `programme_options`.
    #
    # False restores 1.15.0 exactly: the calendar multipliers become 1.0, the
    # fleet ladder goes back to one dimension at N = F × trips, and
    # `missions_sharing_rig` goes back to `min(N, trips)`.
    model_programme_calendar:  bool  = True
    # Share of the NRE line already paid for inside the per-kg recurring
    # hardware rate.  If the Module 3 recurring bracket ($100k-$1M/kg) came
    # from regressions on total program cost it would carry a development
    # component, and charging the full OSIRIS-REx $588.5M NRE on top would
    # double-book it.  But spacecost says that bracket has no registered
    # source (it once named NICM and SSCM, neither readable), so 0.30 is a
    # SCENARIO with no derivation (GR rc-518, rc-517).  Set to 0.0 to
    # restore the pre-v1.4.0 behaviour and book both in full.
    nre_recurring_overlap_fraction: float = 0.30
    # COST OF CAPITAL.  Time-value of money: compound up-front costs over
    # mission_duration_yr, bucketed so an end-of-mission line is not inflated
    # by the whole duration.  The rate is Module 3's "Cost of capital (WACC)"
    # row (0.10), not a field here.
    #
    # ⚠️  DEFAULT FALSE as of v1.22.0, and it is the same scope objection as
    # insurance and the learning curve: a discount rate is a statement about
    # whose money this is, and this module does not know.  It prices the
    # marginal physics and hardware of moving a kilogram; 10% compounded over a
    # 5-to-12-year mission is a financing assumption layered on top of that,
    # and it is a LARGE one -- an up-front line is worth roughly twice its face
    # value under it, which is the multiplier v1.20.0 measured on the insurance
    # premium and it applies to every up-front line in the cascade.
    #
    # Two consequences worth knowing before you flip it back:
    #   • it also silences `model_programme_calendar`, whose multipliers are
    #     both exactly 1.0 at wacc = 0 by construction, so the programme's
    #     calendar charge goes with it.  That term IS the time-value of a
    #     programme's span; there is nothing left of it at a zero rate.
    #   • it removes the only term that penalises a long mission for being
    #     long in MONEY.  Duration still binds through the dig, the windows,
    #     the rig's life and `max_mission_duration_yr`, all of which are
    #     physical.
    apply_wacc_compounding:    bool  = False

    # Flat contingency on the whole cost cascade, applied after every other
    # line and before WACC.  0.20 is at or below what NASA missions have
    # actually grown: 12 of the 13 CADRe missions spent as much as or more
    # than the reserves they held at PDR (Whitley & Shinn 2012, NTRS
    # 20120002314), and prior studies put average cost growth at 23-77% (NRC
    # 2010, Controlling Cost Growth of NASA Earth and Space Science Missions).
    contingency_fraction:      float = 0.20

    # ─── VEHICLE / PROPELLANT SELECTION ──────────────────────────────────────
    # None = use everything operational; set lists to restrict candidates.
    candidate_vehicles:        Optional[List[str]] = None
    candidate_propellants:     Optional[List[str]] = None  # and the same, for propellants

    # False admits Stage 3's development and concept rows.  That is where the
    # 10,000 g launchers live, and max_payload_accel_g is what keeps them out
    # once they are admitted.
    operational_vehicles_only: bool = True
    # Land on the Moon or Mars with a rocket engine, which needs its own fuel
    # carried from Earth all the way round (MMH / NTO off Stage 3's table).  An ion
    # engine pushes with a few newtons and cannot hold up tonnes of cargo.  Off
    # lands on the engine of the cruise, whatever it is, as calc 1.51.0.
    land_on_rockets:           bool  = True
    # How much of what enters the air of Mars is cargo on the ground.  0.30 is what
    # NASA's two big rovers managed, and what the price of goods sent from Earth is
    # worked out with (spacecost's MARS_LANDED_MASS_FRACTION), so both land alike.
    # 0 lands the cargo on its heat shield and 800 m/s of rocket fuel instead, which
    # is about twice as good as anything flown.  Read with `land_on_rockets`.
    mars_landed_fraction:      float = 0.30
    # What a kilogram of the rest costs, the shell, parachute and descent stage that
    # are thrown away: spacecost's own mix of the three (ENTRY_SYSTEM_USD_PER_KG).
    mars_entry_system_usd_per_kg: float = 49_976.0

    # ─── FUEL DEPOTS  (calc 1.52.0) ──────────────────────────────────────────
    # A depot in low orbit.  A ship is put together and filled there by up to this
    # many launches, so it can leave heavier than one rocket lifts.  The search
    # fills it with 1, 2, 4 and so on, and a mission pays for the launches it needs:
    # each after the first costs a handover and a launch licence.  1 is one launch a
    # ship, as calc 1.51.0.  The limit is a SCENARIO: nobody has done it at this
    # size, and NASA's plan for people on Mars puts 7 to 12 heavy launches together
    # (SP-2009-566).  Only rockets no other one beats are used for this, one that
    # lifts as much, has the room and costs no more a kilogram.
    max_launches_per_ship:     int   = 8
    # A ship filled by several launches has a hold in as many pieces, one from each,
    # joined in orbit as the space station's modules were.  Off, the hold comes up in
    # one piece whatever the ship weighs.  Only a ship that stays in orbit: one that
    # lands, or brakes in the air, needs its hold whole behind one shield.
    hold_in_pieces:            bool  = True
    # How much of a rocket's fairing a piece of the hold may take, beside the ship.
    # A JUDGEMENT with no source, the model's since calc 1.0.
    hold_fairing_share:        float = 0.25
    # A depot where the cargo is delivered.  The ship is refitted and refuelled
    # there and flies again, instead of a new one being built for every trip.  Its
    # fuel, tanks, engine and arrays are bought new and pay what goods from Earth pay
    # to get there.  Orbits only: a lander does not fly again, and nor does a ship
    # that brakes in the air.  Off builds a ship for every trip, as calc 1.51.0.
    reuse_ships:               bool  = True
    # How many years of flying a ship is good for.  The oldest parts of the Space
    # Station were built for 15 years and have been shown good for 30 (NASA OIG
    # IG-24-020), and they were looked after by people.
    ship_life_yr:              float = 30.0
    # What getting a ship ready again costs, as a share of a new one.  A SCENARIO:
    # SpaceX says under a tenth for a Falcon 9 booster, and nobody has refitted a
    # cargo ship in orbit.
    ship_refit_fraction:       float = 0.10
    # How long it takes.  A SCENARIO.
    ship_turnaround_yr:        float = 0.5
    # RIGS ONE AFTER ANOTHER.  How many years a programme may go on sending ships.  A
    # rig wears out after 5 loads or 15 years, and until calc 1.52.0 the programme
    # ended with it: a bigger one flew more rigs at the same time, into the same
    # year's market.  This lets the next rig take over.  30 years is what the Space
    # Shuttle flew.  0 ends a programme with its first rigs, as calc 1.51.0.
    programme_launch_years:    float = 30.0

    # Who has to be able to book the rocket.  "any" flies every one that flies,
    # including NASA's SLS and rockets whose last flights are sold.  "on_sale"
    # drops those two kinds.  "open" also drops the ones a buyer needs the right
    # nationality for, which is most of China's and Russia's.
    vehicle_access:            str   = "on_sale"
    # v1.11.0.  Module 3 v1.9.0 grew the propellant table from 7 rows to 40,
    # and 17 of the additions are development or concept hardware: nuclear
    # thermal, VASIMR, fusion, an Orion pulse drive.  Left ungated, a search
    # that maximises profit flies every asteroid on the Orion drive.  This
    # mirrors `operational_vehicles_only` exactly: True keeps the search to
    # propellants that have actually moved a spacecraft, and those that
    # `allow_development_hardware` adds.  Retired rows (mercury ion) are excluded
    # either way.
    operational_propellants_only: bool = True

    # ─── DISPLAY ─────────────────────────────────────────────────────────────
    top_n_preview:             int = 20   # rows in the printed top-N ranking
    # Cap on rows evaluated.  0 = evaluate every row, and that is the default
    # as of v1.13.0.
    #
    # It used to default to 5,000, which silently truncated any real run: Stage
    # 1 v1.1.0 can hand this module ~1.55 M asteroids and the old default threw
    # away 99.7% of them without the word "cap" appearing anywhere except one
    # line of stdout.  A cap is a thing you ask for when you want a fast
    # preview, not something a full pipeline run should discover it inherited.
    #
    # ⚠️  Budget before setting this to 0 on a big catalog.  MEASURED
    # 2026-12-19 at cislunar, six physical cores / 12 workers, calc 1.49.10
    # with Stage 4 in Rust and the catalog cache on, on the full
    # 1,596,882-row catalog (run12):
    #     raw, N = 1             418 s     789,182 evaluable rows
    #     raw, searched          445 s
    #     beneficiated, N = 1  1,767 s     803,331 evaluable rows
    #     beneficiated+search  2,052 s     <- BOTH DEFAULT ON since v1.17.0
    # ⚠️  Do NOT read cislunar as the cheapest destination to run: it is the
    # second cheapest.  `lunar_surface` takes 0.73-0.88x these figures and the
    # other six 1.20-2.40x.  All thirty-two cells are in
    # economicspace's run_times.py and README.md; the figures above are that
    # table's cislunar row.
    #
    # ⚠️  DO NOT BUDGET BY SCALING A SMALL RUN.  Scaling a 20,000-row sample
    # predicted 2.2 h for a raw run that took 42 minutes -- a 3.1x
    # overestimate.  Fixed costs (worker startup, loading the catalog)
    # dominate a small run, and parallel efficiency is much better on a large
    # one, so per-row cost falls sharply with size.  It is not linear.
    #
    # ⚠️  And it misses in BOTH directions: the beneficiated cell sat here as
    # "~2.2 h ESTIMATED" from that same sample's 3.12x ratio, and measured
    # 10.6 h on calc 1.14.0 -- 4.8x the other way.  versions.md's sampling rule
    # is the general statement; the four numbers above are measurements.
    eval_row_cap:              int = 0

    # HOW a cap selects its rows.  Only consulted when eval_row_cap > 0.
    #   "stride", take every Nth row across the whole sorted catalog
    #   "head"   - take the first N rows (the pre-v1.13.0 behaviour)
    #
    # Stride is the default because the catalog reaches this module sorted by
    # semi-major axis, so `head` was never a sample of the catalog; it was the
    # innermost N bodies of it.  At eval_row_cap = 5,000 against a 1.55 M-row
    # catalog that is everything inside roughly 2.1 AU: no outer belt, no
    # Hildas, no Trojans, and a spectral mix skewed hard to S-complex.  Every
    # "quick check before the full run" was being made on a population that
    # does not resemble the full run.
    #
    # Stride keeps the cap deterministic (no RNG, no seed to record) and keeps
    # tied-row ordering stable, which the parallel path depends on -- see the
    # `imap` note about pandas' non-stable quicksort in v1.10.1.
    eval_row_sampling:         str = "stride"

    # ─── PARALLEL EVALUATION  (v1.10.1) ──────────────────────────────────────
    # Every asteroid is evaluated independently of every other one, so the main
    # loop is embarrassingly parallel -- and until v1.10.1 it ran on a single
    # core regardless of the machine.  A full beneficiated destination took
    # ~2,120 s that way on twelve idle threads.
    #
    #   0  - auto.  One worker per logical CPU, scaled down when there are too
    #        few asteroids to repay the spawn cost (no fork on Windows, so each
    #        worker is a fresh interpreter plus a pandas import).
    #   1  - force the serial path.  Use it to profile, or when an outer
    #        harness already runs one process per destination and the cores are
    #        spoken for.
    #  >1  - exactly that many workers, clamped to the CPU count.
    #
    # The answer does not depend on this setting.  Chunks are consumed in
    # submission order, so the result list -- and therefore the output CSV,
    # including the order of any profit_usd ties -- is what the serial loop
    # produced.  That was checked rather than assumed, two ways:
    #   • serial and parallel run over the same rows, CSVs compared by sha256
    #     -- cislunar beneficiated (1,200 and 6,000 rows), earth_surface raw
    #     (4,000 rows, 10 workers), mars_surface beneficiated (2,500 rows,
    #     8 workers, so the separate heliocentric transfer is exercised too).
    #     Byte-identical, all three.
    #   • the full catalog through master.py reproduced the committed table
    #     exactly: cislunar 22.9336x beneficiated (7753, B, 5.405x) and
    #     31.8269x raw.
    # If you change anything in the search, re-run the first of those before
    # trusting a parallel number.
    parallel_workers:          int = 0

    # Skip (vehicle × propellant × return mode × propellant sourcing) candidates
    # that provably cannot close their mass budget, instead of proving it again
    # inside the sizing loop for every power source and every concentration
    # ratio.  See `_combo_can_close` for why this is exact rather than a
    # heuristic: it is the loop's OWN first iteration, evaluated in closed form.
    #
    # The answer does not depend on this setting.  A candidate it prunes is one
    # `max_return_payload_kg` would have reported infeasible on entry, so there
    # is no mission behind it to lose: measured on 68,136 (combo × dv × ISRU)
    # tuples across both settings at cislunar, zero of the pruned candidates
    # produced a result when solved in full.
    #
    # Turn it OFF to check that claim on a population this repo has not tried,
    # or to profile the unpruned search.  Do not turn it off because a number
    # looks wrong; if pruning ever changes an output, that is a BUG in the
    # pre-filter and the two builds should be diffed column by column.
    prune_infeasible_combos:   bool = True

    # Skip a (vehicle × propellant × return mode × propellant sourcing × power
    # source) combo whose best possible result cannot beat the body's best so
    # far (v1.41.0).  `_combo_key_bound` prices a ceiling on what the combo can
    # earn and a floor on what it must cost, over every concentration ratio,
    # repair and programme rung, and a result only ever replaces the incumbent
    # on a strictly better key, so a skipped combo had nothing to offer.  On
    # stride samples it skipped 57-60% of combos at every destination tried and
    # ran 2.3-3.1x faster; a sample does not predict a full cell.
    #
    # The answer does not depend on this setting, PROVIDED the bound is
    # admissible, and that is a proof rather than a measurement: a floor that
    # is occasionally too high drops a winner without changing the row count,
    # and a 120-row hash did not see one 1.6x too high.  `verify.py` check 8
    # asserts the bound on every solve and every rung and must catch a planted
    # one; check 2 diffs this on and off.  It switches itself off when
    # `apply_wacc_compounding` is on, which its proof does not cover.  Turn it
    # off to check that claim, or to profile the full search.
    prune_dominated_combos:    bool = True

    # Skip the market-capped sale of a programme rung that cannot beat the
    # ladder's best rung so far (v1.42.0).  The rung's cost is priced exactly
    # and its revenue at `_rung_gross_ceiling`, the most any market-capped
    # sale of the mission can fetch, and a rung replaces the ladder's best only
    # on a strictly better key, so a skipped rung had nothing to offer.  Acts
    # under `capacity_cap` on a searched programme only, and only on a rung
    # whose ceilings bind, so where none binds (earth_surface) it neither
    # saves nor costs anything.
    #
    # The answer does not depend on this setting, PROVIDED the ceiling is
    # admissible, which is a proof in that function's docstring.  `verify.py`
    # check 8 holds every capped sale to it and must catch a planted one;
    # check 2 diffs this on and off.  Turn it off to check that claim, or to
    # profile the full ladder.
    prune_dominated_rungs:     bool = True

    # ─── PIPELINE VERSION ────────────────────────────────────────────────────
    # Stamped into every output CSV, and the only way to tell which code
    # produced a given catalog.  BUMP IT when a change moves any number a run
    # produces.  The rule is ONE-DIRECTIONAL: changing a number means bumping,
    # and a bump does NOT mean a number changed, which is why nothing may read
    # a version as evidence that a result moved.
    # THE CHANGELOG IS versions.md, NOT THIS COMMENT.  It used to be 1,328 lines
    # of release notes sitting right here, a second copy of a record versions.md
    # already held, which is the documentation form of the defect this project
    # keeps cataloguing; it was also what the dashboard rendered as this field's
    # help text, because ui_meta scrapes a field's comment block.  Moved out on
    # 2026-09-02.  Two places to write, neither of them here:
    #     versions.md > Releases            what the release did, and what it
    #                                       measured to say so
    #     versions.md > Module changelogs   this module's own stamp-by-stamp
    #                                       record: Stage 4 changelog
    pipeline_version: str = "1.52.0"
