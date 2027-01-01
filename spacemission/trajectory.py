# -*- coding: utf-8 -*-
"""What it costs to fly from low Earth orbit to an asteroid and on to each
destination, in km/s, from the asteroid's orbit alone.

    >>> from spacemission.trajectory import asteroid_transfer_options_km_s
    >>> asteroid_transfer_options_km_s(a_au=1.1896, e=0.1902, i_deg=5.88)

Standard library only: no catalog, no settings and no money.  `calc.py` asks
`asteroid_transfer_options_km_s` for the legs, picks the ones its destination
flies and applies the settings to them.  `rust/es_core/src/dv.rs` is the same
arithmetic, bit for bit, and is handed these constants by name (`_DV_CONSTS` in
calc.py), so a value is typed here and nowhere else.

A constant changed at run time is changed HERE, as `trajectory.R_LEO_KM = ...`:
`calc` holds copies of the few it uses, and no formula reads those.
"""

import math
from typing import Dict, List, Optional


# ─────────────────────────────────────────────────────────────────────────────
# Δv RESOLVER  (v1.4.0, per-asteroid, from orbital elements)
# ─────────────────────────────────────────────────────────────────────────────
# Until v1.4.0 every asteroid in the catalog received the SAME Δv, because
# v1.3.5 removed the per-target Asterank override without replacing it.  The
# consequence was not subtle: on a 150-asteroid run, max_payload_kg,
# total_cost_usd, m_launch_kg, mission_duration_yr, vehicle and propellant
# each had exactly ONE unique value across the whole catalog.  Only
# bulk_value_usd_per_kg varied.  The "profitability ranking" was a ranking of
# spectral types, and orbital accessibility, the single most important
# variable in asteroid mining economics, had no effect at all.  A main-belt
# object at 2.7 AU was costed identically to a co-orbital NEA.
#
# The estimator below is a two-impulse patched-conic rendezvous, which is what
# Shoemaker-Helin approximates and what Module 3's reference table was built
# from.  Given the asteroid's a / e / i:
#
#   1. Transfer ellipse from Earth's orbit (1 AU) to the asteroid's apsis.
#   2. Departure v_infinity = vector difference between the transfer velocity
#      and Earth's orbital velocity, including the plane change for i.
#   3. Δv to leave LEO onto that hyperbola:  √(v_esc² + v_inf²) − v_LEO.
#   4. Δv to match the asteroid's velocity at the apsis (rendezvous, not
#      flyby; a mining mission has to stop).
#
# Return is the mirror image: the apsis-match burn to get back onto an
# Earth-intercept trajectory, then either a propulsive capture at Earth
# (√(v_esc² + v_inf²) − v_LEO again) or an atmospheric entry that costs
# essentially no propellant but buys a heat shield.  This replaces the flat
# `aerocapture_dv_savings_m_s` constant with a per-asteroid saving.
#
# The validation table lives on asteroid_transfer_dv_km_s.  In summary: 1% to
# 14% below Module 3's reference rows and the published mission values, on every
# one of the five; the widest is Module 3's average NEA, a class and not that
# one orbit.
# The floor is the physical one: escaping LEO costs √2·v_LEO − v_LEO ≈
# 3.22 km/s no matter how accessible the target is.
#
# v1.10.0: WHICH apsis to meet the target at is now searched rather than picked
# by rule, and the search is resolved against the destination being flown; see
# asteroid_transfer_options_km_s and calc.asteroid_dv_options.

V_EARTH_KM_S     = 29.784              # Earth mean orbital velocity
MU_EARTH_KM3_S2  = 398_600.4418        # Earth gravitational parameter
# Equatorial radius 6,378,136.6 m (IERS Conventions 2010, Table 1.1) plus a
# 200 km circular orbit, NASA's "typical" LEO in the SLS capability tables: a
# reference-orbit convention, not every mission's orbit (GR rc-356).
R_LEO_KM         = 6_378.14 + 200.0    # 200-km circular parking orbit


