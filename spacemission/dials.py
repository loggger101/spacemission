# -*- coding: utf-8 -*-
"""How a person should be offered the settings: which matter, and within what limits.

Data for a screen, read by economicspace's dashboard.  The settings, their
defaults and their help text are `settings.py`'s; the model reads nothing here,
so a limit below bounds a control and never a run.

`GROUPS` is the front page, in order: a title, what the group decides, and its
settings.  Everything on it is a shortcut to a setting that moves results, not
a separate one.  The order follows CLAUDE.md: the run-size settings, the
architecture search, and then the corrections, which are not options.

`tests/test_dials.py` holds every name here to a setting that exists, and every
default to the limits and choices it is offered.
"""

# Files and folders: real settings, but plumbing and not assumptions, so a
# screen keeps them apart and `check_docs.py` asks for no help text on one.
PATHS = ("input_dir", "output_dir", "transportation_subdir", "asteroid_catalog_file",
         "composition_file", "mineral_catalog_file", "launch_vehicles_file",
         "propellants_file", "delta_v_segments_file", "operational_costs_file",
         "output_filename")

# The settings with a fixed set of values.  None: the values are not here to
# list, and the comment says who has them.
CHOICES = {
    "delivery_destination": None,          # calc.DESTINATIONS
    "vehicle_access": ["any", "on_sale", "open"],
    "market_model": None,                  # calc.MARKET_MODELS
    "selection_objective": ["cost_revenue_ratio", "profit"],
    # Only consulted when eval_row_cap > 0.  "stride" samples the whole
    # catalog; "head" takes the innermost N bodies, which is what a cap did
    # before calc v1.13.0 and is kept so an old run can be reproduced.
    "eval_row_sampling": ["stride", "head"],
    "candidate_vehicles": None,            # Stage 3's launch_vehicles.csv
    "candidate_propellants": None,         # Stage 3's propellants.csv
}

# (lowest, highest, step), where a guess from the default would be wrong or a
# bad value wastes a 20-minute run.
BOUNDS = {
    # Must reach the full catalog, 1.6 million rows, otherwise the slider itself becomes a
    # cap the user cannot see past.
    "eval_row_cap":                      (0, 2_000_000, 500),
    # 0 = auto.  The upper bound is deliberately generous rather than
    # os.cpu_count(): calc clamps to the real CPU count anyway, and pinning the
    # slider to this machine would bake a host detail into a config the UI
    # writes to ui_run_config.json and users copy between machines.
    "parallel_workers":                  (0, 64, 1),
    "top_n_preview":                     (1, 200, 1),

    "mining_hardware_kg":                (0.0, 100_000.0, 100.0),
    "rig_size_min_kg":                   (1.0, 100_000.0, 100.0),
    "rig_size_max_kg":                   (1.0, 100_000.0, 100.0),
    "rig_size_narrowing_rounds":         (0, 5, 1),
    "load_search_rounds":                (0, 8, 1),
    "max_launches_per_ship":             (1, 32, 1),
    "hold_fairing_share":                (0.0, 1.0, 0.01),
    "hold_bag_m3":                       (0.0, 2_000.0, 10.0),
    "ship_life_yr":                      (0.0, 100.0, 1.0),
    "ship_refit_fraction":               (0.0, 1.0, 0.01),
    "ship_turnaround_yr":                (0.0, 10.0, 0.1),
    "programme_launch_years":            (0.0, 100.0, 1.0),
    "return_vehicle_dry_kg":             (0.0, 50_000.0, 50.0),
    "return_structure_frac_of_payload":  (0.0, 3.0, 0.01),
    "max_mining_fraction":               (0.0, 1.0, 0.01),
    "mining_rate_kg_per_day_per_kg_rig": (0.0, 10.0, 0.01),
    "max_mining_duration_yr":            (0.0, 50.0, 0.25),
    "station_keeping_floor_yr":          (0.0, 10.0, 0.05),

    "beneficiation_recovery":            (0.0, 1.0, 0.01),
    "max_concentration_ratio":           (1.0, 1_000.0, 1.0),
    "concentration_search_steps":        (2, 40, 1),
    "concentration_narrowing_rounds":    (0, 12, 1),

    "ep_target_thrust_yr":               (0.1, 30.0, 0.25),
    "burn_time_min_yr":                  (0.1, 30.0, 0.25),
    "burn_time_max_yr":                  (0.1, 30.0, 0.25),
    "reactor_fixed_kg":                  (0.0, 10_000.0, 10.0),
    "reactor_kg_per_kw":                 (0.0, 1_000.0, 1.0),
    "reactor_usd_per_w":                 (0.0, 1_000_000.0, 500.0),
    "max_mission_duration_yr":           (1.0, 100.0, 1.0),
    "learning_curve_rate":               (0.5, 1.0, 0.01),
    "demand_elasticity":                 (0.05, 5.0, 0.05),
    "surplus_price_fraction":            (0.0, 1.0, 0.05),

    "max_dv_outbound_m_s":               (1_000.0, 60_000.0, 500.0),
    "default_dv_outbound_m_s":           (0.0, 30_000.0, 100.0),
    "default_dv_return_m_s":             (0.0, 30_000.0, 100.0),
    "aerocapture_dv_savings_m_s":        (0.0, 15_000.0, 100.0),
    "heat_shield_frac_of_payload":       (0.0, 2.0, 0.01),
    "mars_landed_fraction":              (0.0, 1.0, 0.01),
    "mars_entry_system_usd_per_kg":      (0.0, 1_000_000.0, 1_000.0),
    "tps_reference_entry_km_s":          (5.0, 20.0, 0.1),
    "tps_entry_speed_exponent":          (0.0, 5.0, 0.01),

    "isru_processing_usd_per_kg":        (0.0, 100_000.0, 10.0),
    "rtg_max_power_w":                   (0.0, 1_000_000.0, 500.0),
    "nre_amortization_missions":         (1, 1_000, 1),
    "economy_programmes":                (1, 200, 1),
    "economy_offers":                    (1, 500, 5),
    "max_fleet_ships":                   (1, 500, 1),
    "programme_search_steps":            (2, 40, 1),
    "nre_recurring_overlap_fraction":    (0.0, 1.0, 0.05),
    "contingency_fraction":              (0.0, 2.0, 0.05),
}

