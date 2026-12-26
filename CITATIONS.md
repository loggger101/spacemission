# Citations and sources

The published works behind the model's own constants, comments and named
assumptions.

**This file is the authority for references, not for values.** A value is
stated once, on the line that carries it in `spacemission/`, and the
comment beside it says what the work gives. What lives here is the reference.

What the model reads is cited where it is made, and a result published from it
owes those sources too:

| input | cited in |
|---|---|
| the asteroids: diameters, albedos, masses, orbits, spectral types | [economicspace's `CITATIONS.md`](https://github.com/loggger101/economicspace/blob/main/CITATIONS.md#1-upstream-data-sources), section 1. Two of the surveys ask to be cited as a condition of use, and one is non-commercial |
| what a mineral sells for, and how much a market takes | [spacevalue's `CITATIONS.md`](https://github.com/loggger101/spacevalue/blob/main/CITATIONS.md) |
| vehicles, propellants, storage, burns and services | the `notes` on each row of [spacecost](https://github.com/loggger101/spacecost)'s tables, and its `CITATIONS.md` |

Which destination a mission may fly to, and what it takes to arrive, are
engineering judgements in `DELIVERY_ARCHITECTURES`, and [MODEL.md](MODEL.md)
says so.

## Assumptions named rather than modelled

Cited in MODEL.md's [What the model does not capture](MODEL.md#what-the-model-does-not-capture)
to say what a held-fixed assumption ignores; neither reaches a value.

- **Terzi, F. & Nicoli, F. (2026)**, *From Sputnik to Starship: Estimating the
  experience curve of space launch technology*, PNAS Nexus,
  doi:10.1093/pnasnexus/pgag217: the launch-cost experience curve beside the
  flat launch prices (General_Research rc-025).
- **Metzger, P. T., Zacny, K. & Morrison, P. (2020)**, *Thermal Extraction of
  Volatiles from Lunar and Asteroid Regolith in Axisymmetric Crank-Nicolson
  Modeling*, J. Aerospace Engineering, doi:10.1061/(ASCE)AS.1943-5525.0001165:
  the drill's cool-down time the dig clock does not carry (General_Research
  rc-029).

## Facts the comments state

Cited in code comments, or in MODEL.md, beside a value they explain; none
reaches a value. The rc- numbers are General_Research revision candidates.

- **NASA Office of Inspector General (2023)**, *NASA's Management of Its
  Radioisotope Power Systems Program*, IG-23-010,
  <https://oig.nasa.gov/docs/IG-23-010.pdf>: DOE's Pu-238 production goal and
  its shortfall (p27) and an MMRTG's fuel load (Table 1, p13), the reasons
  calc gives for `rtg_max_power_w` (General_Research rc-120).
- **Tiesinga, E., Mohr, P. J., Newell, D. B. & Taylor, B. N. (2021)**,
  *CODATA recommended values of the fundamental physical constants: 2018*,
  Rev. Mod. Phys. 93(2), 025010,
  <https://doi.org/10.1103/RevModPhys.93.025010>, Table XXX: G =
  6.67430(15) x 10^-11 m^3 kg^-1 s^-2, calc's `_G_SI` in the spin-limit
  calculation (General_Research rc-850).
- **Keszthelyi, L. P., Hagerty, J., Bowers, A., Ellefsen, K. J., King, T.,
  Ridley, I., Trilling, D., Moskovitz, N. & Grundy, W. (2017)**,
  *Feasibility study for the quantitative assessment of mineral resources in
  asteroids*, U.S. Geological Survey Open-File Report 2017-1041, 28 p.,
  <https://doi.org/10.3133/ofr20171041>: Earth resource-assessment methods
  tried on asteroids, a feasibility study that by its own account does not
  include a complete analysis of uncertainty (p. 1). Cited beside
  `max_mining_fraction`'s 1.0 no-depletion ceiling as method context, not a
  recoverable fraction (General_Research rc-851; the ceiling's reading is
  rc-491).
- **NASA NSSDCA, *Mars Fact Sheet***,
  <https://nssdc.gsfc.nasa.gov/planetary/factsheet/marsfact.html>: the CO2 and
  N2 fractions and surface pressure behind `mars_surface`'s utility comments,
  which moved to spacevalue with them (General_Research rc-165).
- **Kabemba, Mutombo & Waters (2025)**, *A Predictive Geometallurgical
  Framework for Flotation Kinetics in Complex Platinum Group Metal Orebodies*,
  Minerals 15:701, doi:10.3390/min15070701; and **Liddell, Adams, Smith &
  Muller (2019)**, *Kell hydrometallurgical extraction of precious and base
  metals from flotation concentrates*, J. SAIMM: terrestrial flotation recovery
  and refinery extraction beside `beneficiation_recovery` (rc-122).
- **Bogmans, Pescatori, Petrella, Prifti & Stuermer (2024)**, *The Power of
  Prices: How Fast Do Commodity Markets Adjust to Shocks?*, IMF Working Paper
  2024/077, doi:10.5089/9798400271953.001.A001: measured metal demand
  elasticities beside `demand_elasticity` (rc-123), platinum-group metals not
  among them; and **Banque de France**, *Eco Notepad* 419, whose ~0.5 for them
  is a supply response (rc-507).
- **Kulkarni et al. (2024)**, *Lunar regolith beneficiation testbed*, Frontiers
  in Space Technologies 4:1328341, doi:10.3389/frspt.2023.1328341, Table 5: the
  ilmenite a dry process recovers beside the one recovery `optimal_payload_mix`
  gives every phase (rc-971).
- **Whitley, S. & Shinn, S. (2012)**, *The Economics of NASA Mission Cost
  Reserves*, IEEE Aerospace Conference, NTRS 20120002314; and **National
  Research Council (2010)**, *Controlling Cost Growth of NASA Earth and Space
  Science Missions*: reserve consumption and cost growth beside
  `contingency_fraction` (rc-124).
- **Chen, G. & McLennan, D. D. (2004)**, *A Study of Learning Curve Impact on
  Three Identical Small Spacecraft*, NTRS 20040035806: the one measured
  spacecraft learning case beside `learning_curve_rate` (rc-127).
- **Sowers, G. (2020)**, *Thermal Mining of Ices on Cold Solar System Bodies*,
  NIAC Phase I final report; **Schuler, Nick, Leucht, Langton & Smith (2022)**,
  *ISRU Pilot Excavator: Bucket Drum Scaling Experimental Results*, ASCE Earth
  and Space; and **Giel et al. (2025)**, *Design and Development of a Modular
  Bucket Drum Excavator for Lunar ISRU*, arXiv:2511.00492: plant and tool
  throughputs beside `mining_rate_kg_per_day_per_kg_rig` (rc-136).
- **NASA Office of Inspector General (2018)**, *Audit of Commercial Resupply
  Services to the International Space Station*, IG-18-016; and **Motiwala,
  Mathias & Mattenberger (2014)**, *Conceptual Launch Vehicle and Spacecraft
  Design for Risk Assessment*, NTRS 20150000182: cargo-vehicle upmass and
  stage structural fractions beside `return_structure_frac_of_payload`
  (rc-137).
- **Sjauw, McGuire & Freeh (2016)**, *Mission Design Considerations for Mars
  Cargo of the Human Spaceflight Architecture Team's Evolvable Mars Campaign*,
  AIAA, NTRS 20160010261: a solar-electric cargo stage's Earth-Mars trip time
  beside `ep_target_thrust_yr` (rc-138).
- **Northrop Grumman (2016)**, *Propulsion Products Catalog* (OSR No.
  16-S-1432), STAR 48B pages: the motor-case fraction MODEL.md's tankage table
  holds the APCP class against (rc-179).
- **Petit, G. & Luzum, B. (eds.) (2010)**, *IERS Conventions (2010)*, IERS
  Technical Note 36, Table 1.1: Earth's equatorial radius; and NASA's SLS
  capability tables, whose "typical" LEO is a 200 km circle: `R_LEO_KM`
  (rc-356).
- **Mueller, Smith, Schuler et al. (2016)**, *Design of an Excavation Robot:
  RASSOR 2.0*, ASCE Earth & Space, NTRS
  20210011366: a 66 kg excavator's daily regolith beside `mining_hardware_kg`
  (rc-370).
- **Cohen et al. (2013)**, *Robotic Asteroid Prospector*, NASA NIAC Phase I
  final report, p. 65: 1-5 year mission capability beside
  `max_mining_duration_yr` and `max_mission_duration_yr` (rc-371, rc-412).
- **Antreasian et al. (2021)**, *OSIRIS-REx Proximity Operations and
  Navigation Performance at (101955) Bennu*, NTRS 20210025471: over 2 years of
  proximity operations beside `station_keeping_floor_yr` (rc-372).
- **Bierhaus et al. (2018)**, *The OSIRIS-REx Spacecraft and the
  Touch-and-Go Sample Acquisition Mechanism*, Space Sci. Rev. 214:107: ~880 kg
  dry beside `return_vehicle_dry_kg` (rc-376).
- **Marciniak et al. (2015)**, *Against the biases in spins and shapes of
  asteroids*, Planet. Space Sci. 118:256, Table 1: an LCDB rotation-period median beside
  `default_rotation_period_h` (rc-382).
- **NASA/JPL NHATS**: the best round-trip delta-v beside the per-leg floors in
  `asteroid_dv_options` (rc-387).
- **Sibanye-Stillwater (2026)**, Rustenburg technical report summary, Table
  57: concentrator feed and concentrate tonnages beside
  `max_concentration_ratio` (rc-388).
- **Fincannon, J. (2007)**, *Lunar South Pole Illumination: Review,
  Reassessment, and Power System Implications*, NASA/TM-2007-215025: storage
  hours beside `max_dark_period_h` (rc-411).
- **Terzi & Nicoli (2026)**, *From Sputnik to Starship*, PNAS Nexus: launch-cost
  experience curves beside `learning_curve_rate` (rc-385). RASSOR 2.0, above,
  also sits beside `mining_rate_kg_per_day_per_kg_rig` (rc-309), and NHATS
  beside `asteroid_mission_duration_yr` (rc-354).
- **NASA Office of Safety and Mission Assurance (2021)**, *Process for
  Limiting Orbital Debris*, NASA-STD-8719.14C, sec. 3.2, p. 13,
  <https://www.nasa.gov/wp-content/uploads/2023/02/nasa-std-871914c.pdf>: the
  35,786 km nominal altitude of a circular GEO which, over IERS 2010's
  equatorial radius above, gives `R_GEO_KM` (rc-600). IERS 2010's Table 1.1
  also gives the J2000.0 obliquity, 84,381.406 arcsec, behind the 23.44 deg
  in `_COS_ECLIPTIC_TILT` (rc-601).
- **Bollman, Clarke, Feitis & Roth (1966)**, *Design Parameters for Ballistic
  Interplanetary Trajectories, Part II*, JPL Technical Report 32-77
  (NASA-CR-70154), Table 2-1, p. 12, NTRS 19660007302,
  <https://ntrs.nasa.gov/citations/19660007302>: the 1950.0-epoch mean
  element 1.523679 AU, `A_MARS_AU`; NASA's Mars Fact Sheet, above, gives the
  J2000 value 1.52366231 AU (rc-603).
- **JPL Solar System Dynamics**, *Planetary Satellite Physical Parameters*,
  <https://ssd.jpl.nasa.gov/sats/phys_par/>: Mars GM 42,828.37362 km³/s²
  (MAR097), `MU_MARS_KM3_S2` to two decimals; and *Astrodynamic Parameters*,
  <https://ssd.jpl.nasa.gov/astro_par.html>, whose DE440 Mars-system GM,
  42,828.375816, would round to .38 (rc-654).
- **NASA (2009)**, *Human Exploration of Mars Design Reference Architecture
  5.0*, NASA SP-2009-566, printed p. 22,
  <https://www.nasa.gov/pdf/373665main_NASA-SP-2009-566.pdf>: the 250 km x
  33,793 km 1-sol orbit, over the Mars Fact Sheet's 3,396.2 km equatorial
  radius, behind `R_MARS_1SOL_PERIAPSIS_KM` and `R_MARS_1SOL_APOAPSIS_KM`
  (rc-693).
- **Orloff, R. W. (2000)**, *Apollo by the Numbers: A Statistical Reference*,
  NASA SP-2000-4029, NTRS 20010008244,
  <https://ntrs.nasa.gov/citations/20010008244>: the 2,050 m/s powered descent
  Apollo 15-17 flew, in `DV_NRHO_TO_LUNAR_SURFACE_KM_S` and spacesheet's
  Apollo descent note (rc-786).
- **Kleinhenz, J. & Paz, A. (2017)**, *An ISRU Propellant Production System
  for a Fully Fueled Mars Ascent Vehicle*, AIAA 2017-0423, 10th Symposium on
  Space Resource Utilization, <https://doi.org/10.2514/6.2017-0423>; NTRS
  20170005179 hosts it as *An ISRU Propellant Production System to Fully Fuel
  a Mars Ascent Vehicle*: the 1.7 t, 35-52 kW Mars CH4/O2 plant calc cites as
  scale context beside the carbon-reduction process. It gives no
  carbon-reduction yield, which calc says has no source (rc-784).

## Citing a result

There is no published paper. The code is MIT ([`LICENSE`](LICENSE)). The
identifiers that make a result reproducible are the `pipeline_version` and
`catalog_date` stamped into every row and the commits in the
`profitability_catalog.manifest.json` written beside it: the engine's, and that
of the application that ran it. The same file names the price and catalog
releases that were read.