# ── Geostationary orbit  (v1.19.0) ───────────────────────────────────────────
# Every quantity here is a constant of the ORBIT, so all of it is resolved once
# at import.  `_geo_capture_dv_km_s` runs twice per catalog row on every
# destination, and re-deriving a per-destination constant per call is defect
# class 3 in LESSONS.md.
# A nominal geocentric radius, rebuilt from two published figures: the 35,786
# km nominal altitude of a circular GEO (NASA-STD-8719.14C, sec. 3.2, p. 13)
# plus the 6,378.1366 km equatorial radius (IERS Conventions 2010, Table
# 1.1), 42,164.1366 km, rounded.  Not a more precise dynamical GEO radius
# (GR rc-600).
R_GEO_KM = 42_164.14                   # geostationary radius
# Asteroid arrivals are near the ecliptic and GEO is equatorial, so the
# capture burn buys 23.44 deg of plane change as well as the speed change.
# This is the term intuition drops, and it is worth several hundred m/s.
# 23.44 deg is the J2000.0 obliquity of the ecliptic, epsilon_0 = 84,381.406
# arcsec = 23.4392794 deg (IERS Conventions 2010, Table 1.1, p. 17), rounded.
# Arriving exactly in the ecliptic is the nominal assumption; it is not each
# asteroid's measured inclination (GR rc-601).
_COS_ECLIPTIC_TILT = math.cos(math.radians(23.44))
_V_GEO_KM_S      = math.sqrt(MU_EARTH_KM3_S2 / R_GEO_KM)
_V_ESC_GEO_KM_S  = math.sqrt(2.0) * _V_GEO_KM_S
_V_LEO_KM_S      = math.sqrt(MU_EARTH_KM3_S2 / R_LEO_KM)
_V_ESC_LEO_KM_S  = math.sqrt(2.0) * _V_LEO_KM_S
# The GEO transfer ellipse, LEO perigee to GEO apogee.
_A_GTO_KM           = (R_LEO_KM + R_GEO_KM) / 2.0
_V_GTO_PERIGEE_KM_S = math.sqrt(MU_EARTH_KM3_S2 * (2.0 / R_LEO_KM - 1.0 / _A_GTO_KM))
_V_GTO_APOGEE_KM_S  = math.sqrt(MU_EARTH_KM3_S2 * (2.0 / R_GEO_KM - 1.0 / _A_GTO_KM))


def _circularise_at_geo_km_s(v_apogee_km_s: float) -> float:
    """One apogee burn that circularises at GEO and removes the plane change.

    Law of cosines, not a sum: a burn that changes speed and direction at once
    costs less than doing both separately, and adding them would overstate
    every GEO arrival in the model.
    """
    return math.sqrt(v_apogee_km_s * v_apogee_km_s
                     + _V_GEO_KM_S * _V_GEO_KM_S
                     - 2.0 * v_apogee_km_s * _V_GEO_KM_S * _COS_ECLIPTIC_TILT)


# Finishing a GTO-shaped capture: 1.836 km/s, and independent of how fast the
# spacecraft arrived, which is why it is a constant rather than a term.
_DV_GTO_APOGEE_TO_GEO_KM_S = _circularise_at_geo_km_s(_V_GTO_APOGEE_KM_S)

# Aerocapture at Earth into an ellipse whose apogee is at GEO, then the same
# apogee burn.  Drag removes the arrival energy whatever it was, so this is
# FLAT in v_infinity: 1.737 km/s at every arrival speed.
#
# ⚠️  It is not an aerobrake TRIM like the LEO case.  At LEO drag can do the
# whole job and the propulsive residue is 100 m/s; at GEO drag can only lower
# the apogee to GEO, and circularising there is still 1.7 km/s of real burn.
# Copying `DV_AEROBRAKE_TRIM_KM_S` here would understate a GEO arrival by 17x.
_A_GEO_AEROCAPTURE_KM = ((6_378.14 + 100.0) + R_GEO_KM) / 2.0
DV_GEO_AEROCAPTURE_ARRIVAL_KM_S = _circularise_at_geo_km_s(
    math.sqrt(MU_EARTH_KM3_S2 * (2.0 / R_GEO_KM - 1.0 / _A_GEO_AEROCAPTURE_KM)))

R_MOON_ORBIT_KM  = 384_400.0           # lunar mean orbital radius
# NRHO insertion at apogee, Module 3 DELTA_V_REFERENCE "TLI → NRHO insertion".
DV_NRHO_INSERTION_KM_S = 0.450
# Periapsis-raise burn to finish an aerobraked capture, Module 3
# "NEA → LEO delivery (aerobraked)".
DV_AEROBRAKE_TRIM_KM_S = 0.100
# Deorbit from a 200-km circular parking orbit onto an entry trajectory.  Small
# but not zero, and the all-propulsive Earth-surface return has to pay it: that
# architecture captures into LEO and then still has to come down.  Standard
# figure for lowering perigee to ~50 km from a 200-km circular orbit.  A
# scenario: no source is named, and no entry interface, flight-path angle or
# capsule is stated (GR rc-599).
DV_LEO_DEORBIT_KM_S = 0.100