GROUPS = [
    (
        "Run size",
        "What this run costs you in wall-clock time. Every cap here means "
        "UNLIMITED at 0. The catalog hands Stage 4 about 1.6 million asteroids, so "
        "these are not minor dials: a full beneficiated destination goes from "
        "minutes to hours. Cap the rows to sanity-check a config change first, "
        "and note that calc v1.13.0 makes a capped run an evenly-spaced sample "
        "of the whole belt rather than the innermost N bodies.",
        [
            "eval_row_cap",
            "eval_row_sampling",
            "concentration_search_steps",
            "concentration_narrowing_rounds",
            "parallel_workers",
        ],
    ),
    (
        "The big levers",
        "The five settings that change what question the run is answering. "
        "`optimise_programme_scale` is the newest and the sharpest: OFF, a run "
        "answers \"the best single mission to this rock at N missions\"; ON, it "
        "answers \"the best programme built around it\", sizing the fleet, the "
        "schedule and N together. Almost every figure in the older release "
        "notes was measured OFF at N = 1, so turning it on does not make them "
        "wrong; it changes the question. ⚠️  BOTH IT AND `use_beneficiation` "
        "DEFAULT ON as of calc v1.17.0, so a default run is no longer any of "
        "those figures; set both False to reproduce them. README's Results "
        "has all four combinations as they are measured now. Programme size "
        "is comparatively cheap because it touches nothing in the mass "
        "cascade: the rocket equation, the power fixed point and the "
        "concentration sweep are solved once per candidate and every "
        "programme is priced off the result, but it is not free.",
        [
            "use_beneficiation",
            "nre_amortization_missions",
            "optimise_programme_scale",
            "selection_objective",
            "optimise_architecture_per_asteroid",
            "search_rig_size",
            "search_burn_time",
            "search_load",
        ],
    ),
    (
        "Programme scale and fleet size",
        "The dials behind `optimise_programme_scale` in the group above. One rig "
        "serves `min(service life / stay, maximum trips)` missions back to back, "
        "so a programme of N needs ceil(N / that) rigs and that many payloads "
        "hit the market at once. Since v1.16.0 that is no longer the only thing "
        "pushing back on scale: `model_programme_calendar` charges the calendar "
        "the programme actually spans, and a programme that flies more campaigns "
        "per ship carries its NRE and its rig for longer before they sell "
        "anything. So the search is two-dimensional: a ladder over the FLEET, "
        "and every campaigns-per-ship value enumerated exhaustively, because "
        "there are at most a handful of them. "
        "`max_fleet_ships` bounds the ladder, if rows pile up against it the "
        "run says so, and it means those payloads have no finite market rather "
        "than that bigger is better. `model_rig_trip_limit` and "
        "`model_programme_calendar` are corrections rather than options, a rig "
        "wears out on duty cycles as well as on a calendar, and a programme "
        "takes years, and they sit here because between them they set the trip "
        "life and the schedule this whole search is built on. Both are inert at "
        "N = 1.",
        [
            "max_fleet_ships",
            "programme_search_steps",
            "refine_every_fleet_size",
            "model_rig_trip_limit",
            "model_programme_calendar",
        ],
    ),
    (
        "What the asteroid is made of",
        "Every asteroid has a type, and the catalog says which minerals that "
        "type holds. `model_full_makeup` (calc v1.52.0) reads all of them, "
        "adding up to the whole asteroid, and every mineral has its elements. "
        "Off, the detailed list before it leaves up to 40% of a type as rock "
        "with no name. The breakdown is of the type and not of the one "
        "asteroid: nobody has been to nearly all of them. `refine_rock` also "
        "tries melting the rock for its oxygen and metals. It is off because it "
        "never paid at the published plant: water and native metal sell into "
        "the same markets and only need digging.",
        [
            "model_mineral_phases",
            "model_detailed_phases",
            "model_full_makeup",
            "model_refinery",
            "refine_rock",
        ],
    ),
    (
        "Fuel depots, and ships that fly again",
        "Since calc v1.52.0. A ship can be put together and filled in low orbit "
        "by several launches, so it leaves heavier than one rocket can lift, "
        "with a hold in as many pieces. "
        "Where the cargo is sold in orbit, the ship is refitted and refuelled "
        "there and flies again, and its fuel pays what any goods from Earth pay "
        "to get there. And a programme goes on when its first rig wears out: the "
        "next one takes over, for as many years as you let it launch. With no "
        "interest charged on money tied up for decades, longer always looks "
        "better, so `programme_launch_years` is a limit and not an optimum. The "
        "ship's life, the cost of a refit and its length are scenarios. For the "
        "model before all this set `max_launches_per_ship` and "
        "`programme_launch_years` to 1 and 0, and turn "
        "`reuse_ships` off.",
        [
            "max_launches_per_ship",
            "hold_in_pieces",
            "hold_fairing_share",
            "hold_bag_m3",
            "reuse_ships",
            "ship_life_yr",
            "ship_refit_fraction",
            "ship_turnaround_yr",
            "programme_launch_years",
        ],
    ),
    (
        "Market model: what a kilogram sells for, and how much of it",
        "⚠️  THE ONLY THING THAT PUSHES BACK ON PROGRAMME SIZE. N improves "
        "several levers at once (NRE/N, autonomy NRE/N, the rig's share, and "
        "-- when they are switched on -- the learning curve and reliability "
        "growth) and this is the one that pushes the other way. Remove it and "
        "the objective is monotone in N, so the search reports where the "
        "ladder stopped rather than an optimum. "
        "`capacity_cap` is the v1.21.0 default: prices are CONSTANT at any "
        "volume and what bounds a programme is a hard kg/yr ceiling per "
        "commodity, from Stage 2's `annual_market_kg`. Everything inside the "
        "ceiling sells at full price, and the payload knapsack sees the "
        "ceilings: a load that caps out on iron spends the freed hold space "
        "on whatever is next most valuable. A bigger fleet delivers more "
        "often, so each delivery gets a shorter accumulation window, and past "
        "the point where the ceilings bind another ship adds its full cost "
        "and only part of its revenue. "
        "⚠️  WHAT HAPPENS PAST A CEILING IS THE TWO DIALS BELOW, and since "
        "v1.22.0 the answer is that it SELLS, at half price. Set "
        "`sell_surplus_at_discount` False for v1.21.0's hard wall, which is "
        "what the whole 2026-09 campaign was measured on. It does not unbound "
        "the programme: the marginal kilogram past a ceiling is worth "
        "strictly less than the one before it, which is what makes the "
        "objective turn over. In a CONCENTRATED load it also changes what the "
        "ship carries, because every phase enters the knapsack twice, at full "
        "price up to its ceiling and at the discount above it. "
        "`single_mission` pins N = 1 with no ceiling at all, which is the "
        "question almost every figure in the older release notes was "
        "answering. `elasticity` is the v1.14.0 demand curve. It reproduced "
        "every figure from v1.14.0 to v1.20.0 exactly until calc "
        "v1.21.1 gave the composition residual the ceiling it was "
        "already priced against and moved the two raw cells. "
        "`demand_elasticity` is read only in that mode. `unbounded` is a "
        "DIAGNOSTIC and the run says so. ⚠️  At `earth_surface` the ceilings "
        "are terrestrial production (10¹²-10¹⁵ kg/yr) and never bind, so that "
        "destination stays monotone in N whichever model is chosen.",
        [
            "market_model",
            "demand_elasticity",
            "sell_surplus_at_discount",
            "surplus_price_fraction",
            "surplus_price_curve",
        ],
    ),
    (
        "Architecture availability",
        "Since v1.10.0 these mean *available*, not *mandatory*. The "
        "per-asteroid search decides whether to use them. "
        "`operational_propellants_only` is the gate on Stage 3's "
        "propellant table: leave it ON. `allow_development_hardware` adds what "
        "is being built and has not flown; turning the first off adds pure "
        "concepts too.",
        [
            "use_aerocapture_return",
            "land_on_rockets",
            "mars_landed_fraction",
            "use_isru_return_propellant",
            "use_per_asteroid_dv",
            "vehicle_access",
            "operational_vehicles_only",
            "operational_propellants_only",
            "allow_rtg_power",
            "allow_development_hardware",
        ],
    ),
    (
        "Hopeless candidates (v1.14.1)",
        "⚠️  Leave this ON. Roughly **76% of the (vehicle × propellant × return "
        "mode × propellant sourcing) candidates the search generates cannot "
        "close their mass budget at all**; they are not bad missions, they are "
        "not missions. Before v1.14.1 each one paid the full sizing prologue to "
        "be told so, once per power source and once per point of the "
        "concentration sweep: up to eighteen times for the same dead candidate. "
        "Skipping them makes the search 1.5-1.7× faster and changes NO output, "
        "because the test is the sizing loop's own first iteration in closed "
        "form, and that iteration is the most optimistic one it will ever take. "
        "Turn it OFF only to reproduce the v1.14.0 search, or to check the "
        "pruner on a population nobody has tried, if an output ever moves, "
        "that is a bug in the pre-filter, not a result. The run log prints how "
        "much it is actually removing; a rate near 0% or near 100% is worth "
        "investigating either way. Since v1.41.0 a second pruner skips the "
        "candidates that can close but provably cannot beat the body's best "
        "mission so far; it changes no output either, and leave it ON for "
        "the same reason. Since v1.42.0 a third skips the market-capped sale "
        "of a programme size that provably cannot beat the best size found "
        "so far for that mission, with the same guarantee.",
        [
            "prune_infeasible_combos",
            "prune_dominated_combos",
            "prune_dominated_rungs",
        ],
    ),
    (
        "The corrections",
        "⚠️  These default ON and each one moved every number. They are "
        "corrections, not options: the flags exist to isolate an effect, not "
        "to be left off. Switching them off makes the model more profitable "
        "and less true. The list is the list; counting it in this sentence is "
        "how the heading came to say \"sixteen\" above fifteen rows. "
        "`model_market_saturation` was here until calc v1.21.0 and is now the "
        "`market_model` selector in its own group above, because it stopped "
        "being a flag and became a four-valued choice. Reliability, the "
        "learning curve and the cost of capital were here until calc v1.22.0 "
        "and are now in the group below, which is a different claim: not that "
        "they were wrong, but that they are charges rather than corrections.",
        [
            "model_low_thrust_time",
            "model_launch_windows",
            "model_water_liberation",
            "model_rig_service_life",
            "model_propellant_boiloff",
            "model_tank_mass",
            "model_eclipse_power",
            "model_volatile_containment",
            "charge_tanker_flights",
            "return_structure_frac_of_payload",
        ],
    ),
    (
        "Out of scope, default OFF (v1.20.0, v1.22.0)",
        "⚠️  These are the mirror image of the group above, and the test that "
        "separates the two is not \"is it on\". A correction is something the "
        "model was getting FREE; each of these is a real charge that a real "
        "programme really pays, and is off because it is not what this "
        "pipeline asks. It prices the marginal physics and hardware of moving "
        "a kilogram, on the same framing that makes the two surface delivery "
        "prices LOWER BOUNDS. An insurance premium is priced off an "
        "underwriter's book, a discount rate off whose money it is, a learning "
        "curve off a factory that does not exist, and a reliability product "
        "off a machine nobody has built. Turn any of them on to get the "
        "invoice rather than the physics; turn all four on to reproduce "
        "anything measured before calc v1.22.0. ⚠️  `apply_wacc_compounding` "
        "also silences `model_programme_calendar`, whose multipliers are "
        "exactly 1.0 at a zero rate.",
        [
            "charge_insurance",
            "apply_wacc_compounding",
            "model_reliability",
            "model_reliability_growth",
            "model_learning_curve",
            "learning_curve_rate",
        ],
    ),
    (
        "Night-side power (v1.14.0)",
        "A rig anchored to a rotating body is in shadow about half the time, so "
        "the processing plant needs an oversized array AND a battery sized on "
        "the body's own rotation period. `default_rotation_period_h` is used "
        "only where the catalog has no measured period, about two thirds of "
        "rows, and `max_dark_period_h` clamps the slow rotators, where a "
        "chemical battery stops being the right answer at all.",
        [
            "default_rotation_period_h",
            "max_dark_period_h",
        ],
    ),
]
