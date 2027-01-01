# The model

What a run does with a kilogram, from the asteroid to the buyer: the mission,
where the material is sold and what that makes it worth, the propulsion and
storage tables, beneficiation, programme scale, and what the model charges for,
declines to charge for and cannot capture. Why the load-bearing choices must
not be "fixed" is in
[CLAUDE.md](CLAUDE.md#the-model-load-bearing-assumptions-do-not-fix).

This is Stage 4 of [economicspace](https://github.com/loggger101/economicspace),
and the stages, the pipeline and `MASTER_CONFIG` below are economicspace's: its
Stage 1 installs the asteroid catalog, Stage 2 the prices and Stage 3 the
vehicles, propellants and burns. Its
[README](https://github.com/loggger101/economicspace/blob/main/README.md) has the Tuning table and the
current numbers, and its [versions.md](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md)
when each term arrived.

- [Mission model](#mission-model)
- [Where the material is sold](#where-the-material-is-sold)
- [The propulsion and storage catalog](#the-propulsion-and-storage-catalog)
- [Beneficiation](#beneficiation)
- [Programme scale](#programme-scale)
- [What the model charges for](#what-the-model-charges-for)
- [What the model deliberately does not charge for](#what-the-model-deliberately-does-not-charge-for)
- [What the model does not capture](#what-the-model-does-not-capture)

## Mission model

Return-sample architecture, uncrewed throughout: no life support, no crew
habitat, no human in the loop past LEO injection:

```
Earth launch → LEO → outbound burn → asteroid rendezvous
    → autonomous station-keeping + mining
    → return burn → Earth re-entry (sample-return capsule)
```

That is the `earth_surface` mission. Every other destination ends the return
at a depot or a surface instead, with its own capture, delivery vehicle and
arrival costs; see [What it costs to get there](#what-it-costs-to-get-there).

## Where the material is sold

This is the single most consequential setting in the pipeline, so it gets its
own section.

Nothing mined has an intrinsic price; it is worth whatever it costs to put
an equivalent kilogram where the customer already is. The destination sets
both what the cargo sells for (Stage 2) and what the mission costs to fly
(Stage 4), and **both stages carry the field, so both must be set**:

```python
MASTER_CONFIG.delivery_destination = "cislunar"   # writes Stage 2 and Stage 4
```

There are eight places to sell, and a ninth choice, `solar_system`, which is every one of
them but Earth's surface in one run; see
[The solar system as one economy](#the-solar-system-as-one-economy).

Setting only one is the classic error; it prices the cargo at a depot while
still paying to land it in Utah. Stage 4's `destination_check()` refuses to
let that pass quietly and leaves the warning in the result's manifest, and
`stage4.py` refuses to run at all.

### What the rock is made of

**Since calc v1.24.0 a body is mined and sold as the minerals it is made of.**
Stage 1's catalog (data contract 1.7.0) divides each class's four coarse
fractions into phases, from the class's meteorite analogue: an S-type is
olivine, two pyroxenes, plagioclase and metal, plus the troilite and chromite
that sit in what the four fractions leave; a C-type is phyllosilicates,
magnetite, sulfide and carbonate with its water; an outer-belt D-type's ice is
water, carbon dioxide and ammonia. Stage 2 prices what each phase yields:
sulfur, phosphorus, chromium, titanium, CO2, ammonia, and the trace metals of
meteoritic iron (copper, germanium, gallium, molybdenum, tungsten, rhenium).

**A phase is worth the better of two prices**: its own row, the mineral used as
it is (olivine as shielding rock), and the value of its elements, the mineral
taken apart (troilite for its iron and sulfur). The knapsack loads each phase
separately, so a concentrating mission can now carry troilite or chromite
beside its metal.

Measured on `verify.py`'s four cislunar cells, the phases against the four
fractions on identical inputs. The switch off reproduces the previous model to
the bit on all four:

| cell | median body | best row |
|---|---|---|
| raw, N = 1 | **5.35% better** | 9.1000x to 8.9791x |
| raw, searched | **7.87% better** | 6.9929x to 6.6904x |
| beneficiated, N = 1 | **17.23% better** | 24.2785x to 21.8083x |
| default, beneficiated and searched | **11.29% better** | 16.3739x to 13.2109x |

On the default cell the winner's hold goes from metal, silicate and carbon to
**metal, troilite, chromite and carbon**, and a delivered kilogram is worth 23%
more. It is not a uniform lift: **D-types get worse**, because their carbon is
part soluble organics and their ice part CO2 and ammonia, each worth less than
the water it used to be counted as. At `earth_surface`, where rock is worth
cents, chromium makes chromite the best phase of an S-type.

**Since calc v1.25.0 the refinery is flown.** Stage 2 used to take refining
out of the price as a dollar estimate of a plant running for fifteen years;
now every phase is valued before that deduction, and the mission carries the
refinery: its energy, per phase and by the route each is sold by, joins the
processing draw that sizes the array, and its plant rides with the mining rig
and is costed as the rig is. A refinery that runs only for the stay costs far
more per kilogram than one running for fifteen years, so **the sign depends on
the stay**:

| cell | median body | best row |
|---|---|---|
| raw, N = 1 | **18.3% worse** | 8.9791x to 8.9723x |
| raw, searched | **24.6% worse** | 6.6904x to 6.5619x |
| beneficiated, N = 1 | **2.8% better** | 21.8083x to 20.6165x |
| default | **1.9% better** | 13.2109x to 12.6380x (a different winner) |

Raw ore over a short stay pays for a big array for a few months, worst at
2.2-2.8 AU where sunlight is thin; concentrate is dug for years, so its
refinery is cheap. Refining on the cruise home is not modelled.

**Since calc v1.26.0 the metal and the sulfide are the minerals they are.**
Stage 1's catalog (data contract 1.8.1) carries `comp_phases_detailed` beside
`comp_phases`: the metal as the **kamacite, taenite, tetrataenite and
cohenite** a class holds, the sulfide by species (**pyrrhotite, pentlandite,
niningerite, oldhamite, daubreelite**), and the **phosphates** (merrillite,
chlorapatite) and **CAI oxides** (perovskite, hibonite) that sat unnamed in
the residual. The class is what differs: an ordinary chondrite's metal is
Ni-rich, mostly taenite, where an iron meteorite's is mostly kamacite, and a
C-type's nickel is in pentlandite. A class whose metal has no meteorite source
keeps the alloy "nickel-iron" always meant.

Stage 2 prices the three alloys by **deriving** them from the nickel-iron row
(the lever rule gives each half's nickel, and each trace metal partitions
between them so the iron-meteorite mix gives the row back exactly), so an
S-type's metal carries more nickel and platinum per kilogram than an M-type's.
The alloys are intergrown in one metal grain and no process separates them,
so **Stage 4 sells them as one product**, `nickel-iron`, at their blended
value.

| where | median body, detailed against `comp_phases` |
|---|---|
| `cislunar`, all four `verify.py` cells | **unchanged** to 0.08%, same winners |
| `earth_surface`, raw N = 1 | **25.4% better** (C complex 38%, S complex 25%) |
| `earth_surface`, beneficiated N = 1 | **33.0% better** (C complex 56%, S complex 30%) |

In space a kilogram of structural metal sells at the launch cost it avoids,
whatever its nickel, so the minerals move a terrestrial ledger and barely
touch a depot's. `CALC_CONFIG.model_detailed_phases = False` is the earlier
model to the bit. See [versions.md](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#master-v1400--catalog-v181--mineral_value-v1120--calc-v1260).

⚠️  The trace metals are worth **nothing** at an in-space destination: none
is wanted there, and flying a kilogram of gallium home costs more than it
fetches. They count at `earth_surface` only. The new reference prices are the
order of USGS's 2024 figures and are approximate. These are samples; see
[versions.md](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#master-v1380--catalog-v170--mineral_value-v1110--calc-v1240)
for the full record.

### All of it, by mineral and by element

**On by default since calc v1.52.0** (`model_full_makeup`), with AsteroidCatalog 0.22.0
and spacevalue 0.12.0. The detailed phases name what might be sold and leave the rest,
up to 40% of a type, as rock with no name. `comp_makeup` names all of it: 9 to 29
minerals a type, adding up to the whole asteroid, down to the magnesium and the iron ends
of its olivine, pyroxene and clay. Every mineral has its elements, so the whole asteroid
does too:

| type | its minerals, percent by mass | its elements |
|---|---|---|
| C, dark and wet | clay 55, water 15, magnetite 11, iron sulfides 9, carbonates 3, carbon 3, organics 1, the rest 3 | oxygen 44, iron 19, silicon 13, magnesium 12, carbon 4, sulfur 3, hydrogen 2 |
| S, stony | olivine 47, pyroxene 30, plagioclase 10, metal 6, troilite 5, the rest 1 | oxygen 38, iron 20, silicon 19, magnesium 15, sulfur 2, calcium 2, nickel 1 |
| M, metallic | metal 49, enstatite 34, plagioclase 9, olivine 4, the rest 4 | iron 46, oxygen 23, silicon 13, magnesium 10, nickel 5 |

- **Each mineral is sold as the kind it is.** Stage 2's `sold_as` says which: nobody buys
  magnesium olivine apart from olivine. So the switch mostly gives names to what had none,
  and moves the price of what was called rock and is not: a C type has more iron sulfide
  and magnetite than the older list said, and an S type less carbon.
- **The result says what is in the asteroid and what of it comes home.** `comp_class` is
  the asteroid's type, `payload_mix` what the ship loads, and `makeup` in the manifest
  beside the result lists each type's minerals and what each is made of.
- **It is the type's makeup, not the asteroid's.** The shares come from the meteorites
  each type is matched to. Nearly every type is itself read off a spectrum or a
  brightness, and nobody has been there to check.

### Taking the rock apart

`refine_rock`, **off by default**. Most of an asteroid is rock, and rock is four tenths
oxygen by mass; the rest is mostly silicon, magnesium, iron and aluminium. With the switch
on, the mission may carry a plant that melts rock and runs a current through it: each kind
of rock gives the products Stage 2 lists for it (`rock_products_json`), and the plant and
its power are paid for all the rock melted, whatever is loaded. Half and all of the rock are
tried after the best mission that sells rock as rock, and kept only where they beat it.

**It has not paid.** In 328 tries at four destinations no asteroid was better for it at the
published plant, which makes 7.2 kg a year for each kilogram of itself. One, at two of the
destinations, was with a plant twice as good. Oxygen from rock sells into the market water
sells into, and metal from rock into the one native metal does, and both of those only need
digging. A nearly free plant would make it the best choice for every dry asteroid sold at
`cislunar`, by a median 28%. So the way to rock is a lighter plant, not a dearer market.

### What a kilogram is worth

The prices are [spacevalue](https://github.com/loggger101/spacevalue)'s, and
its [PRICING.md](https://github.com/loggger101/spacevalue/blob/main/PRICING.md)
explains them: what each destination's launch costs a buyer, what a commodity
sells for there, why the factors differ by destination, and which results look
wrong and are not. What this model needs to know of them:

- **A price belongs to one destination.** Stage 2 installs one destination's
  table, and `destination_check()` compares it with the mission's.
- **A kilogram at a depot takes the better of two fates**, used there or
  shipped home, and `value_route` says which. A commodity shipped home already
  has the trip down taken off its price, so the mission never pays for it.
- **`annual_market_kg` follows the route**: the Earth market for a commodity
  shipped home, the depot's import budget, split by kind of cargo, for one used
  there. That ceiling is what stops a large mission selling everything at the
  first kilogram's price.
- **The utility factors in a price are judgement**, the softest input to any
  result here.

### What it costs to get there

The destination is a different mission, not a different label:

| | `earth_surface` | `leo` | `cislunar` | `lunar_surface` | `mars_surface` |
|---|---|---|---|---|---|
| Delivery vehicle | re-entry capsule $150k/kg | berthing adapter $60k/kg | berthing adapter $60k/kg | lander $200k/kg | lander $200k/kg |
| Arrival ops | $15M recovery | $2M handover | $2M handover | $2M handover | $2M handover |
| Licensing | $2.5M launch + re-entry | $1.2M launch only | $1.2M launch only | $1.2M launch only | $1.2M launch only |
| Heat shield | yes | only if aerobraking | never | never (airless) | yes |

**Cislunar is cheaper to reach than LEO and worth more per kilogram.** This
reads as a bug and is not one: capturing into LEO must kill the entire
arrival hyperbola, while capturing into an NRHO depot only has to *bind* the
orbit, with the burn taking the Oberth benefit at low perigee. The advantage
widens as arrival energy falls: 5.6× at v_inf = 1 km/s, 2.6× at 5 km/s.

**GEO is the only destination that pays a plane change.** An asteroid arrives
near the ecliptic and GEO is equatorial, so 23.44 degrees has to be bought out.
That makes the last burn 1,730 m/s against 1,477 with no plane change. The same
burn for a kilogram launched from Earth is 1,836, because Canaveral parks at
28.5 degrees. The price of the cargo uses that one and the mission this one, and
they are kept apart on purpose (`_geo_capture_dv_km_s`).

**GTO and Mars orbit only have to bind an ellipse**, as the cislunar depot does.
At Mars that is 900 m/s where a 200 km circular orbit costs 2,100 at the same
arrival speed. At GTO no plane change is charged, which is optimistic for an
asteroid whose orbit is steeply inclined (`_gto_capture_dv_km_s`).

**Mars is a different journey, not a discounted Earth return.**
`_asteroid_to_mars_dv_km_s` runs the heliocentric transfer from the
asteroid's orbit to Mars' (1.524 AU), so the departure burn, arrival
v_infinity and capture are computed separately. That matters because plenty
of asteroids are genuinely more accessible from Mars than from Earth, and
approximating the leg would have hidden it entirely:

| Target | → Earth surface | → cislunar | → lunar surface | → Mars surface |
|--------|----------------|-----------|-----------------|----------------|
| Bennu-like (a = 1.13) | **0.75** | 1.96 | 4.56 | 5.14 |
| Mars-crosser (a = 1.46) | 0.78 | 2.33 | 4.93 | **3.28** |
| Main belt (a = 2.70) | 4.13 | 7.32 | 9.92 | **3.84** |

km/s of return Δv. A main-belt body is cheaper to deliver to Mars than to
Earth. The Moon is the awkward one, nearest in distance, but airless, so
every metre per second of arrival is propulsive.

Every output row carries `delivery_destination`, `delivery_arch` and
`value_basis`, so a CSV cannot be read without knowing which assumption
produced it.

## The propulsion and storage catalog

The tables are [spacecost](https://github.com/loggger101/spacecost)'s, and
economicspace's Stage 3 writes them. What the rows hold and how to read them,
the storage classes, the tank percentages and the launchers that are not
rockets among them, is in
[its README](https://github.com/loggger101/spacecost#reading-the-propulsion-and-storage-rows).
`check_docs.py` holds every count below to the tables. What this model does
with them:

- **Propellants.** Of the 41 rows 23 are operational, and only 21 of those can
  fly this mission. Solid APCP cannot
  be relit for a return burn years later. The solar sail is propellantless, and
  the rocket equation would report that it moves any payload for free.
- **Engines in development are in the default search** (`allow_development_hardware`,
  since calc v1.52.0), where the table has their mass and price: VASIMR, lithium
  MPD, cryogenic argon and ALICE. Nuclear and solar thermal are left out, because
  their row has no reactor or mirror in it. None of the four has flown the best
  mission of any destination.
- **`operational_propellants_only = False` admits the rest, and then one
  concept takes everything**: nuclear pulse flew all 300 bodies of a cislunar
  sample on 2026-12-25. That is why the gate exists.
- **The most common propellant is not the best one's.** In a 2,000-row sample of
  the default cislunar cell on the same day, xenon flew 50% of the bodies and
  the water ion thruster 46%. Iodine flew 3%, and 11 of the best 20.
- **Launch vehicles.** Of the 76 rows 48 are operational, and the default search
  flies the 42 of them that somebody outside a government can book
  (`vehicle_access`, `"on_sale"` since calc v1.52.0). NASA's SLS and rockets whose
  last flights are sold are out. `"open"` keeps only the 20 that any buyer can book,
  whatever their nationality, and `"any"` is the search before. Anything over
  `max_payload_accel_g` is left out, because the model cannot send the
  fragile half of a mission on another launcher, and so is anything that does not
  start from Earth.
- **Storage systems.** This model does not load the table. A tank's mass comes
  with its propellant's row, tanker flights with the vehicle's, and the
  radioisotope plant, the dark fraction and the sealed hold for volatiles with
  the operational costs. The one with no term here is the cryocooler; see
  [What the model does not capture](#what-the-model-does-not-capture).

## Beneficiation

**On by default since calc v1.17.0** (`CALC_CONFIG.use_beneficiation`).
Terrestrial mines ship concentrate, not ore; switched off, the pipeline flies
home run-of-mine regolith at bulk grade while the rig's own throughput capacity,
66× the rocket-equation payload limit, sits idle. Switched on, the rig digs
surplus feed, rejects the gangue, and loads concentrate.

⚠️  **Almost every table dated before 2026-08-11 is the `False` case.** Set it
back to reproduce them.

### The load is optimised, not specified

A mission is not sent for a named mineral; it brings back **the most
valuable load it can assemble from what the target actually contains**. With
a fixed mass budget and divisible, per-kilogram-priced phases, that is a
fractional knapsack, so greedy selection by $/kg is provably optimal: fill
the hold with the best phase available, then the next, until full or the feed
runs out (`optimal_payload_mix` over `asteroid_phase_table`).

Both honest bounds fall out of it automatically; you cannot load more of a
phase than the processed feed contained, and once the hold is pure best-phase
there is nothing better to add. On an M-type at 50% metal / 45% silicate with
0.90 recovery:

| Feed | Delivered | Load |
|------|-----------|------|
| 1.0× | $5,135/kg | hold 90% full, in-situ ratios |
| 2.0× | $7,081/kg | 90% metal |
| 2.2× | $7,567/kg | 100% metal, saturated |
| 5.0× | $7,567/kg | no further gain |

### The size of the rig is searched

**On by default since calc v1.52.0** (`search_rig_size`). A rig digs a tenth of
its own mass a day for at most three years, so its size caps the load, and no
published mass budget says what it should be. One size for every asteroid was a
scenario that decided a lot. Now each asteroid gets the size that makes its best
mission, and `mining_rig_kg` is the one it flew.

The search starts at `mining_hardware_kg`, then tries its doublings and halvings
between `rig_size_min_kg` and `rig_size_max_kg`, then closes in on the best for
`rig_size_narrowing_rounds` rounds. Each size is a whole search of its own, over
every rocket, fuel, route, ratio and fleet, started with the best mission so far in
hand. So no asteroid is worse than with the one size, because that size is one of
those tried; and it does not walk uphill and stop, because some asteroids have two
good sizes with a bad one between.

It is also the answer to how many rigs a ship should carry: a rig's price and its
digging are both in proportion to its mass, so two rigs are one of twice the size.
Three things it does not see:

- **500 kg is a judgement.** A rig's communications and structure do not shrink
  with its digger, and no source here says where that stops paying.
- **Developing a rig costs the same at any size.** A 16-tonne one surely costs more.
- **The rig's own volume is not held to the fairing**, only the cargo and the fuel are.

### Landing is done by a rocket

**On by default since calc v1.52.0** (`land_on_rockets`). The way home used to be one
burn on one engine, the landing included. Every leading mission to the Moon and Mars
cruises on an ion engine, so an engine that pushes with a few newtons was setting down
30 to 90 tonnes. On the Moon that weighs 50,000 to 150,000 newtons. The two surfaces
were the best places to sell, and part of why was this.

Now the cruise engine stops in low lunar orbit, or at the top of the air of Mars, and a
landing stage takes over. It rides from Earth to the asteroid and back, so it costs
launch mass and fuel both ways, in proportion to what it sets down.

- **On the Moon** it is fuel for the 2,050 m/s descent, in the MMH and NTO that the
  Moon landers with people aboard flew on: 1.1 kg for each kilogram of cargo.
- **On Mars** only `mars_landed_fraction` (0.30) of what enters the air is cargo on
  the ground. That is what NASA's two big rovers did, and it is what Stage 2's price of
  a kilogram on Mars rests on: goods from Earth are dear there because seven tenths of
  what arrives is thrown away. Cargo from an asteroid sold at that price while losing a
  fraction of it. What is thrown away costs `mars_entry_system_usd_per_kg`, as it does
  for goods from Earth. `mars_landed_fraction = 0` lands on the heat shield and 800 m/s
  of rocket fuel instead, about twice as good as anything that has flown.

`landing_stage_kg` is the stage's mass, inside `m_dry_return_kg`. Three things it does
not see: its fuel is not held to the fairing's volume, the sealed hold for water and a
reactor's fixed mass land without fuel of their own, and no lander comes up from a base
to fetch the cargo, which might be cheaper on the Moon. A ship that cruises on a rocket
engine could land on that one and need no stage. It is given one all the same, because on
2026-12-27, at 749 asteroids, none came within 27% of the best ship with an ion engine.

### Fuel depots, and ships that fly again

**On by default since calc v1.52.0.** One rocket used to lift one ship, which made one
trip, and the programme ended when its rig wore out. Three switches change that.

**Several launches fill one ship** (`max_launches_per_ship`). A ship is put together and
filled in low orbit by up to eight launches, so it leaves heavier than any rocket lifts.
The search tries 1, 2, 4 and 8, on the rockets no other one beats: those with as much
lift, as much room and no higher a price a kilogram. A mission pays for the launches it
needs. Each after the first costs a handover and a licence, 3.2 million dollars together,
and with `model_reliability` on each has to arrive. `launches_per_ship` is how many it
flew. Eight is a scenario: nobody has done it at this size, and NASA's plan for people on
Mars puts 7 to 12 heavy launches together (SP-2009-566).

**The hold comes up in pieces too** (`hold_in_pieces`). Filling the ship from several
launches left one limit where it was: the hold was a quarter of one fairing, however many
launches the ship took. So a ship that stays in orbit now has its hold in as many pieces
as it has launches, one from each, joined there as the space station's modules were. The
search tries 1, 2, 4 and 8 pieces and then loads as much as pays. `hold_pieces` is how
many the cargo fills. A launch is counted for each of them, however light the ship is, and
with `model_reliability` on each has to arrive.

- Only in orbit, and only without air braking. A ship that lands, or brakes in the air,
  needs its hold whole behind one shield, so it keeps one piece.
- `hold_fairing_share` (0.25) is the share of a fairing one piece may take. It is a
  judgement with no source, and was a number typed in the code since calc 1.0. It no longer
  matters: at 0.15 to 0.50 the best cases to `cislunar` and `mars_orbit` are the same, because
  a ship short of room takes another piece.
- A hold of fabric that unfolds in space, as the Keck Institute's asteroid study has one
  (2012, p. 27 and p. 35), was tried on top at 300 and 1,000 m3 a launch and is not in the
  model: at 100 leading asteroids each to `cislunar` and `leo` the median did not move and
  the best moved by half a percent, one way or the other. Pieces are room enough.

What it does not see: a joint weighs and costs nothing beyond the handover each launch
pays, and the hold's own mass is the share of the cargo it always was
(`return_structure_frac_of_payload`), whether it is one piece or eight. That share matters:
at 0.25 instead of 0.15 the best case to `cislunar` is 3.08x, dearer than the 2.83x of a
light hold in one piece. And a
launch is paid by the kilogram, so one that only brings up a piece of hold is cheaper than
the rocket it takes: 44 of 2,984 missions fly any. With every rocket paid whole the best
cases would move by about 1% at most, and one of the best ten to `cislunar` by a tenth.

**The ship flies again** (`reuse_ships`). At a depot in orbit it hands over its cargo, is
refitted and refuelled, and leaves for the next load. What it saves is the ship, the
largest line of a leading mission; what it costs is the freight:

- its fuel, tanks, engine and arrays are new, and each kilogram pays what goods from Earth
  pay to get to that depot. That price is read back out of Stage 2's own table, so the
  ship and what it competes with pay the same;
- a refit is `ship_refit_fraction` (0.10) of a new ship and takes `ship_turnaround_yr`
  (half a year), both scenarios;
- it needs no fuel to climb out of low orbit, because it is already past it, so it burns
  no more going out than coming back;
- it makes as many trips as fit in `ship_life_yr` (30), and one is taken only where it is
  cheaper than a new ship. `ships_built` and `reflown_share` say how it went.

It is for orbits only. A lander stays where it lands, and a ship that brakes in the air
is not flown again.

**Rigs follow one another** (`programme_launch_years`). A rig is good for five loads, and
a bigger programme used to mean more rigs at the same time, selling into the same year.
Now the next rig can take over when one is worn out, for up to 30 years of launches, so
the development is spread over more loads and no more is sold a year. `rigs_in_a_row` is
how many. The first and largest payments wait longest for their money back, which costs
nothing here unless `apply_wacc_compounding` is on. **So a long programme is flattered by
default**, and 30 years is a limit somebody chose, not an optimum.

What it does not see: the depot itself is a handover fee and not a station somebody has
to build, no boil-off is charged while a ship is being filled, and nothing wears out
sooner for having been flown.

### So are the burn time, the power supply and the load

**The burn time** (`search_burn_time`, on since calc v1.52.0). An electric stage that
may burn for twice as long needs half the engine and half the panels. One time for
every asteroid, 3 years, was a judgement that decided a lot. Now each asteroid gets
its own, between `burn_time_min_yr` and `burn_time_max_yr`, and `ep_burn_limit_yr` is
the one its stage is sized for.

The upper limit is **5.87 years, the most any spacecraft has burned**: Dawn's total
when its ion engines fired for the last time. Most missions go to it, because waiting
is nearly free here: no cost of capital is charged. With `apply_wacc_compounding` on
the best missions want 3 to 4 years. Two things it does not see: Dawn shared its hours
among three engines, and no spare is charged here; and nothing gets likelier to break
with the years.

**The power supply** (`allow_development_hardware`). A reactor can run the rig's plant
and the engine in place of panels. Its mass is the line through two NASA designs,
`reactor_fixed_kg` and `reactor_kg_per_kw` a kilowatt, and it neither cares how far the
Sun is nor needs a battery for the night. The fixed part flies with the return
vehicle. It costs `reactor_usd_per_w`, a scenario some twenty times what panels cost,
and its development is not charged. So it is tried only where it is lighter than
panels, and it is no best mission at any destination: it opens far and dark asteroids
that nothing else could reach, and those are dear ones. `power_source` says `fission`
where one flies.

**How the three are searched together.** The 2,000 kg rig at 3 years on panels goes
first. Then every doubling and halving of the rig at the longest burn, since that is
where most missions end; then steps from the best, one rig size or one burn time
either way, for as long as one helps, and again with the rig's step halved. The same
follows for a reactor. Each try is a whole search of its own, so no asteroid is worse
than with the first. Held against every rig at every time, on 714 asteroids at the
eight destinations, the search missed the best by more than 1% once, by 1.1%.

**The load** (`search_load`, on since calc v1.52.0). A mission used to carry all its
rocket, its rig or its hold allowed. The search now also tries smaller loads from
the best mission, with how hard to concentrate them, and steps on from the best over
`load_search_rounds` rounds. A smaller load digs for less time, and it sells more of
itself at the full price. It is a small gain: under 1% nearly everywhere, and up to
4% on the surface of Mars. `load_limit_kg` and `load_limit_ratio` say what it settled
on, and are blank where the full load stood.

### How hard to concentrate is an economic decision

Grade saturates; costs do not. Every extra kilogram of feed still costs dig
time (compounding through ops and WACC), processing energy, and the solar
array mass to supply it, and that array mass comes out of the payload
budget. So the optimum is usually *strictly inside* the range, and
`evaluate_combo` searches for it rather than assuming it: a coarse sweep, one
refinement, then rounds that close in on the best ratio found.

The search always includes **not concentrating at all** as a baseline, which
is not the same as a ratio of 1.0, since that would still pay the separation
recovery loss and the array mass for no grade gain, so beneficiation is an
option rather than an obligation and can never make a mission worse.

How often it declines varies enormously by destination, and the ordering is the
ISRU discount doing its job: **0.6%** of bodies at `mars_surface`, 1.1% at
`earth_surface`, 3.9% at `lunar_surface`, 11.6% at `leo` and **15.8% at
`cislunar`**; a depot with no local resources is where concentrate is worth
least relative to bulk. Where it does concentrate, the chosen ratio is a
single-digit multiple and never the 50× cap, the best cislunar mission
concentrates 3.5× at N = 1 and 3.9× as a programme. Median improvement from
beneficiating runs from +39.5% at `cislunar` to **+77.7%** at `earth_surface`.

**"Can never make a mission worse" is checked, not assumed**, and it is one of
the checks in `verify.py`: join the raw and beneficiated catalogs on
`designation` and assert the beneficiated cost/revenue is never higher, row by
row. On the full catalog it holds at every destination in both full
campaigns (2026-09, and 2026-11/12 at calc 1.48.0) **with zero exceptions**, and the worst case is exactly 1.000000, which is beneficiation
declining and falling back on the baseline. **That is the signature to expect:
never worse, and equal wherever it declines.** (The promise is at one rig: since
calc v1.52.0 each side can end on another size.) A maximum above 1.0 means the
search is optimising something other than what gets reported.

Costs charged, all of which the search trades against:

- **Time.** Dig time is charged on the *feed*, not the product.
- **Energy and mass.** Stage 3's 200 Wh/kg excavation and 500 Wh/kg
  beneficiation rates over the stay time give a power draw; Stage 3's
  60 W/kg-at-1-AU power-system row, scaled 1/r² by the target's semi-major
  axis, turns that into array mass; the array flies in the same rocket
  equation as everything else. Payload → feed → power → mass → payload is a
  real circular dependency, solved by fixed-point iteration.

That 1/r² term punishes distant targets hard, and the ratios between the rows
are the point rather than the absolute masses (cislunar delivery, measured on a
1,959-body pre-v1.0.9 run):

| Semi-major axis | W/kg at target | Mean array mass |
|-----------------|---------------|-----------------|
| < 1.2 AU | 51.5 | 4 kg |
| 1.8-2.5 AU | 11.4 | 41 kg |
| > 3.2 AU | 4.7 | 226 kg |

## Programme scale

`nre_amortization_missions` is programme size N, and since calc v1.15.0 it is
**searched rather than set**: `optimise_programme_scale` resolves fleet size
and campaigns-per-ship per asteroid, jointly with every other architecture
axis, and N follows as their product. It is **on by default** since v1.17.0.

That costs **1.96× runtime on raw ore and about 2.46× beneficiated** (calc
v1.22.0) rather than one full run per N, because
**N enters nothing in the mass cascade**; it appears in the cost model, the saturation
block and the reliability block, and in none of the rocket equation, the power
fixed point, the payload knapsack or the concentration sweep. The expensive
half of the mission is solved once per candidate and the whole ladder is priced
off the result.

**Scale is real, sublinear, and bounded.** Five models pull against each other,
and the last two are what stop it running away. Under the calc v1.22.0 defaults
three of the five are off or inert, which is marked per bullet; both of the two
that bound it are live:

- **NRE amortises** across the programme, and the learning curve (a Crawford
  unit curve, 0.85) falls on the per-mission articles. ⚠️  **The curve is OFF by default
  since v1.22.0** (`model_learning_curve`); the NRE amortisation is not and
  never was a flag. Turning the curve on is worth 34.3% on the searched
  cislunar sample cell and exactly nothing at N = 1.
- **Mining reliability grows** with programme size, Duane/AMSAA, 0.850 at
  N = 1 to 0.943 at N = 100, reported as the fleet average rather than the
  terminal value. ⚠️  **OFF by default since v1.22.0** (`model_reliability`),
  which takes the growth term with it.
- **The rig wears out**, on whichever of its two bounds binds first: a 15-year
  calendar life, or five duty cycles. Past that, mission N+1 buys a new rig.
  ✅  Live, and one of the two that bound the ladder.
- **The market saturates**, against the programme's **concurrent** output,
  which is what makes the optimum programme size **interior** rather than "as
  many as you can pay for". ✅  Live, and the other one. Since v1.22.0 the
  surplus past a ceiling sells at half price rather than being abandoned,
  which softens the bound without removing it: the marginal kilogram past a
  ceiling is still worth strictly less than the one before it.
- **The calendar is charged.** One rig digs one hole at a time, so campaigns on
  a ship are strictly sequential, and the lines bought once at t = 0; bus NRE,
  autonomy NRE, the rig, are carried across decades of programme span.
  ⚠️  **INERT since v1.22.0.** The flag is still True, but the charge is
  time-value and `apply_wacc_compounding` is off, so the multipliers are
  exactly 1.0. Measured: it was worth a median **1.457x** on the amortised
  lines of the searched cislunar sample cell, and the share of rows choosing
  **fewer campaigns than the rig can fly fell from 29.2% to 1.5%** with it
  inert -- this was the only term giving W a reason to be less than the rig's
  trip life.

Measured on the full catalog at cislunar, the search improves the raw cell
**15.3937× → 9.5435×** and the beneficiated cell **14.1071× → 6.6622×**, on a
median fleet of **3 ships** raw and 6 beneficiated, a median N of **12** and
**30**, and a median programme span of 11.4 years raw / 13.8 beneficiated.
Every destination is in [Results](https://github.com/loggger101/economicspace/blob/main/README.md#results).

⚠️  **The searched and unsearched columns answer different questions and are
not comparable.** One is the best single mission to a rock, the other the best
programme built around it. The improvement is a change of question, not a
saving, and it does not reach viability either: the best programme in the
model still loses about seven dollars for every one it earns.

⚠️  **Rows piling up against `max_fleet_ships` are a diagnostic, not a
result.** Their payloads cannot reach a ceiling that binds, so the objective is
monotone in N and the ladder's top rung is simply where the loop stopped. At
calc 1.21.2 that was **9.99% raw and 17.77% beneficiated** at cislunar and
**100.000% at `earth_surface`**, which is why that destination's searched cells
are not optima.

The historical curves against a *forced* programme size, and the two
corrections that reshaped them, are in
[The programme-scale curves](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#the-programme-scale-curves).

## The solar system as one economy

A row of a result is priced as if its programme were the only one there is. That is right
for ranking asteroids, and wrong once two of them fly: both would sell to the whole of the
same market, and both would pay to develop the same ship.

**`solar_system` is a destination that flies them together.** It is chosen like any other
and reads Stage 2's `solar_system` table, which holds every hub's prices. A run of it does
two things:

1. **Every asteroid is tried at every hub.** Its row is its best one, named in
   `delivery_destination` and the same to the bit as that hub's own run gives it, with what
   it came to at each of the seven beside it (`ratio_at_leo` and so on). One run of it can
   be laid beside the seven by themselves.
2. **Then programmes fly to all the hubs at once**, `economy_programmes` of them, each hub
   offering its `economy_offers` best asteroids. They are written to
   `economy_programmes.csv`, `economy_hubs.csv` and `economy_goods.csv`, and the manifest
   says how many programmes made the best ratio.

The first takes as long as the seven runs do, and minutes where they are finished already:
give `hub_results` their files and each row is read from its best hub's. The second takes an hour or two whatever the
catalog, since every pick prices many asteroids again: about 75 minutes for 40 programmes
with eight processes, on a computer busy with another run. Fewer `economy_programmes` take
less. It comes out the same however many processes there are. It can also be flown from results that are there already:

```
python -m spacemission.economy --inputs TABLES --prices "PRICES/{}.csv" --results "OUT/{}.csv" --output ECONOMY
```

- **Every destination is a hub that buys.** It wants so many kilograms a year of each kind
  of good (`annual_market_kg`), and pays what the good would cost from Earth or from a
  base of its own, whichever is less. Earth is one more, for what is flown home.
- **What one programme sells, the next one cannot.** It takes its kilograms a year out of
  the hub's market for good. Its asteroid is smaller by the rock it dug, and may supply
  other hubs with what is left.
- **A hub that is supplied grows** (`hub_growth_per_yr`, 5%). One that gets everything it
  wants from asteroids, by mass, grows by that much a year; one that gets a share of it, by
  that share of the rate; one that gets nothing stays as it is. It then wants more of every
  good alike, on average over the `programme_launch_years` all programmes fly in: at 5% and
  30 years a hub that gets everything wants 2.21 times what it did. What one programme makes
  it grow by is there for the next one. `hub_size` in the tables is how many times. 0 turns
  it off.
- **The ship and the mining software are developed once.** `ratio`, a programme's own,
  leaves that out, and `economy_ratio`, everything flown so far, has it: so the first
  programme by itself reads higher in the second.
- **The best offer in the whole solar system flies next**, over every asteroid and hub at
  once, and is worked out again in what the others left. A smaller market may want a
  smaller load, another fleet or another asteroid.

It writes three tables: the programmes in the order they fly, with what the economy has
cost and earned so far; what each hub wanted, what it is worth there, how much of it
asteroids bring and who brings the rest; and every good that was carried.

**Hubs that grow, and hubs that do not**, each offered its 30 best asteroids, on
spacevalue 0.12.0's prices:

| programmes | hubs that grow | sold a year | hubs that do not | sold a year |
|---|---|---|---|---|
| 1 | 2.569x | $0.45 bn | **2.569x** | $0.45 bn |
| 2 | **2.544x** | $0.62 bn | 2.573x | $0.85 bn |
| 4 | 2.626x | $1.28 bn | 2.692x | $1.16 bn |
| 8 | 2.813x | $1.89 bn | 3.421x | $1.80 bn |
| 18 | 3.413x | $2.75 bn | 5.998x | $2.85 bn |
| 34 | 3.966x | $3.45 bn | 9.879x | $3.15 bn |
| 80 | 6.638x | $5.51 bn | nothing left to sell after 35 | |

- **Growth does not make anything pay.** The best is two programmes, both to `cislunar`,
  1% better than one by itself: the second sells into what the first made it grow by.
- **It makes room.** At about 3.4 times what it earns the economy that grows is 18 programmes
  and 2.75 billion dollars a year, the other 8 and 1.80.
- **The hubs near the top grow and the dear ones wait.** `cislunar` and `mars_orbit` more
  than double. `leo` gets nothing until the 35th programme, the ninth where nothing grows,
  because there is always something better to do first: every hub has had one at 4.237x, or
  at 3.995x where nothing grows.
- **Asteroids can bring everything the hubs want** where they do not grow, at ten times what
  it is worth: 3.15 billion dollars a year, mostly water and native metal. Where they grow,
  80 programmes bring 1,315 of the 1,611 tonnes a year they come to want.
- **The rate is an assumption, and no price in the model stands behind it.** A hub pays the
  same whoever brings a good, so asteroids do not make it cheaper to live there. 5% lies
  between the space economy of the United States from 2012 to 2023, 1.3% a year after
  inflation ([BEA](https://apps.bea.gov/scb/issues/2025/03-march/0325-space-economy.htm),
  table 1), and a [forecast](https://www.arabnews.pk/node/2489981) of the world's from $630
  billion in 2023 to $1.8 trillion in 2035, which is 9% a year.

  | growth a year | the best | 8 programmes | 16 programmes |
  |---|---|---|---|
  | 0 | 2.569x with 1 | 3.421x, $1.80 bn | 5.687x, $2.79 bn |
  | 1.3% | 2.569x with 1 | 3.168x, $1.69 bn | 3.805x, $2.14 bn |
  | 3% | 2.565x with 2 | 2.951x, $1.74 bn | 3.613x, $2.46 bn |
  | **5%** | 2.544x with 2 | 2.813x, $1.89 bn | 3.340x, $2.66 bn |
  | 9% | 2.519x with 2 | 2.662x, $2.38 bn | 2.936x, $3.43 bn |

- With a hold in one piece and hubs that do not grow the best was two programmes, 2.774x, and
  thirteen reached every hub at 4.093x.
- **Trade between hubs does not pay.** Of 1,656 pairs of a good and a route, 97 gain
  anything, nearly all of them metal or oxygen out of `gto`, which hardly wants either: the
  asteroid's ship could have gone to the better hub itself. Water from `leo` to `cislunar`
  exactly breaks even, because both prices are the freight between them.

What it does not see: all programmes fly at the same time, which is the strict reading,
since some could follow others. A ship calls at one hub. A hub's demand is a limit a year
that somebody judged, and `useful` in the table is the judgement behind its price. What a
programme makes its hub grow by is not counted when it is picked, and a hub that grew does
not pay less or make more for itself. The offers are the best asteroids alone, so one that only
does well in what is left may be missing.

## What the model charges for

Each model below was a correction when it landed, and its flag exists to
isolate an effect, not to be left off. **When each one arrived is in
[`versions.md`](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md); what it charges for is here.**

`use_beneficiation` and `optimise_programme_scale` are not on this list: they
are questions ("ship concentrate or ore?", "how big a programme?"), not
subsidies withdrawn. The test is **"was the model getting something for free
before?"** Mission reliability, the learning curve and the cost of capital pass
it, and are **off by default since calc v1.22.0** for the reason
[insurance](#what-the-model-deliberately-does-not-charge-for) is: they price
something other than the physics and hardware of moving a kilogram. Each says
so in its own entry. One entry, orbital refuelling, is *withdrawn* rather than
charged.

### Gaps in what the model charged for

Time, rate, wear and the market: things that were happening to a real mission
and were not on any invoice.

**Low-thrust trip time** (`model_low_thrust_time`). Electric propulsion used to
pay a Δv penalty and nothing else; it flew its burns instantly on power it
never carried. A thruster's power fixes its thrust, so burning `m_prop` takes
`m_prop·(Isp·g0)² / (2·η·P)`: **high specific impulse buys propellant mass at a
quadratic cost in time-or-power.** The EP stage is sized to finish inside
`ep_target_thrust_yr` (3.0), and the array plus thruster/PPU mass that demands
goes into the same rocket equation as everything else.

The fuel it has to burn is the fuel the mission flies (`size_ep_on_flown_load`,
**default since calc v1.52.0**). Before that the stage was sized once a pass on a
provisional load, which under ISRU has no return fuel in it at all: the row still
said 3 years, and the engine it bought would have needed several times that to
burn what was made at the asteroid. `False` gives that model back.

The stage also pushes itself. A load that fills the rocket is sized with the stage
aboard; a lighter one, held down by the rock, the rig, the hold or the market, is
solved for the stage that burns its own fuel in `ep_target_thrust_yr`, its own
mass included. A stage that cannot push itself at any size is no mission. With a
stage for each leg (`separate_ep_units`) they burn one after the other, and the
row's `ep_thrust_yr` is the sum of the two. The time is divided so that the two
weigh least at launch, counting the fuel the return stage burns to bring itself
home: with both legs' fuel taken as given, a light load a long way from home paid
for an engine that mostly moved itself. A load the hold clips is solved again at
the hold's limit, so its stage is not sized for the load before the clip.

A stage that size makes the sizing loop back off further, and a loop that had backed
off never sped up again: one still closing in when its passes ran out was refused, a
mission that flies. With the switch on, such a loop doubles its step and gets as many
passes again, up to 156 in all.

What a mission flies is held to it at the end: one whose stage would burn more than 1%
past `ep_target_thrust_yr` on the fuel it settled with is refused. That was a loop that
ran out of passes on a stage sized for another stack, by up to twice the time. It is
also what tells the search how small a stage can be before it solves a mission.

✅  Validated against **Dawn**, the only mission to have flown this regime: at
its 2.2-3.0 AU operating distance the formula gives 5.0-9.3 years of thrusting
against ~5.9 actually flown. The 1/r² term does the work; evaluated at Dawn's
1 AU array rating the same sum gives 1.0 year and is nonsense. **If this check
ever passes that easily, the 1/r² term has been lost.**

**Launch windows** (`model_launch_windows`). Departure needs phasing and
alignments recur at the synodic period, so the expected wait after mining is
half a period. This punishes **NEAs hardest**, which is the opposite of the Δv
story: a body whose period nearly matches Earth's drifts in phase very slowly.

| Semi-major axis | Period | Synodic with Earth |
|---|---|---|
| 1.05 AU | 1.08 yr | **14.2 yr** |
| 1.13 AU | 1.20 yr | 6.0 yr |
| 2.70 AU | 4.44 yr | 1.3 yr |

⚠️  Accessibility in Δv and accessibility in *time* pull in opposite
directions, and only one of them was modelled before. **Do not assume a
low-Δv target is a fast one.**

**Bound-water liberation** (`model_water_liberation`). C/B/D-type "ice" is
water locked into phyllosilicates; it is baked out at ~700 K, not scooped.
Stage 3 charges **2,500 Wh/kg**, derived from heating the rock through
dehydroxylation plus the enthalpy of dehydration plus vaporisation, and
matching the 1-3 kWh/kg in the ISRU literature. It had been extracted free and
sold at full launch-cost-avoided. Off drops the bake-out draw for both kinds of
water, ISRU feed and cargo, in sizing and at settlement alike; the feed and its
propellant are still flown.

**Making ISRU propellant** (`model_isru_processing`, calc v1.32.0). Liberating
the water was the only processing an ISRU mission paid for in energy; splitting
it into hydrogen and oxygen and liquefying both was a flat, unsourced $50/kg
with no watt and no kilogram behind it. Stage 3 now states it per propellant
row: **hydrolox 15,200 Wh per kg made**, the low end of a 15.2-26.3 kWh/kg band
built from DOE's PEM electrolysis system figure (55 kWh/kg H2) and a NASA Glenn
20 K liquefier study (Johnson, AIAA ASCEND 2023), cross-checked by a whole lunar
water-to-hydrolox plant at 21.3 kWh/kg (Kleinhenz & Paz 2021). That goes through
the array. The plant that does it rides with the rig and is costed as the rig
is, at **7.28 kg of propellant a year per kg of plant**, which is that lunar
study's electrolysis-and-liquefaction half (tanks included, so an upper bound on
mass). Water burnt as it comes (resistojet, water ion, steam) states 0 and pays
nothing, and the flat $/kg is retired. ⚠️  **It moves almost nothing, and that
is a finding about the population, not about the term.** Hydrolox ISRU won 17%
of the calc 1.26.0 default cell only because electric missions were being
refused by the sizing-loop cliffs calc 1.27.0-1.29.0 removed; with those fixes
reverted on a sample the share returns, and this charge takes it to zero and
makes those rows a median 77% worse. See
[master v1.55.0](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#master-v1550--calc-v1320--transportation-v1230).

**Learning curve** (`model_learning_curve`, **off** since calc v1.22.0;
`learning_curve_rate` 0.85). The cumulative mean of a Crawford unit-cost curve
on the per-mission articles, capsule/lander and power system: 0.85 is the ratio
of nth-unit costs on doubling, not of cumulative averages. The amortised mining
rig is **excluded**, because it is one shared unit rather than N built, and a
curve on it double-counts. Exactly 1.0 at `nre_amortization_missions = 1`, so a
single-mission run is untouched either way; 0.44 at N = 100.

⚠️  **It is off because it prices a factory, not a mission.** A learning curve is
fitted to programmes that built dozens to hundreds of articles; the ladder here
routinely proposes N in the tens, and crediting them with serial-production
learning assumes an industrial base the run never modelled. It also runs in the
generous direction, which is the direction this model refuses everywhere else.
Set `model_learning_curve` True to restore it.

**The market model** (`market_model`, `"capacity_cap"` since calc v1.21.0).
The only term in Stage 4 that pushes back on programme size: N improves five
levers at once (NRE/N, autonomy NRE/N, the learning curve, the rig's share and
reliability growth) and this is the sixth. Without something here,
`nre_amortization_missions` has no stopping point and the objective is monotone
in N, so the search reports where the ladder stopped rather than an optimum.

Four models, and the choice is what the run is claiming about prices:

| `market_model` | price behaviour | what bounds a programme |
|---|---|---|
| **`capacity_cap`** | constant at any volume | a hard kg/yr ceiling per commodity |
| `single_mission` | constant | N pinned at 1, no search, no ceiling |
| `elasticity` | `(1 + Q/Q_market)^(-1/ε)` | the demand curve |
| `unbounded` | constant | nothing; a **diagnostic**, and the run says so |

**`capacity_cap`** holds the price flat and clips the quantity instead.
Everything inside a commodity's ceiling sells at the full price Stage 2 quotes.
How much one delivery may sell is how long the destination has
been accumulating since the last one: `cap × cadence / F` in steady state, and
`cap × mission_duration` for the first delivery, which arrives at a market that
has been importing from Earth for the whole outbound-and-back trip. Averaged
over a programme of N that is
`cap × [duration + (N−1) × cadence/F] / N`, which is exactly `cap × duration`
at N = 1 and converges on the steady state as N grows.

The ceilings go **into the payload knapsack**, which is the part that makes the
model behave: a load that caps out on iron keeps walking down the price order
and spends the freed hold space on whatever is next, rather than flying the
excess unsold. Per-item upper bounds turn an unbounded fractional knapsack into
a bounded one, which greedy still solves exactly, so this is a constraint
*inside* the optimiser rather than a clamp on top of it.

**What happens past a ceiling is `sell_surplus_at_discount`, and since calc
v1.22.0 the answer is that it SELLS.** A destination that absorbs 100 t/yr of
water at the quoted price does not become unable to take the 101st tonne; it
takes it at a price that clears, which is the entire content of a supply curve
sloping down. The surplus is sold at `surplus_price_fraction` of full price,
**0.5** by default. Set the flag `False` for v1.21.0's hard wall, where the
surplus earns nothing and is reported as unsold; that is what the whole 2026-09
campaign was measured on.

⚠️  **This can unbound the programme**, which is the objection to check first.
The marginal kilogram past a ceiling is worth strictly less than the one before
it: a bigger fleet delivers more often, so each delivery gets a shorter
accumulation window and a larger share of the load falls into the discounted
tier, and another ship adds its full cost against a falling marginal revenue.
That lowers marginal revenue without promising a turnover, because surplus sold
without limit at any positive constant price can leave cost/revenue improving
at every fleet size. So `max_fleet_ships` is a numerical bound, and the
fleet-bound hit rate and a cap-sensitivity check decide whether a reported
optimum is interior. A wall is the `surplus_price_fraction = 0` end of the same
model, and `1.0` removes the ceiling altogether.

**`surplus_price_curve` closes that hole, on by default since calc v1.52.0.** With it
the flat fraction is not read, and each kilogram past the ceiling sells for less than the one before, down a demand
curve of elasticity `demand_elasticity` that passes through the full price at
the ceiling. Only the cargo past the ceiling is cheaper; the load up to it keeps
its price. At the default elasticity of 0.5 no quantity ever earns more than
twice what the ceiling does, where the flat fraction pays for any quantity.
Just past the ceiling the curve pays MORE than half price, so a single mission
can come out better with it. `False` is the flat fraction above.

**In a concentrated load the discount changes what the ship carries, not just
what it is paid.** Each phase now appears in the knapsack twice, at full price
up to its ceiling and at the discounted price above it, and the greedy walk
interleaves them; a rich phase's half-price surplus can outrank a poor phase's
full-price allowance, and where it does, the optimal load carries it instead.
That is a different load from the one a wall chooses, not merely a differently
priced one. Raw ore cannot be reshaped at all, so there the surplus is simply
carried and sold at the discount.

Three output columns report it, kept apart because a price multiplier, a
discounted sale and a refused one are three different claims:
`market_clearing_fraction` is the share of the assembled load's gross value
that cleared, `surplus_payload_kg` is mass sold past a ceiling at the discount,
and `unsold_payload_kg` is mass that earned nothing. **The last two are
exclusive** and `verify.py` check 7 asserts it: under the v1.22.0 default the
mass lands in `surplus_payload_kg` and `unsold_payload_kg` is 0.0, and turning
the flag off swaps them over. ⚠️  The assertion carries a milligram floor,
because on the beneficiated path `unsold` is a difference of two sums that are
mathematically equal, and it can land one ULP off zero -- measured at
3.6e-12 kg against a 24-tonne payload.

⚠️  **The ceilings bind at the fleet sizes the model actually chooses.**
Cislunar's whole import budget is 100 t/yr and water's propellant share is
55 t/yr, against a median raw cadence of 1.384 yr and a median searched fleet
of **3**.

✅  **They were recalibrated in calc v1.21.1 and the LEVELS did not move**, on
the argument that they never were curve parameters: every row in
`IN_SPACE_ANNUAL_DEMAND_KG` is documented as an absorption budget, `geo` being
613 active geostationary satellites (McDowell's GCAT, Jan 2026; 550 until
mineral_value 1.13.0) at ~73 kg/yr of station-keeping propellant and
`mars_surface` being "a base that imports 20 t/yr". A kilogram delivered inside
a consumption budget genuinely displaces a launched kilogram, so it earns full
launch-cost-avoided; the curve, which had the price already quartered at exactly
the quantity the base needs, was the term using the number wrongly. What v1.21.1
did change is that the composition residual now has a ceiling at all. See
[calc v1.21.1](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#calc-v1211) for the derivation, and for the
quarter-ceiling alternative measured and declined.

⚠️  **`earth_surface` is unbounded whichever model you pick.** Its ceilings are
terrestrial production, 10¹² to 10¹⁵ kg/yr, so nothing binds and the cell stays
monotone in N exactly as it was under `elasticity`. A downmass or recovery
ceiling would fix that and does not exist yet.

**`elasticity`** is the v1.14.0 term, unchanged and still available.
`P/P0 = (1 + Q/Q_market)^(−1/ε)` against Stage 2's `annual_market_kg`, with
ε = 0.5 (precious-metal demand is inelastic). Returning 180 t/yr of platinum
doubles world supply and quarters the price; delivering 6.6 t/yr of water to a
Mars base that can absorb 11 t/yr cuts the price to 0.39. Without it,
`nre_amortization_missions` had no stopping point: you could amortise
development across a fleet whose output would have destroyed the price
justifying it.

⚠️  **Both models read the same ceilings**, and differ only in what they do
when one is reached: `elasticity` bends the price, `capacity_cap` stops the
sale. World production is USGS; the in-space absorption ceilings (LEO 500 t/yr,
cislunar 100 t, lunar surface 50 t, Mars 20 t) are **judgement, not
measurement**, since no such market exists. They are destination *totals* split
across commodity classes rather than a figure each commodity gets to itself, so
the Mars water ceiling is 0.55 × 20 t = 11 t/yr, and the ceiling follows the
**value route**, so anything flown home is bounded by terrestrial production.

⚠️  **A ceiling belongs to a market, not to a phase.** `silicates` and the
composition residual sell into one market (the residual is priced at the
silicates quote because that is what it is), so they draw down one pooled
allowance, consumed as it is spent. Until calc v1.21.2 each looked its ceiling
up per phase and a load could place twice the market; see
[calc v1.21.2](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#calc-v1212).

**Rig service life and terminal value** (`model_rig_service_life`). The rig was
amortised across `nre_amortization_missions` with no upper bound, so a
programme could spread one machine across 100 missions of two years each: 200
years of duty from something chewing rock. A 15-year life now *caps* the
amortisation, and the cap makes long-stay programmes markedly **more**
expensive, not less:

| Stay per mission | Missions one rig can serve | Charge vs. old flat ÷100 |
|---|---|---|
| 0.25 yr | 60 | 1.7× |
| 1.0 yr | 15 | 6.7× |
| 2.0 yr | 7 | **13.8×** |

Life remaining when the programme ends is credited at the salvage fraction
(0.50), but only when `nre_amortization_missions > 1`: a rig parked at an
asteroid nobody revisits is stranded, not an asset. A fixed N that does not
divide evenly buys whole rigs and credits each for its own use: N = 7 over two
rigs is 4 + 3 campaigns, and the cost of both, less both credits, is split
over the seven missions.

**Mission reliability** (`model_reliability`, **off** since calc v1.22.0).
Revenue was certain. With this on, expected revenue is
`p_launch(0.97) × exp(−T/MTBF)(30 yr) × p_mining(0.85)`, about 0.70 for a
five-year mission.

⚠️  **Off by default because two of those three numbers are assumptions, not
measurements.** Launch reliability is an observed rate over hundreds of
flights; the cruise term is an exponential on an assumed MTBF, and `p_mining`
is a judgement about a machine nobody has built. Multiplying the ANSWER by them
puts a ~30% discount into every headline ratio while leaving it exactly as
solid as the guess it came from. A default run now answers **what this costs if
it works**, which is the same framing that makes the two surface delivery
prices lower bounds; set `model_reliability` True for the risk-weighted
question. ⚠️  **Costs are still charged in full**, which is
both conservative and correct: you spend the money whether or not it works.
Insurance never entered this term, it replaced hardware on failure rather than
revenue, so calc v1.20.0 turning both premiums off changes nothing here.

`p_mining` is counted from the full flight record of regolith-contact
mechanisms, not from the failures alone:

| | Missions |
|---|---|
| **Succeeded** (10) | Apollo 15-17 drills/scoops; Luna 16/20/24; Stardust aerogel; Phoenix arm; Curiosity drill (feed mechanism failed 2016, recovered by feed-extended drilling); Hayabusa2 sampler + SCI impactor; OSIRIS-REx TAGSAM (121.6 g against a 60 g requirement); Perseverance corer; Chang'e 5 and 6 |
| **Partial** (1) | Hayabusa; projectile never fired, but contact dust was still collected and returned |
| **Failed** (2) | Philae's harpoon pyrotechnics; InSight's HP³ mole, which could not get purchase in Martian regolith |

That is **11/13 = 0.85** counting Hayabusa as the success it ultimately was, or
0.77 counting it as a loss. The canonical roster, with per-mission detail, is
the note in economicspace's `modules/transportation.py`.

The honest caveat: none of these is *sustained* mining. They are one-shot
collections of grams to kilograms, not a rig moving 200 kg/day for years. 0.85
is the demonstrated **mechanism** rate; sustained-operation exposure is carried
by the spacecraft MTBF term rather than double-counted here.

**Reliability growth** (`model_reliability_growth`, inert while
`model_reliability` is off, which is the default since calc v1.22.0).
`p_mining` used to sit at
its first-of-kind value however many missions a programme flew, the one place
the model was *pessimistic*. Duane/AMSAA: failure probability falls as a power
law in cumulative production, `q(n) = q_first · n^(−α)` with α = 0.30, near
the bottom of the historical growth rates in MIL-HDBK-189C's Table II
(0.27-0.64 for one-shot systems, 0.23-0.53 for time-based ones), which suits
hardware that flies once every few years with no test fleet. Capped at a 0.95 mature ceiling.

| Programme size | `p_mining` (fleet average) |
|---|---|
| 1 | 0.850 |
| 10 | 0.902 |
| 100 | 0.943 |

⚠️  Reported as the **mean over missions 1..N, not the terminal value**. NRE and
the rig amortise across the whole programme, so per-mission expected revenue
has to use the programme average; quoting the last mission's reliability would
credit every mission with heritage only the last one has. Exactly 0.850 at
N = 1. The table is a serial programme (F = 1). Heritage is what has flown, so
ships launched together all read the same point on the curve: wave `w` has
seen `w × F` flights, and 25 ships in one wave stay at 0.850 where 25 flown in
sequence average 0.923. A wave is assumed to see the results of the wave
before it, one cadence earlier; no separate correction delay is modelled. ⚠️  Launch and cruise reliability deliberately do **not** grow: launch
vehicles are already mature, and MTBF is a duration exposure rather than a
heritage question. Do not "complete" the model by adding growth to them.

**Cryogenic boil-off** (`model_propellant_boiloff`). Return propellant sits in
the tank from launch until the departure burn, years rather than hours. Loading
per kg actually burned:

| Hold | hydrolox (0.05%/day) | methalox (0.012%) | storable (0%) |
|---|---|---|---|
| 1 yr | 1.20× | 1.04× | 1.00× |
| 5 yr | **2.49×** | 1.25× | 1.00× |
| 8 yr | 4.31× | 1.42× | 1.00× |

Folded into an effective return Δv, which leaves the closed-form cascade exact:
since `m_return_prop` scales with `(R−1)`, inflating that term by `k` is
`R_eff = 1 + (R−1)k`. ISRU return propellant is exempt; it is manufactured at
the asteroid on departure. ⚠️  **That exemption is optimistic and not yet
charged**: the propellant is made over the whole stay (a median 1.27 yr on the
ISRU rows measured for calc v1.32.0), so the first hydrogen made is held that
long and either boils or needs a 20 K cryocooler running the whole time. It is
inert today, because charged hydrolox ISRU wins no sampled row, and it is an
open item rather than a decision.

**In-space manufacturing** (Stage 2). Raw Fe-Ni is not a pressure vessel, and
the gap used to hide inside the 0.70 utility factor: the refinery was assumed
into existence and never costed. Now explicit, ~$230/kg for metals:

- **Energy** at **$6.08/kWh**, the capital cost of a kilowatt-hour in deep
  space ($800/W-EOL over a 15-year life), roughly 100× terrestrial industrial
  power, which is why in-space processing is not obviously free. Metals take
  5 kWh/kg; terrestrial electric-arc steelmaking is 4-5 kWh/kg and there is no
  carbothermic shortcut in vacuum.
- **Plant** at **$200/kg refined**: $300k/kg of deep-space hardware at
  100 kg/yr throughput per kg of plant over 15 years.

Deducted from the *used in space* route only; material shipped down is refined
on Earth. ⚠️  **This deduction is the `model_refinery = False` path.** By
default since calc v1.25.0 Stage 4 values every phase before it and flies the
refinery instead, its energy through the array and its plant with the rig;
see [What the rock is made of](#what-the-rock-is-made-of).

### Mass flown and never billed, or billed and never flown

**The defect class to look for in this codebase first.** The mass cascade and
the cost cascade are written in different places, and nothing checks that every
kilogram in one has a price in the other. The one-line assertion that catches
the whole family is
`hardware_total_kg == mining_rig_kg + power_system_kg + ep_system_kg`, and
one release introduced three fresh instances while fixing three older ones.

**The electric propulsion stage.** The EP array and thruster were sized, pushed
through the rocket equation, and never passed to the cost model, so a 309 kW,
14-tonne electric stage was free and electric propulsion won missions on
hardware nobody had to buy. Priced in two parts, because they cost wildly
different amounts per kilogram: the **array** off the existing $800/W-EOL
power-system row, the **thruster and PPU** off a Stage-3 row at **$1.5M/kW**,
anchored on a NEXT-C flight string (7 kW, ~47 kg, in the $10-15M class) with a
$0.5-3M/kW range because high-power Hall systems buy down from there. ⚠️
Flagged soft: this pipeline sizes some missions at 300 kW, six times the
largest article ever built.

**Return-vehicle structure** (`return_structure_frac_of_payload`, 0.15). The
return vehicle's dry mass was a flat 500 kg however much it carried, so the
cascade loaded 125 tonnes of ore into a half-tonne can: **250:1
payload-to-structure**, against about 1.2:1 to 1.4:1 for Cygnus's cargo
module alone (Orbital's PCM figures, GR rc-423). Nothing caught it because the only other bound on returned
mass was the launch vehicle's fairing *volume*, which dense ore never fills.
The 500 kg is now a floor and 15% of the payload is added for tankage, primary
structure and cargo restraint. The closed-form solver carries the term exactly:
writing `g = s(1+f) − 1`, it reduces to the old expression when `f = 0`.

**Propellant tankage** (`model_tank_mass`). `density_kg_per_L` had been
computed for four releases and read by nothing. A tank's mass scales with the
**volume** it encloses, not with the propellant mass inside it, so leaving it
out was a straight subsidy to whichever propellant had the lowest density,
which is the same propellant that has the highest specific impulse: the error
compounded rather than cancelling. LH2 is 0.0708 kg/L against kerolox at 1.015,
fourteen times the tank per kilogram burnt.

`tank_kg_per_L` is derived per storage class and anchored on flight articles
rather than asserted. As a fraction of the propellant it holds: **iodine 0.2%**
(solid at ambient pressure), xenon 5.1% (Dawn's own tank), kerolox 2.7%, an APCP motor case 6.9%
against Star 48B's measured 6.2-6.5%, hydrolox 9.7% against Centaur III's measured
~9.7%, krypton 7.9%, cold gas 38%, and bare LH2 **53%**, which is what a
nuclear-thermal stage has to earn its 900 s against.

The closed-form solver generalises with two scalars rather than going
iterative: `k = 1/(1 − t(R_ret − 1))` on the return leg, where the tank flies
home inside the cargo's post-burn mass, and `k_out` on the outbound leg, where
it is staged at the asteroid. Both are exactly 1 at `t = 0`. 🚨  `t(R − 1) ≥ 1`
means **the tank cannot close**, and that is infeasible rather than expensive.

**Thruster scalability** (`thruster_kg_per_n`). The largest single correction
in the project, and the clearest statement of the defect class: **launch was
modelled as an integrated vehicle with a payload it can actually lift, while
in-space propulsion was modelled as a bare specific impulse.** One side had a
capacity limit and the other did not, so Stage 4 sized the electric stage on
power alone and buying enough kilowatts turned any row in the propellant table
into a cargo tug: 31.8% of cislunar winners were pulsed plasma thrusters and
24.3% electrospray, devices whose largest flown units make *micronewtons*,
being asked for ~7-10 N.

The gate is **mass, not a threshold**: thrust is momentum flux, `T = ṁ·ve`,
which owes nothing to efficiency, so Stage 3 carries kg/N per technology and a
device making µN/kg reports thousands of tonnes of thruster and dies in the
rocket equation on its own. The evaluable catalog halved and chemical
propulsion came back. ⚠️  Because it is a penalty rather than a cutoff, the
right test is not whether such devices *survive* but whether one ever **wins**,
and in both the 2026-08 and 2026-09 campaigns one did, at `mars_surface`.
That is the mechanism working, not leaking.

**Argon storage** (Stage 3). Not a flag but a reference-table fix, and the one
that moves numbers. The row carried liquid-argon density, which exists only at
87.3 K, *together with* a boil-off of zero: its own two comments read "liquid
NBP (cryogenic storage)" and "stored supercritical at ambient temperature",
three lines apart. Argon was winning ~25% of missions on that combination.
Split into the two articles that actually exist; see
[calc v1.12.0](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#calc-v1120--transportation-v1100).

**Cargo-water power plant** (`model_water_liberation`). The liberation energy
for water sold as cargo had sized an array that the cost model paid for and the
rocket equation never carried. The flag is unchanged; what changed is that the
array is now flown.

**Launch acceleration** (`max_payload_accel_g`, 15 g). Every real launcher in
Stage 3 is 6 g or less; SpinLaunch is 10,000 g, a light-gas gun 30,000,
StarTram 30. The column existed to disqualify them and nothing read it, so only
their `concept` status was keeping them out.

**Propellant tank fabrication.** $6,000/kg, Centaur-derived (~1,880 kg of
structure, a ~$30M stage less ~$20M of RL10). Tank mass had been flown and
launch-charged for a release and never built. It is 0.004-0.6% of mission cost,
median 0.012%, and it is kept precisely because it is small: **these are only
ever found by checking every term rather than the big ones.**

**Orbital refuelling** (`charge_tanker_flights`, **gated off**). Starship's
escape payload (27 t) *exceeds* its GTO payload (21 t). No propulsion system
can do that; the escape figure is for a vehicle topped up in orbit first.
Charging for it was briefly implemented catalog-wide, at **$1.08B on top of a
$90M launch**, and that is the **withdrawn** entry: Stage 4 has no
escape-direct scenario, so the charge was real but billed against a scenario
this module does not have. Gated behind `escape_direct_launch`, which nothing
sets, rather than deleted, so the day this module gains direct injection the
charge becomes correct and the column is already wired.

### Figures that were written down and never wired in

Both of these had sat in a Stage 3 reference table, correctly derived and
correctly cited, behind a note saying they were not modelled in Stage 4, and
Stage 4 does not load that table. They were quoted as known limitations for two
releases and nothing moved. **Writing a gap down had been mistaken for closing
it. A reference table nobody reads is not a model.**

**Volatile cargo containment** (`model_volatile_containment`). The pipeline
priced water at every in-space destination, charged the energy to bake it out
of phyllosilicate and flew the array that does the baking, and charged
**nothing** to stop it subliming across a four-year cruise. Not a rounding
term: the best cislunar missions are **~88% water by mass**, so the commodity
carrying the entire result was the one flying free. A sealed shaded hold at
0.05 kg/kg, *incremental* to the 0.15 ore restraint; the hopper holds the
cargo, the seal and the shade keep the volatile fraction from leaving. Charged
on water only, since carbon and organics are refractory at these temperatures
and ride in the hopper like rock.

**Eclipse and night-side power** (`model_eclipse_power`). Processing power is a
*continuous average* draw and the plant was sized straight off it, which is
only right if the rig is never in shadow. It stands on a rotating body. Two
terms: an array oversize of `[(1−f) + f/η]/(1−f)` = **2.11×**, which is a
sizing factor no W/kg figure could ever have absorbed; and storage sized on the
**body's own rotation period**, which finally makes `rotation_period_h`,
carried by Stage 1 from the start and read by nothing, a quantity the model
uses, so a slow rotator is genuinely a worse place to mine. Together they cost
**4.7×** at 1 AU and the median 10.2 h rotation, not the "roughly doubles" the
storage table itself estimated.

### Bounds that only bite at programme scale

⚠️  **These two are the only entries on this list that are inert at N = 1**, so
no single-mission figure moves for either, which also means neither can be
checked by re-running a headline.

**The rig's duty cycles** (`model_rig_trip_limit`). `life` is "Mining rig
service life" = **15 YEARS**, a figure whose own Stage 3 notes describe
corrosion, thermal cycling and radiation dose. Dividing it by the stay gave a
mission count, and **nothing anywhere bounded duty cycles**, so at a short stay
one rig was good for twelve consecutive digs on the strength of a number that
only ever promised it would not have rusted meanwhile. A rig parked between
campaigns ages slowly; one cutting rock does not. Stage 3 adds a maximum of
**5 trips** and the min of the two bounds is taken, so long stays stay
calendar-limited and short ones are cycle-limited, which is the correct way
round and was the entire gap.

**Programme calendar time** (`model_programme_calendar`). One rig digs one hole
at a time, so campaigns on a ship are strictly sequential, and the cost model
compounded each mission's up-front costs over that *mission's* own duration and
stopped, which for a programme assumes every mission happens at once. The lines
carried free are the **amortised** ones, bus NRE, autonomy NRE and the rig,
because those alone are bought once at t = 0 and divided across missions that
sell years apart. A mission's own articles are unaffected: shift a whole cash
flow later and its cost/revenue ratio does not move.

⚠️  Salvage gets the **reciprocal** series, because it is collected at the
*end*; compounding a refund forward alongside the cost it is netted against
would pay a bonus for taking longer to collect it. Both multipliers are exactly
1.0 at one campaign per ship, which is what makes the term inert at N = 1.

🚨  **AND IT IS INERT AT EVERY N AS OF CALC v1.22.0, BECAUSE IT IS TIME-VALUE
AND THE COST OF CAPITAL IS NOW OFF.** Both multipliers are exactly 1.0 at
`wacc = 0` by construction, so this flag charges nothing until
`apply_wacc_compounding` is turned back on. It is left ON rather than flipped,
because the flag means "charge the calendar the programme spans" and that is
still what the model should do the moment there is a rate to charge it at; the
run banner says which of the two states it is in rather than leaving a reader
to derive it.

## What the model deliberately does not charge for

The list above is what the model was getting **free** and now pays for. This is
the shorter list of the opposite kind: costs that are real, that a real
programme pays, and that this pipeline does not price because they are not the
question it is asking.

**The test for this section is that the charge would be RIGHT and is still not
asked for.** That is what separates it from the withdrawn orbital-refuelling
charge, which is *wrong* for this module and gated rather than declined, and
from the corrections above, which the model was getting free.

**The cost of capital** (`apply_wacc_compounding`, default `False` since calc
v1.22.0). Up-front costs were compounded at Module 3's **10%** WACC over the
mission duration, bucketed so an end-of-mission line is not inflated by the
whole span. A discount rate is a statement about *whose money this is* -- an
agency's, a sovereign fund's, a venture portfolio's -- and the model does not
know and should not guess. It is not a rounding term either: an up-front line
compounded over a 5-to-12-year mission is worth roughly **twice** its face
value, which is the same 2.12-2.38x multiplier measured on the insurance
premium, applied to every up-front line in the cascade. The rig's salvage is a
receipt at the programme's end, so with this on it sits in the end bucket and
is not compounded; with it off, the bucket changes no total and the credit
stays netted in the up-front column.

⚠️  **It takes the programme calendar charge with it.** `model_programme_calendar`
is time-value, and `programme_calendar_multipliers` returns exactly (1.0, 1.0)
at a zero rate, so that term is inert until the rate comes back. Duration still
binds through the dig, the launch windows, the rig's life and
`max_mission_duration_yr`, all of which are physical rather than financial.

**Mission reliability** (`model_reliability`, default `False` since calc
v1.22.0). See [its own section above](#gaps-in-what-the-model-charged-for) for
what it charges and where the 0.85 comes from. It is here because of what it
multiplies: `P` is a product of one measurement and two judgements, and
applying it to expected revenue puts both judgements into every headline ratio
while leaving the ratio exactly as reliable as they are. A default run answers
**what this costs if it works**; that is a lower bound in the same sense the two
surface delivery prices are.

**The learning curve** (`model_learning_curve`, default `False` since calc
v1.22.0). A Crawford curve at 85%. It prices a factory, and this pipeline does not
have one: the curve is fitted to programmes that built dozens to hundreds of
articles, and crediting a ten-mission programme with that learning assumes an
industrial base the run never modelled. Exactly inert at N = 1 either way, so
no single-mission figure in this project moves for it.

**Insurance** (`charge_insurance`, default `False` since calc v1.20.0). Module 3
prices two premiums, a **$1.5M** third-party liability flat and launch insurance
at **10%** of (launch + spacecraft book value), and until v1.20.0 every mission
was charged both. They are not wrong. They are out of scope: everything else in
the cascade is a mass, a Delta-v, a kilowatt or a flight-rate, and a premium is
priced off an underwriter's book. The two surface delivery prices are already
declared [marginal-transport lower bounds](#what-a-kilogram-is-worth) with no
NRE-style programme overhead in them, and a premium is exactly that kind of
overhead.

With `model_reliability` on, a premium would also count twice the risk that
term already takes off revenue; both are off by default, and the out-of-scope
argument above is sufficient on its own.

⚠️  **Turning it off is worth more than the invoice says**, because a
premium is an *upfront* line and so is multiplied by contingency and then
compounded at the upfront WACC multiplier: it is **2.4% to 4.3%** of total cost
and removing it improves the ratio by **5.5% to 9.6%**. The two are not
interchangeable; quote the improvement.

✅  **Launch insurance is essentially all of it.** The flat liability
premium lands at a median 0.03% to 0.05% of total cost. Full measurement, and
why the programme search makes insurance matter *more* rather than less, in
[calc v1.20.0](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#calc-v1200).

⚠️  **Every measurement committed before 2026-09 was taken with both premiums
charged**, the 20-cell campaign included; set `charge_insurance` True to
reproduce one. The 28-cell campaign is the first that was not.

**What is not on this list, and why.** Crew costs are absent because every
mission here is uncrewed, not because they were declined; Module 3 replaced its
legacy `Crew` line with the autonomous-control NRE, which *is* charged. Orbital
refuelling is not here either: that charge is gated because it is **incorrect**
for this module rather than out of scope, and `escape_direct_launch` re-arms it
the day an escape-direct architecture exists. The test for this section is that
the charge would be **right** and is still not asked for.

## Three values kept far from the nearest published figure

Four inputs stood furthest from anything published. Each was swapped for the
published figure on about 4,200 archived bodies at all eight destinations
(2026-12-21, [master v1.100.0](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#master-v11000--transportation-v1320--calc-v14913)).
One, the xenon tank, was adopted. The owner kept the other three, and this is
what each is worth. Ranges are across the destinations; worse means cost over
revenue rises.

| value | in the model | nearest published | best mission | median body | why it is kept |
|---|---|---|---|---|---|
| refinery output | 100 kg a year per kg of plant | 7.28 to 13.3: NASA's lunar water plant and Mars propellant plant (Kleinhenz and Paz) | 0% to 17% worse | 0% to 13% worse | those plants make water and propellant, and no like-for-like rate for a mineral refinery was found. **The model is optimistic by this much if a refinery is no faster than they are** |
| sintering energy | 1.0 kWh/kg | 19.2 to 27.2: microwave-sintered regolith simulant (Liu et al. 2025) | none (cislunar 0.1% better) | none | a denser product than a shielding block, and the answer does not depend on it |
| return structure | 0.15 of the cargo | 0.74 to 0.84: the Cygnus cargo module (Culbertson 2014) | 2.2 to 4.1 times | 1.9 to 2.4 times | a pressurised module for a crewed station is an upper bound for an ore carrier, not a benchmark |

**The return structure is the softest number the result rests on.** At
Cygnus's ratio the best case, Mars surface, goes from 1.60x to between 4.26x
and 4.72x, and the winning body changes at five destinations of eight. It has
no like-for-like source, and finding one would settle more than any other
input. None of the swaps, alone or together, makes a mission profitable.

## What the model does not capture

Stated plainly so results aren't over-read:

- **Nothing is viable, in any configuration.** Zero asteroids turn a profit on
  a default run, and that is the honest answer rather than a bug. Fixed costs
  (development NRE, autonomy NRE, rig, capsule, contingency) run to
  billions, while the best bulk material is worth a few dollars per kg on
  Earth. The best case the model reaches today, `mars_surface` delivery plus
  beneficiation plus a searched programme, costs 1.60x what it earns (see
  [every destination at this release](https://github.com/loggger101/economicspace/blob/main/README.md#every-destination-at-this-release-mars-surface-is-still-the-best-case)),
  and what put it there is the delivered price of a kilogram on Mars, not the
  asteroids. There is no "don't fly" option, so the ranking is really *which
  target loses least*. **Scale does not rescue it**: market saturation sees the
  programme's concurrent output, so the optimum programme size is interior.
- **Rank by `total_cost_usd / gross_value_usd`, not `profit_usd`.** Revenue is
  orders of magnitude below cost in most configurations, so `profit_usd`
  reduces to `-total_cost_usd` and `top_profitable()` becomes a pure cost
  ranking, a Δv table wearing a profit label. The search inside Stage 4
  optimises the same ratio (`selection_key`).
- **Cheap launch does not rescue this.** Launch is ~2.3% of a mission. Zeroing
  it entirely improves the ratio by 2.3%.
- **Launch prices are held at today's list for the whole programme.** A
  searched programme runs 10 to 20 years, and launch keeps getting cheaper:
  Terzi & Nicoli (2026) fit an experience curve of 21.2% per doubling of
  cumulative payload to orbit, and their conservative scenario puts the cost
  45% below today's by 2030 and 75% below by 2040. Every launch price here is
  the vehicle table's current figure, flat. **The direction of that error is
  not the obvious one**, because a kilogram in space is valued at the launch it
  avoids: a falling price cheapens every mission and every delivered price
  above LEO together, and [master v1.50.0](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#master-v1500--mineral_value-v1140--transportation-v1200)
  measured that pair, the other way round, as worth ~0.5% on the cost side
  against 0.8-5.5% on the revenue side. A projected launch price would make
  the in-space answers WORSE and help only `earth_surface`.
- **In-space utility fractions are judgements.** `IN_SPACE_UTILITY` and its
  per-destination overrides decide how much of the launch-cost-avoided each
  commodity captures, and no market exists to calibrate them against. They are
  the softest numbers in the pipeline, and the per-destination discounts added
  in v1.7.0 are softer still; they are judgements about economies that do not
  exist. They are held to running *downward* for that reason.
- **Low-thrust trajectories are sized, not optimised.** Trip time and power
  are now modelled (see [What the model now charges for](#what-the-model-charges-for)),
  but the EP stage is sized to a fixed target thrusting time rather than having
  its trajectory jointly optimised against payload and arrival date. Its Δv is
  the impulsive figure times `dv_penalty_factor`, 1.5 on every electric row,
  which spacecost takes as a mid-range of the 1.3 to 2 times the literature
  gives. No low-thrust solve has calibrated it. Prospector's Sims-Flanagan
  solver would (item 5 of
  [starred-repos' `THIRD-PASS.md` plan](https://github.com/loggger101/starred-repos/blob/main/THIRD-PASS.md#what-i-would-do-in-order)),
  but it needs pykep, which on Windows means conda or WSL, and it has not
  been run.
- **The mining rate has no flight heritage.** No one has sustained-mined an
  asteroid, so `mining_rate_kg_per_day_per_kg_rig` is an engineering
  assumption. It is a single obvious dial rather than a hidden infinity, but
  it is still an assumption.
- **The drill's cool-down is not on the clock.** Metzger, Zacny & Morrison
  (2020) report that drilling heats regolith enough that it "takes hours or
  even days" to cool back, so a rig that waits between operations digs at a
  lower duty cycle than its rate implies. There is no term for it: the stay is
  the dig at the rated mass rate plus the launch window. Read it into the
  mining-rate dial above, which is where any such loss would land.
- **Δv is analytic, not trajectory-optimised, and it is OPTIMISTIC.** The
  patched-conic estimator meets the target at an apsis and takes the whole
  inclination change at departure, using `a`, `e` and `i` only. Measured
  against a Lambert porkchop with real 3-D geometry over 400 sampled bodies, it
  understates outbound Δv by a **median 1.30 km/s (11.9%), on 86% of bodies**;
  against the three real missions whose published figures it is validated on it
  is low by a consistent **0.40 to 0.46 km/s**. Every campaign this project
  has run inherits that bias, the 28-cell one included, and every ratio in them
  is correspondingly favourable.

  ⚠️  **The obvious fix makes it worse.** The estimator also *over*charges the
  plane change, by a median 4.87%, and the two errors partially cancel;
  correcting only the overcharge increases the total error in every inclination
  band. Neither term should move without the other. Both measurements, and the
  validated solver behind them, are in
  [starred-repos' `FINDINGS.md`](https://github.com/loggger101/starred-repos/blob/main/FINDINGS.md).

  Three later measurements bear on it. The gap is the estimator's, not the
  check's: run on JPL Horizons' trajectories instead of two-body orbits, the
  Lambert porkchop moves by a median 0.0035 km/s
  ([F19](https://github.com/loggger101/starred-repos/blob/main/FOURTH-PASS.md#f19-f4s-oracle-is-not-the-problem-its-two-body-error-is-00035-kms)).
  Against JPL's NHATS list of the NEAs a mission could reach, the estimator
  ranks bodies with a Spearman agreement of 0.597. Prospector's closed form,
  which prices the departure heliocentrically, reaches 0.759, and moving the
  plane change to the match burn drops the shipped one to 0.316, so the rank
  error lies in how the apsis match is weighed against the departure, not in
  where the tilt is paid
  ([F10](https://github.com/loggger101/starred-repos/blob/main/THIRD-PASS.md#f10-prospectors-estimator-ranks-closer-to-jpl-and-the-plane-change-is-not-why)).
  And on 14 Earth co-orbital NEAs (median `a` 1.005 AU, `i` 1.43 deg) the
  one-way leg costs more than NHATS's whole round trip, by up to 0.30 km/s,
  which no correct estimate can do: the patched conic degenerates where the
  transfer ellipse is barely an ellipse
  ([F6](https://github.com/loggger101/starred-repos/blob/main/SECOND-PASS.md#f6-two-independent-delta-v-oracles-exist-and-neither-was-used)).
- **Launch windows are statistical, not ephemeris-based.** The synodic period
  gives an expected wait; the model does not compute actual departure dates,
  so it cannot tell you *which* window. As of catalog `1.2.0` the catalog does
  at least carry `element_epoch_jd`, so `mean_anomaly_deg` can be referred to a
  date; before that it could not, which made real phasing impossible rather
  than merely unimplemented.
- **For most NEOs the taxonomy is a guess, and the guess is a coin flip.**
  Nine in ten NEOs have no measured class and no measured albedo, so the
  catalog builder assumes an albedo from the orbit (S inside 2.5 AU, C beyond)
  and reads the composition off that. Scored against the 2,943 NEOs that do
  have a measured class, the class this rule gives is right about half the
  time, and a guessed C is C-complex only **29%** of the time; a fitted model of
  class from the orbit does no better than base rates. Granvik et al.'s
  debiased NEO population model, an independent instrument, disagrees with
  2,959 of the 3,460 guessed Cs. None of the albedo-guessed NEOs has a measured
  albedo in NEOWISE, SsODNet's datacloud or the lightcurve database that the
  catalog missed, so there is nothing cheaper to fix it with. The model prices
  the guess as a fact; [`checks/composition_range.py`](checks/composition_range.py)
  re-prices a body under each class it could be and reports the spread. Heat
  is not a second reason to doubt the water credited to the bodies that win:
  of the 364 water-carrying NEOs in the top thousand rows, none has better than
  even odds of having passed inside 0.2 AU of the Sun, where heating strips
  hydrated minerals, on Toliou et al.'s (2021) population model. The
  measurements are F11, F12, F16 and F17 in
  [starred-repos' `FOURTH-PASS.md`](https://github.com/loggger101/starred-repos/blob/main/FOURTH-PASS.md).
- **Small, fast-spinning bodies cannot hold the regolith the model digs.** A
  body that rotates faster than about two hours cannot keep an unconfined loose
  grain on its equator. That is all the rule establishes: it does not show the
  whole body is bare or cohesive rock, because a thin layer on a strong core can
  keep stable polar regions even with no cohesion while the body spins about a
  fixed axis (Sánchez & Scheeres 2020). A quarter of the NEOs with a reliably measured period spin
  that fast (a third if tentative periods are counted too), and every measured
  NEO fainter than H 28 does, at a median period near a minute and a half. The rows that lead a default ranking are bodies of that
  size. `rotation_period_h` sizes only the night-side battery by default;
  `CalcConfig.model_spin_limit` (off by default, so no number moves) declines
  every candidate on a body measured to spin faster than its lift period and
  reports the limit as `spin_lift_period_h`. Declining the whole body is a
  conservative screen and not a physical result: a resolved exclusion would need
  local latitude and slope, spin state and material strength, and the area of a
  static polar cap is not a mineable mass. A body with no measured period is
  not declined, because the rule would have to guess its spin. F13 and F18 in
  [starred-repos' `FOURTH-PASS.md`](https://github.com/loggger101/starred-repos/blob/main/FOURTH-PASS.md)
  are the measurements.
- **Two method questions are still flags, off by default.** A default run
  buys solar arrays at delivered rather than rated watts
  (`model_rated_array_cost`, the largest, near 1.7x on the cost per kg of a
  sampled run), and leaves a single electric stage behind for free on the way
  home (`carry_ep_home`, which most sampled rows do not survive). Since calc
  1.47.0 the default flies two electric units instead, an outbound one left at
  the body and a smaller return one that flies home (`separate_ep_units`,
  rc-246), and an Earth entry's heat shield scales with its entry speed
  (`scale_tps_with_entry_speed`, rc-134); see
  [master v1.85.0](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#master-v1850--calc-v1470).
  Whether one shared unit or two flies is searched per candidate since calc
  1.50.0 (`search_ep_layout`): the sizing loop is run to the end with the
  choice made afresh on every pass, with one unit throughout and with two, and
  the best of the three missions flies. Since calc 1.52.0 one unit and two each
  have a search of their own for the concentration ratio, and the better of the
  two flies. Releases
  [v1.63.0](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#master-v1630--calc-v1360) and
  [v1.66.0](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#master-v1660--calc-v1390) have each one's effect.
- **Sixteen more were flags and are the default since calc v1.45.0.** A
  default run now sizes a plant for a raw dig, offers both rendezvous
  apsides, ages a rig while it waits on windows, re-solves a hold the fairing
  clipped, ends the market window where the programme's last wave sells,
  holds a programme and its ISRU feed to what the body contains, refits a
  radioisotope plant over its ceiling, searches concentration past purity,
  also solves an oscillating sizing loop at half steps, tests surface escape,
  measures a concentrate at its own density, holds Earth-loaded propellant to
  the fairing, carries capture fuel through the cruise home, leaves the rig
  behind on repeat flights, and sells the hold that was engineered. Setting
  the sixteen to `False` reproduces calc v1.44.0;
  [release v1.73.0](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md#master-v1730--calc-v1450) names them and has
  what moved.
- **A mission that settles over a ceiling is solved again under it, up to four
  times.** The payload that meets the ceiling is worked out exactly, but the
  new solve re-sizes the plant and the stage and can settle a hair over in
  turn. The first three aim at the ceiling; since calc 1.50.0 the fourth aims 1%
  under it (`finish_settle_repairs`), the tolerance the sizing loop itself
  settles to, so a mission rescued there is up to 1% lighter than it could be.
  It stands in only for a refusal, never for a better answer.
- **A poorly known orbit costs a lost target, not a wrong Δv.** Many top-ranked
  bodies have orbits fitted to a few days of observations. Pushed through the
  Δv estimator, their orbit covariance barely moves Δv (a few m/s for most),
  because a short arc fixes the orbit's size, shape and tilt well. What it
  leaves loose is where along the orbit the body is, which the date-free
  estimator never reads. Propagated forward, most of the top-ranked bodies are
  never bright enough to observe again before 2036, and every one with a
  condition code of 7 or worse is either unobservable or lost, so no mission
  could be targeted at them. The model has no recovery or targeting cost and
  no notion of a body being lost. F14 and F15 in
  [starred-repos' `FOURTH-PASS.md`](https://github.com/loggger101/starred-repos/blob/main/FOURTH-PASS.md)
  are the measurements.
- **Composition is uniform.** Each asteroid is its taxonomy class's mean
  composition all the way through: no core/mantle structure, no regolith
  versus bedrock, no ore grade. Beneficiation concentrates *against that mean*,
  so the purity bound is the class's best phase rather than a real assay.
- **Beneficiation has no flight heritage either.** Magnetic and electrostatic
  separation in microgravity, on a rotating body, with no water and no
  gravity-fed classification, has never been demonstrated. The 0.90 recovery
  is borrowed from terrestrial flotation circuits.
- **Concentrate density is approximated by bulk density** in the volume cap. A
  metal concentrate is denser than the parent body, so the volume constraint
  is conservative.
- **The refinery works only during the stay.** It is flown and costed (energy
  through the array, plant with the rig, since calc v1.25.0), but refining on
  the cruise home is not modelled, so a raw mission's refinery is dearer per kg
  than Stage 2's fifteen-year deduction it replaces.
- **Boil-off hold time is estimated, not integrated.** It uses the Δv-derived
  cruise plus the stay, not an actual thermal model over the real trajectory.
- **C-type "ice" is bound water** in phyllosilicates, not accessible ice. The
  energy to liberate it is now charged (2,500 Wh/kg), but the extraction
  hardware, kilns, condensers, cold traps, is not sized or costed.
- **The duty-cycle alternative to a battery is not priced.** Night-side power
  *is* charged, since v1.14.0, but a rig could mine slowly in daylight instead
  of carrying storage, taking twice the stay rather than twice the plant.
  Where digging slowly is cheaper the model is now pessimistic. A free-flying
  array station-keeping off a small body would see almost no eclipse at all,
  and the pipeline cannot express that architecture either.
- **Boil-off cannot be bought down.** It is applied passively, so hydrolox
  pays the full 0.05%/day with no option to spend array mass and power on a
  zero-boil-off cryocooler. Conservative for hydrolox, but a gap rather than a
  decision.
- **Tank mass scales purely with volume.** The pressure term genuinely does;
  insulation and minimum gauge scale with area, so the model overstates the
  penalty on a very large tank and understates it on a small one. NASA's large
  NTP studies get an LH2 tank near 12-15% of propellant mass; this model says
  53% at the tonne scale its stages actually work at. The direction is chosen
  deliberately, the propellants that most want a generous tank model are the
  speculative ones.
- **Non-Earth launch origins are not modelled.** Stage 3 lists a lunar mass
  driver and a lunar space elevator, both roughly two orders of magnitude
  cheaper per kg than any rocket. Stage 4 departs from Earth and prices a
  discrete launch, so it cannot read either; their payload figures are annual
  throughput. They are markers for an architecture the pipeline does not have,
  not inputs to it.
- **Sails and tethers cannot be sized at all.** Anything propellantless has no
  mass ratio, so the rocket equation reports that it moves any payload for
  free. Doing it honestly needs a thrust-limited trajectory solver, the same
  thing missing from the EP stage, so they are excluded rather than allowed
  to report infinity.