# ── Lunar surface  (v1.6.0) ──────────────────────────────────────────────────
# From a cislunar (NRHO) depot down to the surface, Module 3 DELTA_V_REFERENCE:
#   NRHO → LLO   0.73 km/s        LLO → surface   2.05 km/s
# The descent was 1.87 until calc 1.30.0, when spacecost v0.9.0 re-pinned it to
# the 2,050 m/s Apollo 15-17 flew (NASA SP-4029).  Typed, not read, so a
# Delta-v row moving cannot reach Stage 4 without a calc release.
DV_NRHO_TO_LUNAR_SURFACE_KM_S = 0.730 + 2.050
# The two apart (calc 1.52.0): any engine can fly the first, and only a rocket the
# second.
DV_NRHO_TO_LLO_KM_S  = 0.730
DV_LUNAR_DESCENT_KM_S = 2.050

# ── Mars  (v1.6.0) ───────────────────────────────────────────────────────────
# Mars GM is the planet's, from JPL's MAR097 satellite ephemeris: 42,828.37362
# km3/s2 (JPL SSD Planetary Satellite Physical Parameters), to two decimals.
# The DE440 Mars-SYSTEM GM in JPL's Astrodynamic Parameters, 42,828.375816,
# rounds to .38; settle which basis is meant before moving it (GR rc-654).
# The semi-major axis 1.523679 AU is JPL TR 32-77's mean element (Table 2-1,
# p. 12; its elements run from epoch 1950.0).  NSSDCA's J2000 mean element is
# 1.52366231 AU, 1.7e-5 AU lower; the 1950.0 figure is the one kept (GR rc-603).
# The radius under both Mars orbits is NSSDCA's 3,396.2 km equatorial radius.
MU_MARS_KM3_S2   = 42_828.37           # Mars gravitational parameter
R_MARS_PARK_KM   = 3_396.2 + 200.0     # 200-km circular parking orbit
A_MARS_AU        = 1.523_679           # Mars semi-major axis
# Terminal propulsive descent after aeroentry, Module 3 "Mars entry → surface".
DV_MARS_RETROPROP_KM_S = 0.800
# Propulsive descent from low Mars orbit with NO atmospheric help; the
# fallback when aerocapture is switched off.  Mirrors the 4.1 km/s ascent.
DV_MARS_POWERED_DESCENT_KM_S = 4.100

# ── Mars orbit depot  (v1.18.0) ──────────────────────────────────────────────
# The 1-sol elliptical staging orbit, 250 x 33,793 km altitude, Module 3
# DELTA_V_REFERENCE "Mars arrival -> 1-sol orbit (MOI)".  Its period is 24.60 h
# against a sol's 24.62, which is where the name comes from, and NASA DRA 5.0
# stages there for the reason NRHO is the cislunar depot: capture only has to
# BIND the orbit, and the burn happens deep at periapsis where Oberth pays.
#
# Both velocities below are constants of the DEPOT, not of the arriving
# candidate, so they are resolved once here rather than per call.  That is
# defect class 3 in LESSONS.md, "a quantity asked at a finer granularity than it
# has answers", and this function runs twice per catalog row.
# The altitudes are DRA 5.0's (NASA SP-2009-566, printed p. 22: "a 1-sol
# orbit (250 km x 33,793 km)"), over NSSDCA's 3,396.2 km equatorial radius
# (GR rc-693).
R_MARS_1SOL_PERIAPSIS_KM = 3_396.2 +    250.0
R_MARS_1SOL_APOAPSIS_KM  = 3_396.2 + 33_793.0
_A_MARS_1SOL_KM = (R_MARS_1SOL_PERIAPSIS_KM + R_MARS_1SOL_APOAPSIS_KM) / 2.0
_V_ESC_MARS_1SOL_KM_S = math.sqrt(2.0 * MU_MARS_KM3_S2 / R_MARS_1SOL_PERIAPSIS_KM)
_V_ELL_MARS_1SOL_KM_S = math.sqrt(MU_MARS_KM3_S2 * (2.0 / R_MARS_1SOL_PERIAPSIS_KM
                                                    - 1.0 / _A_MARS_1SOL_KM))


def _leo_departure_dv_km_s(v_inf_km_s: float) -> float:
    """Δv to go from circular LEO onto a hyperbola with this v_infinity.

    Symmetric with capture: the same expression gives the propulsive cost of
    arriving from a hyperbola and circularising back into LEO.
    """
    v_leo = math.sqrt(MU_EARTH_KM3_S2 / R_LEO_KM)
    v_esc = math.sqrt(2.0) * v_leo
    return math.sqrt(v_esc * v_esc + v_inf_km_s * v_inf_km_s) - v_leo


def _cislunar_capture_dv_km_s(v_inf_km_s: float) -> float:
    """Δv to capture from an arrival hyperbola into a cislunar (NRHO) depot.

    Two burns, and the first one is where the saving lives:

      1. Capture at LOW PERIGEE into an ellipse whose apogee reaches lunar
         distance.  Burning deep in Earth's well takes the Oberth benefit, so
         killing the hyperbolic excess costs far less here than it would out
         at lunar distance:
             Δv₁ = √(v_esc² + v_inf²) − √(μ(2/r_p − 1/a_ellipse))
      2. NRHO insertion at apogee, Module 3's 450 m/s.

    The result is markedly CHEAPER than circularising into LEO, because LEO
    capture has to kill the entire perigee velocity down to circular while
    this only has to bind the orbit.  At v_inf = 3 km/s: ~0.96 km/s to a
    cislunar depot against ~3.59 km/s to LEO.

    That is the single most consequential fact in the delivery-architecture
    model: the destination that pays the most per kilogram is also the
    cheapest one to reach.
    """
    v_leo = math.sqrt(MU_EARTH_KM3_S2 / R_LEO_KM)
    v_esc = math.sqrt(2.0) * v_leo
    v_hyp = math.sqrt(v_esc * v_esc + v_inf_km_s * v_inf_km_s)
    a_ell = (R_LEO_KM + R_MOON_ORBIT_KM) / 2.0
    v_ell = math.sqrt(MU_EARTH_KM3_S2 * (2.0 / R_LEO_KM - 1.0 / a_ell))
    return max(0.0, v_hyp - v_ell) + DV_NRHO_INSERTION_KM_S


def _geo_capture_dv_km_s(v_inf_km_s: float) -> float:
    """Propulsive Δv to capture from an arrival hyperbola into GEO.

    Two routes, and unlike the cislunar case NEITHER ALWAYS WINS, so both are
    priced and the cheaper is taken:

      (a) DIRECT.  Meet GEO at its own radius and kill the hyperbolic excess
          plus the plane change in one burn out there.  Cheap when the
          spacecraft arrives slowly, because there is little excess to kill
          and the burn is done at a low orbital speed.

      (b) OBERTH.  Capture at LEO perigee into a GTO-shaped ellipse, taking
          the Oberth benefit deep in the well, then circularise and change
          plane at apogee.  The perigee burn is efficient but the apogee burn
          is fixed at 1.730 km/s however the spacecraft got there.

    ⚠️  THAT 1.730 IS NOT MODULE 2's 1.836, AND THE TWO MUST NOT BE
    RECONCILED.  They are the same manoeuvre buying a different plane change.
    Module 2 prices a kilogram LAUNCHED from Earth, which parks at the 28.5
    deg of a Canaveral ascent; this module prices a kilogram ARRIVING from an
    asteroid, which comes in near the ecliptic, 23.44 deg off the equator.
    Coplanar the same burn would be 1.477, so the inclination is worth 253 m/s
    on arrival and 359 on launch.  Making them agree would put a launch
    site's latitude into an interplanetary trajectory.

    (a) wins below v_inf = 3.585 km/s and (b) above it: 2.05 against 2.55 at
    v_inf = 1, and 4.00 against 3.58 at v_inf = 5.  **That is the difference
    from `_cislunar_capture_dv_km_s`, where the Oberth route always wins**,
    and the reason is the apogee burn.  A cislunar depot is captured into by
    BINDING an ellipse, which costs 450 m/s; GEO has to be circularised into,
    which costs four times that and does not fall with arrival speed.

    So the destination that is cheapest to reach from an asteroid is still
    cislunar, at 0.59 km/s against GEO's 2.05, BOTH AT v_inf = 1.  Quote them
    at one arrival speed or not at all: cislunar's oft-quoted 0.96 is its
    v_inf = 3 figure, and pairing that with GEO's v_inf = 1 best case compares
    two different arrivals.  Cislunar wins at every v_inf either way.
    """
    # (a) direct capture at the GEO radius
    v_hyp_at_geo = math.sqrt(_V_ESC_GEO_KM_S * _V_ESC_GEO_KM_S
                             + v_inf_km_s * v_inf_km_s)
    direct = _circularise_at_geo_km_s(v_hyp_at_geo)

    # (b) Oberth capture at low perigee, then the fixed apogee burn
    v_hyp_at_leo = math.sqrt(_V_ESC_LEO_KM_S * _V_ESC_LEO_KM_S
                             + v_inf_km_s * v_inf_km_s)
    oberth = ((v_hyp_at_leo - _V_GTO_PERIGEE_KM_S)
              + _DV_GTO_APOGEE_TO_GEO_KM_S)

    return direct if direct < oberth else oberth


def _gto_capture_dv_km_s(v_inf_km_s: float) -> float:
    """Propulsive Δv to capture from an arrival hyperbola into a GTO depot.

    (v1.31.0.)  One burn, at LEO perigee, down to the GTO perigee speed:
        Δv = √(v_esc,LEO² + v_inf²) − v_GTO,perigee
    which is route (b) of `_geo_capture_dv_km_s` without its apogee burn.  The
    depot is the ellipse itself, so capture only has to BIND it, the same
    trade NRHO wins on: 1.17 km/s at v_inf = 3, against cislunar's 0.94 and
    LEO's 3.63 at the same arrival.  Cislunar still wins at every v_inf, by
    the 0.23 km/s its lunar-distance apogee is worth.

    ⚠️  NO PLANE CHANGE IS CHARGED, AND THAT IS A DECISION, NOT AN OMISSION.
    The depot is in a 28.5 deg GTO, the plane a Canaveral launch puts its
    customers in.  An arrival hyperbola can be targeted into any plane that
    contains its asymptote, at a mid-course cost far inside this model's
    noise, so an arrival whose asymptote lies within 28.5 deg of the equator
    reaches the depot's plane for nothing.  Near-ecliptic arrivals do (the
    ecliptic is 23.44 deg off the equator); a high-inclination body's may not,
    and for those this figure is OPTIMISTIC.  GEO is different in kind: an
    equatorial orbit contains only equatorial asymptotes, which is why
    `_geo_capture_dv_km_s` pays its 23.44 deg on every arrival.  The line of
    apsides is assumed free too; J2 turns it through all of them in months.

    Never negative: an arrival slower than the GTO perigee speed would already
    be bound, and nothing in this model arrives that slowly (v_esc,LEO alone
    is 11.0 km/s against 10.2).
    """
    v_hyp_at_leo = math.sqrt(_V_ESC_LEO_KM_S * _V_ESC_LEO_KM_S
                             + v_inf_km_s * v_inf_km_s)
    return max(0.0, v_hyp_at_leo - _V_GTO_PERIGEE_KM_S)


def _transfer_legs_for_apsis(
    a: float, e: float, i: float, r_target: float,
) -> Optional[Dict[str, float]]:
    """Full Δv leg set for rendezvousing at one specific apsis, in km/s.

    Split out of `asteroid_transfer_dv_km_s` in v1.10.0 so both apsides can be
    priced and the cheaper one CHOSEN rather than guessed.  See
    `asteroid_transfer_options_km_s` for why that matters.

    All heliocentric work is in canonical units (Earth orbit radius = 1, Earth
    orbital speed = 1) and converted to km/s at the end.
    """
    if r_target <= 0:
        return None

    # ── 1. Transfer ellipse from r=1 to r=r_target ───────────────────────────
    a_t = (1.0 + r_target) / 2.0
    v_t_at_earth_sq = 2.0 / 1.0 - 1.0 / a_t
    if v_t_at_earth_sq <= 0:
        return None
    v_t_at_earth = math.sqrt(v_t_at_earth_sq)

    # ── 2. v_infinity at Earth departure, plane change included ──────────────
    # Law of cosines between the transfer velocity and Earth's (speed 1).
    cos_i = math.cos(math.radians(i))
    v_inf_sq = v_t_at_earth ** 2 + 1.0 - 2.0 * v_t_at_earth * cos_i
    v_inf = math.sqrt(max(v_inf_sq, 0.0)) * V_EARTH_KM_S

    # ── 3. LEO departure ─────────────────────────────────────────────────────
    dv_depart = _leo_departure_dv_km_s(v_inf)

    # ── 4. Apsis rendezvous burn ─────────────────────────────────────────────
    v_t_at_target_sq = 2.0 / r_target - 1.0 / a_t
    v_ast_at_target_sq = 2.0 / r_target - 1.0 / a
    if v_t_at_target_sq <= 0 or v_ast_at_target_sq <= 0:
        return None
    dv_match = abs(math.sqrt(v_ast_at_target_sq)
                   - math.sqrt(v_t_at_target_sq)) * V_EARTH_KM_S

    dv_out = dv_depart + dv_match

    # ── Return legs ──────────────────────────────────────────────────────────
    # Departing the asteroid costs the same apsis burn in reverse.  What
    # happens on arrival is the delivery architecture, and it differs by
    # destination far more than intuition suggests:
    #
    #   Earth surface, direct entry, no capture burn at all.  The arrival
    #     energy is dumped into a heat shield, whose mass the Module 4 cascade
    #     carries outbound and pushes back through the return burn.
    #   LEO, propulsive, the most expensive option in the model.  LEO is the
    #     deepest of the three destinations, so circularising there means
    #     killing the whole hyperbolic excess AND the escape velocity.
    #   LEO, aerobraked, trades that Δv for TPS mass and months of passes.
    #   Cislunar; cheapest, because capture only has to BIND the orbit, and
    #     the burn happens at low perigee where Oberth pays best.
    #   Lunar surface, cislunar capture, then NRHO→LLO→surface.  Airless, so
    #     that last 2.78 km/s is entirely propulsive.
    #   Mars, not an Earth return at all.  See the separate transfer below.
    dv_leo_capture = _leo_departure_dv_km_s(v_inf)
    dv_cislunar    = _cislunar_capture_dv_km_s(v_inf)

    legs = {
        "dv_out":                 dv_out,
        "v_inf":                  v_inf,
        "r_rendezvous_au":        r_target,
        "ret_earth_surface_aero": dv_match,
        # v1.10.0: capture into LEO and then LAND is not the same manoeuvre as
        # capture into LEO and stay there; the capsule still has to come down.
        # The docstring claimed the deorbit burn all along; it was never added.
        "ret_earth_surface_prop": dv_match + dv_leo_capture + DV_LEO_DEORBIT_KM_S,
        "ret_leo_prop":           dv_match + dv_leo_capture,
        "ret_leo_aero":           dv_match + DV_AEROBRAKE_TRIM_KM_S,
        "ret_cislunar_prop":      dv_match + dv_cislunar,
        # v1.19.0: GEO.  The propulsive route is a search over two capture
        # geometries rather than one formula; see `_geo_capture_dv_km_s`.
        # The aerocaptured route is FLAT in v_infinity because drag removes
        # whatever arrival energy there was, and what is left is the
        # circularisation, which is not a trim.
        "ret_geo_prop":           dv_match + _geo_capture_dv_km_s(v_inf),
        "ret_geo_aero":           dv_match + DV_GEO_AEROCAPTURE_ARRIVAL_KM_S,
        # v1.31.0: a GTO depot.  Propulsively, bind the ellipse at perigee.
        # Aerocaptured, one drag pass drops the hyperbola onto the GTO-shaped
        # ellipse and a periapsis raise at apogee lifts it out of the
        # atmosphere: the LEO trim, which is CONSERVATIVE here, since a raise
        # from ~100 to 200 km taken at a 42,164 km apogee is ~11 m/s, and the
        # sourced constant is preferred over a new one, as for mars_orbit.
        "ret_gto_prop":           dv_match + _gto_capture_dv_km_s(v_inf),
        "ret_gto_aero":           dv_match + DV_AEROBRAKE_TRIM_KM_S,
        "ret_lunar_surface_prop": dv_match + dv_cislunar
                                  + DV_NRHO_TO_LUNAR_SURFACE_KM_S,
        # calc 1.52.0: as far as low lunar orbit, where a landing stage takes over.
        "ret_lunar_orbit_prop":   dv_match + dv_cislunar + DV_NRHO_TO_LLO_KM_S,
    }

    # ── Mars: a different journey, not a discounted Earth return ─────────────
    # Delivering to Mars does not go near Earth.  The heliocentric transfer
    # runs from the asteroid's orbit to Mars' (1.524 AU), so the departure
    # burn, the arrival v_infinity and the capture are all different numbers.
    # Many NEAs have aphelia out near Mars, which makes them genuinely closer
    # to a Mars base than to Earth; a fact the model can only show if this
    # leg is computed rather than approximated.
    mars = _asteroid_to_mars_dv_km_s(a, e, i, r_target)
    if mars is not None:
        legs.update(mars)
    return legs


def asteroid_transfer_options_km_s(
    a_au: float, e: float, i_deg: float,
) -> List[Dict[str, float]]:
    """Every rendezvous geometry worth pricing for one asteroid (v1.10.0).

    A two-impulse transfer can meet the target at either apsis, and which one
    is cheaper is a property of the individual orbit; not something a rule can
    settle in advance.  Until v1.10.0 the estimator applied one:

        r_target = aphelion if aphelion >= 1 AU else perihelion

    which is right for most main-belt bodies and demonstrably wrong for others.
    The trade is between two terms that move in opposite directions.  Meeting a
    body at aphelion means a long, slow transfer whose arrival speed nearly
    matches the target's, cheap rendezvous, expensive departure.  Meeting it at
    perihelion means a short transfer, but both bodies are moving fast there and
    the match burn is large.  Which term dominates depends on a and e together,
    so it has to be evaluated, not assumed.

    Returns one full leg dict per feasible apsis, each tagged with
    `rendezvous_apsis` and `r_rendezvous_au`.  Callers pick, and because the
    right pick depends on the DESTINATION (a body reached cheaply at aphelion
    may still be a worse Mars target than the same body met at perihelion), the
    choice belongs to `calc.asteroid_dv_options`, which knows where the cargo is
    going, rather than to this function.

    An empty list means the elements were unusable.
    """
    try:
        a = float(a_au); e = float(e); i = float(i_deg)
    except (TypeError, ValueError):
        return []
    if not (a > 0) or not (0.0 <= e < 1.0) or not (0.0 <= i <= 180.0):
        return []

    Q = a * (1.0 + e)
    q = a * (1.0 - e)

    options: List[Dict[str, float]] = []
    for label, r_target in (("aphelion", Q), ("perihelion", q)):
        legs = _transfer_legs_for_apsis(a, e, i, r_target)
        if legs is None:
            continue
        legs["rendezvous_apsis"] = label
        options.append(legs)
        if abs(Q - q) < 1e-9:
            break                      # circular orbit, the apsides coincide
    return options


def asteroid_transfer_dv_km_s(
    a_au: float, e: float, i_deg: float,
) -> Optional[Dict[str, float]]:
    """Patched-conic Δv budget for a rendezvous mission to one asteroid.

    Returns a dict of Δv legs in km/s, or None if the elements are unusable:

        dv_out                  outbound, LEO departure + apsis rendezvous
        v_inf                   arrival hyperbolic excess back at Earth
        r_rendezvous_au         where the transfer meets the target
        rendezvous_apsis        which apsis that is
        ret_earth_surface_aero  direct entry, no capture burn at all
        ret_earth_surface_prop  propulsive capture into LEO, then deorbit
        ret_leo_prop            propulsive capture into LEO
        ret_leo_aero            aerocapture + aerobraking, trim burn only
        ret_cislunar_prop       Oberth capture + NRHO insertion

    v1.5.0, was a 3-tuple (out, return_propulsive, return_aerocapture) when
    Earth's surface was the only destination the pipeline could model.

    v1.10.0; the rendezvous apsis is now searched (see
    `asteroid_transfer_options_km_s`).  This wrapper resolves it against an
    EARTH round trip, which is what the validation figures below were measured
    against; Module 4 itself calls the options function and resolves against
    the destination actually being flown.

    VALIDATED against Module 3's independently-sourced DELTA_V_REFERENCE:
      target                              estimator   reference
      main belt (a=2.7, e=0.1, i=10°)     10.43 km/s   10.5 km/s (Module 3)
      moderate NEA (a=1.2, e=0.3, i=8°)    5.58 km/s    6.5 km/s (Module 3)
      Bennu   (a=1.126, e=0.204, i=6.0°)   4.64 km/s   ~5.1 km/s (published)
      Eros    (a=1.458, e=0.223, i=10.8°)  6.09 km/s   ~6.5 km/s (published)
      Itokawa (a=1.324, e=0.280, i=1.6°)   4.13 km/s   ~4.6 km/s (published)
    Every one of those resolves to the aphelion option, so the figures are
    unchanged by the apsis search; it only moves bodies the old rule got wrong.
    """
    options = asteroid_transfer_options_km_s(a_au, e, i_deg)
    if not options:
        return None
    return min(options, key=lambda o: o["dv_out"] + o["ret_earth_surface_prop"])


def _asteroid_to_mars_dv_km_s(
    a: float, e: float, i_deg: float, r_target: float,
) -> Optional[Dict[str, float]]:
    """Δv from an asteroid to the Martian surface, in km/s.

    Same patched-conic treatment as the Earth legs, but the heliocentric
    transfer terminates at Mars' orbit instead of Earth's, and the capture is
    into Mars' gravity well.

    Returns the propulsive and aerocaptured surface arrivals, or None if the
    transfer geometry does not close.  Mars has an atmosphere, so aerocapture
    is genuinely available, and it is worth several km/s.
    """
    # ── 1. Transfer ellipse from the asteroid's apsis to Mars' orbit ─────────
    a_t = (r_target + A_MARS_AU) / 2.0
    v_t_at_ast_sq  = 2.0 / r_target - 1.0 / a_t
    v_ast_sq       = 2.0 / r_target - 1.0 / a
    v_t_at_mars_sq = 2.0 / A_MARS_AU - 1.0 / a_t
    if min(v_t_at_ast_sq, v_ast_sq, v_t_at_mars_sq) <= 0:
        return None

    # ── 2. Departure burn at the asteroid, plane change included ────────────
    # Law of cosines, same as the Earth-departure treatment: the asteroid's
    # inclination has to be bought out to reach Mars' (nearly co-planar) orbit.
    cos_i = math.cos(math.radians(i_deg))
    dv_dep_sq = (v_t_at_ast_sq + v_ast_sq
                 - 2.0 * math.sqrt(v_t_at_ast_sq * v_ast_sq) * cos_i)
    dv_depart = math.sqrt(max(dv_dep_sq, 0.0)) * V_EARTH_KM_S

    # ── 3. Arrival v_infinity at Mars ───────────────────────────────────────
    v_mars = math.sqrt(1.0 / A_MARS_AU)          # circular, canonical units
    v_inf_mars = abs(math.sqrt(v_t_at_mars_sq) - v_mars) * V_EARTH_KM_S

    # ── 4. Capture and descent ──────────────────────────────────────────────
    v_circ = math.sqrt(MU_MARS_KM3_S2 / R_MARS_PARK_KM)
    v_esc  = math.sqrt(2.0) * v_circ
    dv_capture = math.sqrt(v_esc * v_esc + v_inf_mars * v_inf_mars) - v_circ

    # v1.18.0: capture into the 1-sol DEPOT orbit, which is a different and
    # much cheaper manoeuvre than the circularisation above; at a Hohmann
    # arrival (v_inf 2.65 km/s) it is 0.90 km/s against 2.10.  The saving is
    # the apoapsis that never has to be brought down.
    dv_capture_1sol = (math.sqrt(_V_ESC_MARS_1SOL_KM_S * _V_ESC_MARS_1SOL_KM_S
                                 + v_inf_mars * v_inf_mars)
                       - _V_ELL_MARS_1SOL_KM_S)

    return {
        "v_inf_mars":              v_inf_mars,
        "dv_depart_for_mars":      dv_depart,
        # Aeroentry: the atmosphere absorbs capture AND most of the descent,
        # leaving only terminal retropropulsion.  Paid for in TPS mass.
        "ret_mars_surface_aero":   dv_depart + DV_MARS_RETROPROP_KM_S,
        # All-propulsive: capture into low Mars orbit, then fly the lander
        # down against gravity with no atmospheric help.  Brutal, and the
        # reason nobody plans a Mars mission this way.
        "ret_mars_surface_prop":   dv_depart + dv_capture
                                   + DV_MARS_POWERED_DESCENT_KM_S,
        # calc 1.52.0: the same two as far as the cruise engine can take them.
        "ret_mars_entry_aero":     dv_depart,
        "ret_mars_low_orbit_prop": dv_depart + dv_capture,
        # ── Mars ORBIT depot (v1.18.0) ───────────────────────────────────────
        # Nothing lands, so neither the retropropulsion nor the powered
        # descent applies and there is no entry-survival fraction on the
        # price side either.  What is left is the departure burn and the
        # capture.
        "ret_mars_orbit_prop":     dv_depart + dv_capture_1sol,
        # Aerocapture into the 1-sol ellipse, then a periapsis-raise burn to
        # get out of the atmosphere: Odyssey and MRO flew exactly this at
        # Mars.  Charged at the Earth aerobrake trim, which is CONSERVATIVE
        # here; the real raise from an aerocapture periapsis to 250 km, taken
        # at a 37,189 km apoapsis, is ~12 m/s against the 100 charged.  The
        # existing sourced constant is preferred over a new invented one for
        # a term this far inside the noise of the departure burn.
        "ret_mars_orbit_aero":     dv_depart + DV_AEROBRAKE_TRIM_KM_S,
    }


# Earth's entry interface, 125 km up: where an entry speed is quoted.
_R_ENTRY_INTERFACE_KM = 6_378.14 + 125.0


def earth_entry_speed_km_s(v_inf_km_s: float) -> float:
    """Speed at Earth's entry interface for an arrival at this v_infinity."""
    v_esc_sq = 2.0 * MU_EARTH_KM3_S2 / _R_ENTRY_INTERFACE_KM
    return math.sqrt(v_esc_sq + v_inf_km_s * v_inf_km_s)
