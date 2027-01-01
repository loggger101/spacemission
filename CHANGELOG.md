# Changelog

Three numbers, and they mean different things:

    pipeline_version               the MODEL, stamped into every row it writes
    spacemission.__version__       the PACKAGE release, what an application pins
    spacemission.ES_CORE_VERSION   the Rust ENGINE it uses, whose releases are in
                                   rust/es_core/CHANGELOG.md

A change that moves any number a run produces moves the model's stamp. A new
stamp is not evidence that a number moved. A package release that moves neither
the stamp nor a number says so.

calc 1.50.0 and everything before it is in economicspace's
[versions.md](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md):
the releases with the measurement behind each, and the config fields and output
columns every stamp added, which is what says whether an archived CSV can
answer a question.

## 0.7.0 - 2027-01-01

**calc `1.52.0`: numbers move.** The electric stage is sized on the fuel it burns. Each
asteroid gets the mining rig, the burn time and the load that make its best mission. The
price falls as a market fills up. A reactor can fly, and rockets nobody can book cannot.
Cargo lands on the Moon and Mars on a rocket, and the two surfaces stop being the best
places to sell.

### The stage and the rig

- **`size_ep_on_flown_load`** (True; False is calc 1.51.0's stage). Until now the stage
  was sized on a provisional load. With fuel made at the asteroid that load has no
  return fuel in it, so the engine was several times too small and the row still said it
  burned for 3 years: 39% to 56% of the rows of the last full run, `gto`'s best among
  them, whose engine needed 18. The switch was there and off since calc 1.39.0, waiting
  for a bound of its own. Turned on, it had faults, repaired here:
  - two units (`separate_ep_units`) divided their burn time wrongly;
  - and as if the unit for the way home flew itself home for nothing. It burns part of the
    fuel it is sized on, so a lighter one needs less. With a light load and a long way home
    the two weighed up to several times the least that does, or never closed. They are
    solved outright now, for the least. Every sixteenth asteroid of the catalog has 784,915
    missions at the eight places: 64,267 got better, half of them by at least 6%
    (`earth_surface`) to 36% (`cislunar`), and 6,135 more fly. 308 are worse, half by less
    than 0.1% and one by 3.8%, where a search settled on another load or ship: at one size
    of rig 132 of 1,800 are better and none is worse. No best case moves. The tables below
    were measured before this;
  - a load held down by the rock, the rig, the hold or the market got a stage up to 13%
    too small, because the stage's own mass was left out of what it pushes;
  - the sizing loop slowed down when it swung and never sped up again, so it could stop
    before it had settled. Where the extra passes were not enough it now doubles its
    step and goes on, to 156 passes at most.
- **A mission whose stage would burn more than 1% past `ep_target_thrust_yr` is refused.**
- **`search_rig_size`** (True; False flies `mining_hardware_kg` for all, as calc 1.51.0).
  The 2,000 kg rig first, then every doubling and halving from 500 to 32,000, then
  `rig_size_narrowing_rounds` (2) rounds of the sizes between, eleven at most, each a whole
  search. A rig costs and digs in proportion to its mass, so this is also the search over
  how many rigs a ship carries. No body gets worse.
- **The pre-filter and the combo bound know the lightest stage a mission can carry**, so
  neither has to give up on electric missions. Without that the run took 16 to 36 times as
  long as 0.6.0; with it, 3.2 to 4.7.

**Measured** on `data-2026-12-03b` and `prices-2026-12-02c` in Rust, 20,000 asteroids a
destination, cost over revenue against calc 1.51.0. The last two columns are the best 300
of the last full run:

| destination | close, before and after | better | worse | median body | best 300, median | best case |
|---|---|---|---|---|---|---|
| `mars_surface` | 11,079 to 12,877 | 60% | 40% | -3.7% | -6.3% | 1.6005x to 1.5054x |
| `lunar_surface` | 8,056 to 3,954 | 94% | 6% | -18.6% | -1.6% | 2.7859x to 2.7344x |
| `mars_orbit` | 12,058 to 13,807 | 62% | 38% | -3.3% | +14.0% | 4.6088x to 4.4152x |
| `cislunar` | 10,104 to 8,806 | 64% | 36% | -1.3% | -4.7% | 4.9030x to 4.4721x |
| `geo` | 10,367 to 9,741 | 62% | 38% | -2.1% | +22.4% | 6.9701x to 6.4322x |
| `gto` | 11,400 to 13,322 | 59% | 40% | -0.4% | +6.5% | 9.4187x to 8.5785x |
| `leo` | 11,383 to 13,307 | 60% | 40% | -1.0% | +6.6% | 17.5147x to 17.1924x |
| `earth_surface` | 11,517 to 13,451 | 60% | 38% | -3.5% | -1.7% | 5887x to 5845x |

- **Both directions are real.** The stage alone makes many missions dearer, because they
  now carry the engine they need. The rig then wins part of it back, or more than all.
- **Bodies stop closing at `lunar_surface` (4,325 of 8,056), `cislunar` (1,594 of 10,104)
  and `geo` (1,119 of 10,367).** Every one flew water made at the asteroid through an ion
  engine, and no engine that burns that fuel in 3 years fits the rocket. Given 6 years
  every one of them closes again.
- **`ep_target_thrust_yr` (3 years) is a judgement, and it decides a lot**, as it did
  before this release. The best 300 at each destination all do better at 4 and 5 years: by
  a median 4% to 13% at 4. Their best cases stop gaining at 5 to 8, but for
  `mars_surface`'s, which still gains at 10. Waiting costs little here, because no cost
  of capital is charged. It is not moved.
- **Small rigs suit ordinary bodies, and the smallest is a judgement.** 28% to 51% of the
  sampled bodies end at `rig_size_min_kg`, 500 kg. One of the 2,400 leaders does.
  Ten end at 16,000, the largest it could then be, all at `earth_surface`. With 1,000 kg as the smallest,
  `mars_surface`'s best case is 1.5190x and the other seven are the same.
- No mission is viable.
- **Time:** 3.2 to 4.7 times the processor time of 0.6.0 on the same 20,000 (the stage
  alone is faster, 0.6 to 0.9). A sample predicts a full run to a factor of about 5.

### The burn time, the load, the price and what may fly

- **`search_burn_time`** (True; False burns `ep_target_thrust_yr` for all). From
  `burn_time_min_yr` (1.5) to `burn_time_max_yr` (5.87, the most any spacecraft has
  burned: Dawn). Nearly every mission goes to the longest, because waiting is nearly free
  here. It is searched with the rig: see MODEL.md for the order.
- **`search_load`** (True; False flies the most the mission can carry). Smaller loads,
  with how hard to concentrate them, over `load_search_rounds` (4) rounds from the best
  mission. Leaders gain 1% at most, up to 4% at `mars_surface`.
- **`surplus_price_curve`** (True; False is the flat `surplus_price_fraction`). Each
  kilogram past a market's ceiling sells for less than the one before it.
- **`allow_development_hardware`** (True; False flies only what has flown). A reactor for
  the plant and the electric stage (`reactor_fixed_kg`, `reactor_kg_per_kw`,
  `reactor_usd_per_w`), and four engines. It is no best mission at any destination.
  It opens far, dark asteroids, whose missions are dear.
- **`vehicle_access`** (`"on_sale"`; `"any"` is the search before). Leaves out NASA's SLS
  and rockets whose last flights are sold.
- **`land_on_rockets`** (True; False lands on the engine of the cruise). Every leading
  mission to the Moon and Mars cruises on an ion engine, and that engine was setting down
  30 to 90 tonnes with a few newtons. A landing stage does it now, carried from Earth
  and back. On Mars `mars_landed_fraction` (0.30) of what enters the air is cargo on the
  ground, as for the goods from Earth its price rests on, and the rest costs
  `mars_entry_system_usd_per_kg`. 0 lands on the heat shield and 800 m/s of fuel.

**All of the above on, against calc 1.51.0**, before the depots and the makeup below, on the
same catalog and prices, 4,000 asteroids a destination. The best case is of the 300 leaders
of the last full run, and of the 1,183 leaders of either surface for the two of them:

| destination | close, before and after | median body | worse | best case |
|---|---|---|---|---|
| `mars_surface` | 2,249 to 3,939 | +73.9% | 1,551 | 1.6005x to 4.1324x |
| `lunar_surface` | 1,624 to 3,650 | -51.7% | 495 | 2.7859x to 3.3447x |
| `mars_orbit` | 2,445 to 3,937 | -39.3% | 0 | 4.6088x to 4.1678x |
| `cislunar` | 2,044 to 3,783 | -52.1% | 1 | 4.9030x to 4.3260x |
| `geo` | 2,087 to 3,936 | -61.7% | 168 | 6.9701x to 6.1265x |
| `gto` | 2,288 to 3,972 | -51.0% | 6 | 9.4187x to 8.1400x |
| `leo` | 2,286 to 3,972 | -47.5% | 60 | 17.5147x to 15.5312x |
| `earth_surface` | 2,310 to 3,974 | -44.8% | 0 | 5887x to 5448x |

- **At the two surfaces the landing is what makes a body worse.** With
  `mars_landed_fraction = 0` the best case at `mars_surface` is 1.4885x. All of this is on
  the published prices. On spacevalue 0.12.0's, which this release goes with,
  `mars_surface` goes from 3.6039x to 7.8603x and `lunar_surface` from 4.2081x to 5.2185x,
  and `mars_orbit` is the best place to sell.
- **Everywhere else, every body that got worse had flown the stage that was too small.**
  On the fuel it carried, each would have burned for longer than its 3 years. So had
  every one at the surfaces before the landing was put right.
- 11% to 26% of the bodies fly a reactor, and none of the leaders.
- With `apply_wacc_compounding` on, the leaders want 3 to 4 years of burning, not 5.87,
  and cost about twice as much over revenue.

- **No ship on a rocket engine is held back by the landing stage.** One could land on the
  engine it cruises on. Allowed to at the Moon, at 749 asteroids, the closest still cost 27%
  more.

### Depots, and ships that fly again

- **`max_launches_per_ship`** (8; 1 is one launch a ship). Several launches put a ship
  together and fill it in low orbit. The search tries 1, 2, 4 and 8 on the rockets no other
  one beats.
- **`reuse_ships`** (True). At a depot in orbit a ship hands over its cargo, is refitted
  (`ship_refit_fraction`, 0.10 of a new one, in `ship_turnaround_yr`, half a year) and goes
  out again, for `ship_life_yr` (30). Its fuel and everything new on it pays the freight to
  that depot, and it is done only where it is cheaper than a new ship.
- **`programme_launch_years`** (30; 0 is one rig after another never). The next rig takes
  over when one is worn out, so development is spread over more loads and no more is sold a
  year.

On spacevalue 0.12.0's prices, before the makeup: 60 spread over the last full run's
leaders, and 200 spread over the catalog:

| destination | best case | median leader | best ordinary one | median ordinary one |
|---|---|---|---|---|
| `mars_orbit` | 4.1678x to 2.8348x | -32.0% | 5.5085x to 4.4488x | -27.7% |
| `cislunar` | 4.3260x to 2.8451x | -33.2% | 7.9686x to 6.1568x | -27.0% |
| `lunar_surface` | 5.3012x to 4.0933x | -29.2% | 6.0638x to 4.4977x | -32.3% |
| `geo` | 6.3350x to 4.5348x | -27.3% | 11.0556x to 8.8401x | -23.9% |
| `gto` | 8.4251x to 5.4577x | -34.7% | 15.2947x to 12.9323x | -26.2% |
| `mars_surface` | 7.8920x to 7.1118x | -16.5% | 8.5636x to 7.3734x | -22.4% |
| `leo` | 16.0337x to 10.6449x | -29.2% | 24.3464x to 19.8356x | -22.3% |
| `earth_surface` | 6140x to 4944x | -15.1% | | |

- **The three limits are scenarios, and the result leans on them.** Of 191 ordinary
  asteroids at `cislunar`, 179 fly all eight launches. With no cost of capital a long
  programme costs nothing extra, so nearly every one takes the 30 years it is given.
  With a quarter of one fairing for a hold, whatever the launches, it was the hold that
  limited half of the leading missions to `cislunar` (149 of 300) and most of those to `geo`
  (233 of 300) and `leo` (199), which the next section is about.
  What each does to the best case is at the end of the next section.

### A hold in pieces

- **`hold_in_pieces`** (True; False is one piece). A ship that stays in orbit has its hold in
  as many pieces as it has launches, joined there. The search flies 1, 2, 4 and 8 pieces
  after one another and the load search then takes what pays; `hold_pieces` is how many the
  cargo fills, and each is a launch.
- **`hold_fairing_share`** (0.25) is the share of a fairing one piece takes, until now a
  number in the code.
- **`rig_size_max_kg` is 32,000 now**, first 16,000 in this release. A ship with more hold
  wants more of a rig: at 16,000 kg the limit held 47 of 100 leaders to `cislunar`, 53 to
  `gto` and 28 to `leo`; at 32,000 it holds 3, 1 and none, and at 64,000 nothing moves
  again. The best case is the same at all three, and up to 6% is gained by one below it.

With everything above on, 300 leaders and 300 spread over the catalog:

| destination | best case | median leader | best ordinary one | ordinary ones that gain |
|---|---|---|---|---|
| `cislunar` | 2.8322x to 2.5688x | -7.8% | 5.9985x, the same | 80 of 289 |
| `mars_orbit` | 2.8348x to 2.6492x | -8.0% | 3.9462x to 3.7338x | 162 of 298 |
| `geo` | 4.1254x, the same | -0.4% | 8.8401x, the same | 4 of 299 |
| `gto` | 5.2994x to 4.7057x | -7.8% | 10.9994x to 10.8535x | 57 of 299 |
| `leo` | 9.1806x to 8.7186x | -1.6% | 18.3792x to 18.2220x | 35 of 299 |

- No mission of the 2,984 is dearer than with one piece and rigs to 16,000 kg. The larger
  rigs by themselves cost 11 of them up to 1.4%, where the search went another way and
  stopped beside the best; 276 gain by them. The three other destinations have one piece.
- **What limits a leader is no longer the hold**: 24 of 300 at `cislunar`, 38 at `geo`, 39 at
  `leo`. Two or three pieces are what most take, and five at `leo`.
- **Nearly all of the launches are full.** 44 missions of the 2,984 fly launches that only
  their hold needs, all of them leaders. A launch is paid by the kilogram, so those are
  flattered: with the whole of every rocket paid, one of the best ten at `cislunar` would
  cost a tenth more. The best cases would move by about 1% at most. In the middle a leader
  with a hold in pieces fills 95% to 100% of its rockets.
- It takes about 1.6 times as long.

The scenarios again, now with all of it on: 100 leaders with one thing moved at a time, the
best case and the median leader's change.

| | `cislunar` | | `mars_orbit` | |
|---|---|---|---|---|
| as released | 2.5688x | | 2.6492x | |
| no depot: one launch, one trip | 4.1522x | +59% | 4.1135x | +58% |
| a hold in one piece | 2.8322x | +8% | 2.8493x | +9% |
| at most 2 launches a ship | 2.8322x | +13% | 2.8903x | +18% |
| at most 4 | 2.6020x | +3% | 2.6647x | +6% |
| at most 16 | the same | 0 | the same | 0 |
| a piece takes 15%, 35% or 50% of a fairing | the same | 0 | the same | 0 |
| **a hold of 25% of the cargo's mass, not 15%** | 3.0834x | +20% | 3.1371x | +22% |
| a refit at 25% of a new ship | 2.7591x | +5% | 2.8209x | +4% |
| a refit at 50% | 3.0764x | +14% | 3.0715x | +10% |
| a ship that lasts 15 years | 3.0355x | +22% | 3.3659x | +15% |
| 2 years between trips | 2.6694x | +4% | 2.7286x | 0 |
| programmes of 15 years | 3.1101x | +15% | 3.0647x | +13% |
| programmes of 10 years | 3.1101x | +16% | 3.1127x | +16% |

`hold_fairing_share` was a guess that mattered, and does not any more: a ship short of room
takes another piece. What a hold weighs (`return_structure_frac_of_payload`) is now the
softest number under the leaders: joined holds a tenth of the cargo heavier would cost more
than joining them gains.

### What the asteroid is made of

- **`model_full_makeup`** (True; False is the detailed phases). Reads AsteroidCatalog
  0.22.0's `comp_makeup`: all of the asteroid by mineral, 9 to 29 a type, where up to 40% of
  one was rock with no name. Each is sold as the kind of good Stage 2 says it is
  (`sold_as`). A catalog or a price table without it runs as before, and says so.
- **`refine_rock`** (False). A plant that takes rock apart into oxygen and metals. No
  asteroid of 328 was better for it at the published plant: see MODEL.md.

Best case and median change, without the makeup and with it, on 60 leaders again and 400
spread over the catalog:

| destination | leaders | median | ordinary ones | median |
|---|---|---|---|---|
| `mars_orbit` | 2.8348x to 2.8348x | 0 | 4.0548x to 4.0548x | 0 |
| `cislunar` | 2.8451x to 2.8451x | 0 | 6.1049x to 6.1875x | 0 |
| `lunar_surface` | 4.0933x to 4.1077x | +0.18% | 4.4977x to 4.6573x | 0 |
| `geo` | 4.5348x to 4.5348x | 0 | 8.8401x to 8.8401x | 0 |
| `gto` | 5.4577x to 5.4577x | 0 | 12.7201x to 12.7202x | 0 |
| `mars_surface` | 7.1118x to 6.7536x | -0.06% | 7.3734x to 7.3734x | -12.8% |
| `leo` | 10.5993x to 10.6417x | 0 | 19.2346x to 19.3905x | 0 |
| `earth_surface` | 4646x to 4646x | +0.01% | 7014x to 7014x | -14.0% |

**With everything on**, the best of all 300 leaders (400 of the surfaces' 1,183):
`cislunar` 2.5688x, `mars_orbit` 2.6492x, `lunar_surface` 4.0351x, `geo` 4.1254x, `gto`
4.7057x, `mars_surface` 6.6631x, `leo` 8.7186x. No mission is viable.

With a hold in one piece and `allow_development_hardware` off six of the seven were the same: one of the 2,300
leaders flies any. At `mars_surface` one leader does 1.6% better without it, 6.6305x, because
the search went another way and stopped beside the best. More to choose from can cost a body
that much.

Most asteroids move by a few percent either way, because what was called rock now has a name
and a price of its own. The furthest is one at `lunar_surface`, 28% dearer.

### A ninth destination: the solar system

- **`delivery_destination` takes `solar_system`**, with spacevalue's table of the same name.
  Every asteroid is tried at the seven hubs in space and its row is the best one's, with
  seven columns more, `ratio_at_leo` to `ratio_at_mars_surface`. Held to the seven runs by
  themselves: 2,827 asteroids, 455,387 cells, none different.
- **Then programmes to all of the hubs, in markets they share** (`spacemission.economy`):
  each hub buys so much a year, and the programmes are picked one at a time in what the
  others left. New: `economy_programmes` (40), `economy_offers` (30) and three tables,
  `economy_programmes.csv`, `economy_hubs.csv` and `economy_goods.csv`.
- **A hub that asteroids supply grows, and wants more of everything** (`hub_growth_per_yr`,
  5% a year for one that gets all it wants; 0 turns it off). An assumption between a measured
  1.3% and a forecast 9%. The best is two programmes, 2.544x, against one, 2.569x, and at
  about 3.4x the economy sells 2.75 billion dollars a year, against 1.80; MODEL.md has the
  table. With it off all 7,327 cells of the three tables are what they were without it.
- **It can take the seven hubs' finished results in place of flying them again**
  (`hub_results`, a path with `{}` for the hub's name; "" by default, which flies). Each
  asteroid's row is then read from its best hub's file. Held to a run that flew everything:
  19,961 asteroids, 40,236,610 bytes, and the three economy tables, all the same but for the
  day; 6 minutes in place of 19 on the same busy computer. Files of another version, place or
  catalog are refused, and 60 asteroids a hub are flown again and have to come out the same to
  the bit. That finds most other settings, a contingency of 0.2000001 among them, and can miss
  one that moves few missions.
- `DESTINATIONS` and `HUBS` name them; `DELIVERY_ARCHITECTURES` still has eight rows, since
  nothing is delivered to the solar system itself.

### Faster

Everything above made an asteroid 70 to 100 times the work it was in 0.6.0. It takes a
fortieth of that time now, in three rounds.

- **What cannot win is not flown.** Once an asteroid has a mission, each design the bound
  leaves open is asked again, more closely, whether anything it can fly is better. Since the
  second round so is each concentration ratio inside a search, and each mission kept before
  its load is searched (`rust/es_core/src/reach.rs`). The question knows more of what a
  mission must pay: the refinery, the plant that makes fuel, the heat shield of a stage flown
  home, and that a ship is not back before its engine has done burning.
- **The least electric stage a mission can fly** (`_flown_stage_floor`) solves the way out
  and the way back together. It left out the fuel the unit for the way back burns on the
  way out.
- **A solve that would repeat another** is not made, what the rungs of the programme
  ladder share is worked out once, and what an asteroid is made of is read once and not at
  each of the 11 to 25 settings tried on it.
- **Most designs are ruled out once and not at each size of rig** (third round). When the
  usual rig has been priced, one question asks which designs could win with any rig at all
  (`_every_rig`), and again when something a tenth better is found.
- **The question knows that an asteroid runs out**: a small one cannot fill a long programme
  of big loads, so what is paid once has fewer missions to be spread over.
- **One electric stage and two units each have a ratio search of their own**
  (`_layouts_searched`, third round). Every ratio was solved for both: at `mars_orbit` the
  two units took more than half of that time and won one ratio in 28. Their search is not
  made where nothing in it can beat the other's best.
- **An electric stage at its least** (above) is solved in two tries and not up to thirty, and
  is what the bound takes it to be, so more is ruled out.
- **The load search is in Rust**, and a design's steps hand on plain fields and not lists of
  names.
- **Two searches go in another order, a third looks further and a fourth is made twice**,
  the only parts of this that can change an answer besides that stage:
  - a bigger hold is looked for from the best mission with a smaller one, at its burn and on
    its power, the sizes nearest its rig first, and only where it comes within
    `_HOLD_WITHIN` (1.5) of it. It was a search of its own from nothing;
  - at the longest burn the sizes of rig that win most go first, from `_USUAL_RIG_KG`
    outwards. It went from the configured size;
  - a ship on a reactor is looked for from a little worse than the best on solar power
    (`_SUPPLY_WITHIN`, 1.1), since searching its load helps it more. 16 of 4,748 missions
    were up to 3.8% worse without, and none is worse with it;
  - the ratio's search for each layout, above: of 791,050 missions 101 are better, by 3.8%
    at the most, and 23 worse, by 0.9% at the most. None is lost and no best case moves.

**Measured** in Rust on 12 processes, as the milliseconds each asteroid past the first 600
adds to a stride of 20,000:

| destination | before | first round | second round |
|---|---|---|---|
| `cislunar` | 94.7 | 20.1 | 4.8 |
| `geo` | 161.2 | 24.0 | 5.5 |
| `mars_orbit` | 175.8 | 33.2 | 8.5 |
| `gto` | 165.2 | 29.3 | 5.0 |
| `leo` | 146.7 | 21.3 | 3.2 |
| `lunar_surface` | 28.3 | 7.1 | 3.0 |
| `mars_surface` | 44.0 | 11.5 | 2.6 |
| `earth_surface` | 43.7 | 19.3 | 4.0 |

Every sixteenth asteroid of the catalog, 99,805 at each of the eight, then took 4,295
seconds: 5.4 milliseconds an asteroid and destination, a fifth more than the small samples.
After the third round it takes 1,502, with the engine tuned as below.

**The third round**, in paired runs against the second, 250 asteroids at a time, and the
time for every sixteenth asteroid of the catalog:

| destination | third round | and tuned | second round | third, tuned |
|---|---|---|---|---|
| `cislunar` | -50% | -58% | 590 s | 207 s |
| `geo` | -59% | -65% | 660 s | 210 s |
| `mars_orbit` | -54% | -60% | 848 s | 311 s |
| `gto` | -54% | -61% | 674 s | 227 s |
| `leo` | -51% | -58% | 427 s | 156 s |
| `lunar_surface` | -55% | -61% | 290 s | 113 s |
| `mars_surface` | -47% | -54% | 289 s | 125 s |
| `earth_surface` | -42% | -48% | 517 s | 152 s |

Tuned is the same engine built with a recording of what it does most
(`-Cprofile-generate`, `-Cprofile-use`). It gives the same bits. The engine of this release
is built without.

**What the first two orders change**, of the 14,152 missions that 1,800 asteroids at each of the
eight have: 49 are worse, by 2.0% at the most, and 26 better, by up to 3.9%. No best case
moves. **Nothing else moved a result:** with the two orders as they were, all 14,152 are the
same to the bit before and after the second round, as they were over the first. So is an
economy of 20 programmes, 107,043 cells. Twelve asteroids at each place are the same in Python
as in Rust, and the bounds hold at all eight. `verify.py check` against the tree before finds
one asteroid of 386 moved, in the `raw` cell, by 1.3%, and none with the orders as they were.
Every sixteenth asteroid of the catalog flies at each place without a stop.

**The closer test has no twin in Python, and it was wrong once.** An engine that flies what
it rules out as well found none that would have won in 150 asteroids at each destination,
and then four in 4,800: where all that can be dug is dug, a load between two minerals can
need another piece of the hold where the lighter end of that stretch does not, and that
load was never asked about. Mended, it ruled out no winner in 6,000 asteroids at each of the
eight, nor in 600 at three of them with sixteen settings changed one at a time.
`checks/reach_destinations.py` flies this now, and a planted fault fails it.

**With everything off** every row is calc 1.51.0's to the bit: `verify.py`'s four cells.

**An older limit stays:** a load that swings is repaired four times at most. In 1,920
checks at a fixed rig, four had a smaller load that did better: two by 0.6% and 1.9%, and
one body by 32% at two destinations.

**Checked:** `verify.py check`: every pruner on and off and serial against parallel the
same, no body worse with the rig searched than at one size.
The search was held to 287 pairs of a rig size and a burn time on 164 bodies, leading and
ordinary ones at five destinations: at most 1.5% dearer than the best of them, and in the
middle 0.1% or less.
Check 8 flies every rocket now, on sale or not. Its planted floor was caught by none once
SLS was left out, whose launch alone is dear enough to come near what an empty ship costs.
`checks/bound_destinations.py` holds at all eight destinations (at `earth_surface` no
sale it sampled was capped, as in 0.5.0). Rust and Python agree, and skipping agrees with
not skipping, on samples at all eight. `stage4.py` has `--burn-search` and `--load-search` beside `--rig-search`, and its quick
presets leave all three off, as the gate's steps do but for two. Four of the Rust gate's steps were
repaired, none for a fault in the engine: the pre-filter's planted fault did not reach
the new stage's floor; no step searched rig sizes, so the planted starting key could not
show, and two steps now do; and the two faults planted in the last repair are flown on the
stage before this release, because with this one a last repair almost never decides a
mission. spacesheet's worksheet derives the best mission at each destination to the bit.

**Config fields added:** `search_rig_size`, `rig_size_min_kg`, `rig_size_max_kg`,
`rig_size_narrowing_rounds`, `search_burn_time`, `burn_time_min_yr`, `burn_time_max_yr`,
`search_load`, `load_search_rounds`, `surplus_price_curve`, `allow_development_hardware`,
`reactor_fixed_kg`, `reactor_kg_per_kw`, `reactor_usd_per_w`, `vehicle_access`, `land_on_rockets`, `mars_landed_fraction`,
`mars_entry_system_usd_per_kg`, `max_launches_per_ship`, `hold_in_pieces`,
`hold_fairing_share`, `reuse_ships`, `ship_life_yr`,
`ship_refit_fraction`, `ship_turnaround_yr`, `programme_launch_years`, `model_full_makeup`,
`refine_rock`, `economy_programmes`, `economy_offers`, `hub_growth_per_yr`, `hub_results`.
**Output columns added:** `mining_rig_kg`, the rig the mission flies; `ep_burn_limit_yr`,
the burn time its stage is sized for; `load_limit_kg` and `load_limit_ratio`, the smaller
load the search settled on, blank where there is none; `landing_stage_kg`, inside
`m_dry_return_kg`; `launches_per_ship`, `hold_pieces`, `rigs_in_a_row`, `ships_built` and `reflown_share`,
how the ships were filled and flown again; `full_makeup`, `comp_class` and
`rock_taken_apart`, what the asteroid was read as. `power_source` can say `fission`, and the
manifest beside a result has `makeup`, what each type is made of.
The engine is es_core 1.1.0.

## 0.6.0 - 2026-12-26

**calc `1.51.0`, unchanged: no number moves.** The Rust engine has a version and
releases of its own, so a release that leaves the Rust alone builds nothing.

Until now `es_core` had the package's version, and the model refused any other. Every
release so rebuilt the same Rust for three systems, 12 to 21 minutes each time, and
economicspace then typed three new checksums: the engines of 0.2.0, 0.3.0, 0.4.0 and
0.4.1 were built from identical sources.

- `es_core` starts its own line at `1.0.0`, released under the tag `engine-1.0.0`. A
  release of the model has no files any more; `spacemission.ES_CORE_VERSION` names the
  engine it uses.
- Every build says which Rust it was made from: `es_core.SOURCE`, a fingerprint that
  `build.rs` compiles in. The model uses the one `spacemission.ES_CORE_SOURCE` names and
  no other. This replaces the comparison of versions and commits, which a build made by
  hand passed with any Rust in it. The engines of 0.2.0 to 0.5.0 have no fingerprint and
  are not used.
- `rust/es_core/source_id.py` works the same fingerprint out in Python, and `--write` puts
  it where the model reads it.
- A result's manifest has `rust_engine`: the version and fingerprint of the Rust that ran,
  or null when the Python did. Nothing said which until now. `engine_version` and
  `engine_commit` are this package's, as before.
- CI tests the engine file people download, whenever the one a commit names is published.

**For an application that pins this**: `es_core` is now at
`releases/download/engine-1.0.0/`, no longer beside the package's release.
`calc.write_result_manifest` takes the engine that ran as its fourth argument.

**Measured** on `data-2026-12-03b` and `prices-2026-12-02c` at `cislunar`, against 0.5.0,
each with its own engine: a searched and beneficiated run gives the same result file to
the byte, over 4,000 asteroids in Rust and 300 in Python. `verify.py check` against a
0.5.0 baseline finds its four cells identical and every other check holds. The engine's
source differs from 0.5.0's by the line that says which source it is; the whole Rust gate
passed on 0.5.0's, and with that line on 0.4.1's (115 steps), and was not run a third
time. 0.5.0's own engine is refused, and so is one built from Rust with a comment changed.

No config field or output column is added.

## 0.5.0 - 2026-12-26

**calc `1.51.0`: numbers move.** The two searches that end at the spacing of a grid
end closer to the best: how hard to concentrate, and how many ships.

- **`concentration_narrowing_rounds`** (4; 0 is calc 1.50.1 to the bit). The sweep of
  seven ratios, its half step and the stretch past purity are as they were. Then each
  round prices the geometric middle between the best ratio that closed and the nearest
  ratio already priced on either side of it, closed or refused. The rounds only add
  ratios, so alone they make no body worse.
- **`refine_every_fleet_size`** (True; False is calc 1.50.1 to the bit). The refinement
  of the fleet ladder prices every size between the rungs on either side of the best
  one. It priced four at most, and on the default ladder 9 ships never.

The bounds that prune combos and rungs hold for any ratio and any fleet, and are
unchanged. The smaller loads tried when a body cannot feed a programme are set by the
coarse ladder, and are unchanged too.

**Measured** on `data-2026-12-03b` and `prices-2026-12-02c` in Rust, 20,000 asteroids a
destination, 86,461 that close in all, cost over revenue against calc 1.50.1:

| destination | better | mean gain | median body | worse |
|---|---|---|---|---|
| `mars_surface` | 79% | 1.72% | -1.38% | 1 |
| `lunar_surface` | 89% | 0.66% | -0.01% | 0 |
| `mars_orbit` | 77% | 1.01% | -0.68% | 1 |
| `cislunar` | 76% | 0.71% | -0.67% | 0 |
| `geo` | 84% | 0.79% | -0.66% | 0 |
| `gto` | 81% | 0.67% | -0.70% | 18 |
| `leo` | 82% | 0.59% | -0.32% | 0 |
| `earth_surface` | 50% | 1.86% | -3.96% | 0 |

- **Most of it is the ratio.** The fleet alone gains a mean 0.002% to 0.08%.
- **20 bodies are worse, by 2.6% at most**, and every one flies another ratio: a better
  fleet at one ratio of the sweep moves the centre the rest of the search closes in on.
  They are the same 20 with the fleet's change alone.
- No body closes that did not, none stops closing, and none is viable.
- **All eight best cases stand** (the best 300 of the last full run flown at each):
  `mars_surface` 1.6042x to 1.6005x, `lunar_surface` 2.7878x to 2.7859x, `geo` 6.9903x to
  6.9701x, `leo` 17.5554x to 17.5147x, the others unmoved. None of the 2,400 is worse.
- **Time:** a third more. 100,000 asteroids took 125 s where 0.4.1 took 93 at `cislunar`, and
  157 s for 121 at `mars_surface`, about 17 s of each the start-up, runs alternated. Two
  thirds of it is the ratio: the rounds price only 7% to 21% more candidates, but those
  are beside the best and priced to the end, where many of the sweep's are refused early.

**With both at their old values** every row of `verify.py`'s four cells is calc 1.50.1's to
the bit, in Rust and in Python, and so are the 32,801 sampled at `mars_surface`,
`cislunar` and `gto` against that release's published runs.

**Checked:** `verify.py check` against 1.50.1's baseline: the raw cell identical, the
three that search changed as meant, every pruner on and off and serial against parallel
the same, no body worse. `checks/bound_destinations.py` holds at all eight destinations
(at `earth_surface` no sale it sampled was capped, so the capped rung's ceiling is not
tested there). The Rust gate's 118 steps pass, two of them after a repair to the step
itself, neither to the engine: `verify_helpers.py --expect-defect` read the learning curve
alone and could not have caught the fleet's planted fault, so it now names the helper it
expects to differ; and the finer searches moved all eight bodies that
`planted_optional_defect` was flown on off the missions it changes, so the step has eight
new ones. spacesheet's worksheet derives the best mission at each destination to the bit.

Two config fields are added and no output column. `calc.fleet_refinement` and
`calc._fleet_refinement_cached` take the switch as an argument whose default is the new
rule. es_core has two more planted faults, one for each search.

## 0.4.1 - 2026-12-26

**calc `1.50.1`, unchanged: no number moves.** A run at `earth_surface` is no longer
called stale.

Nothing is repriced on Earth, so spacevalue's table for it has no in-space columns, and
three of those are on the list of columns the model reads. From 0.2.0, which made that
list whole, to 0.4.0, every `earth_surface` run said `The input is STALE` and had
`stale_tables` in its manifest, and spaceruns archives no result that has it. No result
was lost: no full run is on record with those releases.

`ready.LEAVES_OUT` says which columns a destination's price table never has, and
`ready.gaps` does not count them as missing from a table that says it is for that
destination. Any other column is still missed there, and those three still are at every
other destination and in a table that names none.

**Measured** on `data-2026-12-03b` and `prices-2026-12-02c` in Rust, against 0.4.0:
20,000 asteroids at `earth_surface` (11,572 rows) and at `cislunar` (10,202) give the
same result files to the byte, and the published rows of calc 1.50.1 in every column but
`catalog_date`. At `earth_surface` the manifest no longer has `stale_tables`, and
spaceruns' check of a finished cell takes the result it refused.

No config field or output column is added.

## 0.4.0 - 2026-12-26

**calc `1.50.1`, unchanged: no number moves.** What goes on before a run and after
it is out of `calc.py`.

**`calc.py` is 505 KB, from 562**, and 1,092 lines shorter. What is left in it is the
model and its search.

- `loading.py` reads the tables: each CSV, the parsed catalog's cache, a split catalog
  put together again, and which phase and price column the model sees.
- `checking.py` has the checks a run makes of its tables and settings, and the list of
  what it warned of.
- `writing.py` has what a run leaves: the result as a frame, its CSV, the manifest,
  the summary, and looking a body up.

Every switch is still `calc`'s, and what moved is handed the ones it needs, so setting
`calc.CONFIG` or `calc._NATIVE_CSV` works as it did. `calc` still offers every name
that economicspace, spaceruns and spacesheet read from it. Thirteen private ones that
nothing else read are only in their new file.

**Measured** on `data-2026-12-03b`, against 0.3.0: every result file is the same to the
byte, and so are its manifest and what the run printed, times aside. That is 22 cells and
136,986 rows: all eight destinations in Rust, raw and beneficiated, on 15,969 bodies
each, and three of the destinations again in Python on 300. The whole of `verify.py
check` passes against a baseline 0.3.0 wrote, the cargo cells of
`checks/cargo_golden.py` have the hashes 0.3.0 gave them, and spacesheet derives a
mission this release wrote, all 96 quantities to the bit.

No config field or output column is added.

## 0.3.0 - 2026-12-26

**calc `1.50.1`, unchanged: no number moves.** The asteroid catalog can be a fifth
of the size.

**A split catalog.** An AsteroidCatalog release now also has its catalog as two
files: the columns that are read, one row a body, and what each class is made of,
once, where the whole catalog writes one of 32 compositions out on every row.
Installed as `asteroid_catalog.csv` and `catalog_composition.csv`, they are joined
when the model loads them. A whole catalog loads as it did.

- Which of the two it is given shows from the columns (`ready.split`), so there is
  no setting to get wrong. A leftover table beside a whole catalog is not read.
- A run is refused when the table is missing, is another build's, or lacks a class
  the catalog names: such a body would be worth nothing, and say nothing.
- `calc.with_composition(asteroids, table)` is the join, for a program that reads
  the catalog itself. The result's manifest names the release of both files.

**Measured** on `data-2026-12-03`, 1,596,882 bodies. The model's load of the
catalog takes 12 s where the whole file takes 48, and holds 1.46 GB in memory where
that holds 3.24 (pandas 3.0.5; 11 s against 42, and 2.58 GB against 5.09, under
2.3.3). Under both, all 47 columns it loads have the same type and the same values
on every body.

And no number moves: on a sample of 15,969 bodies, the 16 default and one-mission
cells of the eight destinations are 0.2.0's in Rust on the split catalog, every row
and column but the day of the run. Four on the whole catalog are too, and six in
Python on 300 bodies are the same bytes from either.

**One config field**: `composition_file`, a path, `"catalog_composition.csv"`. No
output column is added.

The recorded cargo calls in the tests also hold under pandas 2, which calls a text
column `object` where pandas 3 says `str`; the test took that for a moved number.

## 0.2.0 - 2026-12-25

**calc `1.50.1`, unchanged: no number moves.** The package is in more files, needs
fewer packages, and its Rust can be downloaded instead of built.

**The Rust engine is on the release**, one file each for Windows (x86-64), Linux
(x86-64) and Linux (arm64), for every Python from 3.12 on: README, "The Rust
engine". Each is the file CI held to the Python on that system, and `SHA256SUMS`
has their checksums. `es_core` has the package's version now, says which commit it
was built from, and is not used beside another release or commit.

**What a hold is worth is back beside the model.** `spacevalue.cargo` is
`spacemission/cargo.py`, and its Rust is `rust/es_core/src/cargo.rs`, line for line
`v0.10.1`'s. A run needs numpy and pandas and nothing else, so no release of
spacevalue or spacecost can stop one, and Rust mode needs one extension and not
two. Its tests came with it: recorded calls, a fuzz against the Rust, the rules.

**`calc.py` is 560 KB, from 693.** `calc` still offers every name it did.

- `settings.py` has `CalcConfig`, every default and what each setting is for.
- `trajectory.py` has the Delta-v from an orbit to each destination and back.
- `dials.py` has which settings a screen should show, in which group, and their
  limits, for economicspace's dashboard.
- `ready.py` has the check of the tables before a run. It needs the standard
  library alone, and `stage4.py` and economicspace's launcher both read it.
- The measured run times went to economicspace, whose banners quote them.

**Every warning a run prints has a code**, and the result's manifest lists the
codes with the tables the run read. `verify.py` check 9 holds the two together.

**Breaking for a program that imported** `spacevalue_cargo_rs`,
`_runtime.require`, `_runtime.SPACEVALUE_TAG`, `calc.MEASURED_CELL_SECONDS` or
`calc.MEASURED_DEST_SECONDS`.

**The measurement**, against 0.1.2 on 15,969 bodies spread over the catalog:

- 16 of 16 result files byte-identical from Rust: eight destinations, each with
  concentrated ore and a searched programme and with neither. 6 of 6 from Python,
  on 300 of the bodies at three destinations.
- One file for every Python costs no speed: the default cislunar sample takes 32 s
  with it and 32 s with one built for 3.13 alone, over four runs of each in turn.
- spacesheet's pages for 16 missions say the same, but for the lines of source
  they cite.

No config field or output column is added.

## 0.1.2 - 2026-12-25

**spacevalue `v0.10.1`, calc `1.50.1`.** No code here changes, and on the same
tables no row does. The stamp moves because this is the model that is flown on
the price release built from that tag, `prices-2026-12-02c`, whose numbers are
not `prices-2026-12-02b`'s: a row says by its stamp which of the two it read.

- **`spacevalue.cargo`, the part this model imports, is `v0.9.2`'s** with the
  comments left out, and so is the Rust that `es_core` links.
- **What the prices move**, the default cell on 20,000 bodies spread over the
  catalog, the old table against the new, paired by body:

  | destination | bodies | best case | paired median | the most any body moves |
  |---|---:|---|---:|---:|
  | `mars_surface` | 11,142 | unmoved | -0.00003% | -0.001% |
  | `lunar_surface` | 8,169 | unmoved | none | -0.001% |
  | `mars_orbit` | 12,030 | unmoved | none | -0.008% |
  | `cislunar` | 10,202 | unmoved | none | -0.010% |
  | `geo` | 10,445 | unmoved | none | -0.035% |
  | `gto` | 11,457 | unmoved | none | -0.057% |
  | `leo` | 11,444 | unmoved | none | -0.028% |
  | `earth_surface` | 11,572 | -0.80% | -0.77% | -9.7% |

  A minus is a lower cost for what it earns. The same bodies close, and none
  turns a profit. The best case is the sample's, not the catalog's.
- No config field or output column is added.

## 0.1.1 - 2026-12-25

**A new install reads its tables the way the recorded numbers were measured.**
calc stays `1.50.0`: the package's Python is 0.1.0's but for two comments and
the version, and the Rust is 0.1.0's, so no number, column or default moves.

- `stage4.py` refuses an economicspace checkout's live folder in whatever case
  it is typed; on Windows another case opens the same folder. The package's
  code is as it was at 0.1.0.
- Links to economicspace's older release notes and its LESSONS.md open them at
  its tag `notes-v1.105.0`, where they stay whole.
- MODEL.md no longer says the downleg from Mars exceeds every price on Earth:
  it exceeds platinum's, not gold's, rhodium's or iridium's. No number moves.
- MODEL.md's table of what a kilogram sells for is at the pinned prices; it had
  mixed three dates. Platinum is now worth nothing on the Moon as well as at
  Mars. `check_docs.py` has a new check, `prices`, that derives every cell.
- The log of the run behind calc.py's measured wall clocks came from
  economicspace, into `runtimes/`, and `check_docs.py` has a new check,
  `runtimes`, that holds every one of them to it. economicspace's checker read
  four of them, and only after a repin.
- README has the guide to `profitability_catalog.csv` that was in
  economicspace's, and says which cost columns are already sums of others:
  adding up every one counted the hardware twice. `check_docs.py` has a new
  check, `columns`, that holds every column it names to calc.py. A test holds
  the progress line to what economicspace's dashboard reads.
- The package asks for pandas below 3.1, whose CSV reader moves the last digits
  of a run. 0.1.0 names no limit, so installed on its own it takes the newest.
- samebytes v0.6.0, whose host check asks how pandas reads a decimal: v0.5.0
  said a pandas 3.1 host matched. `platform_reference.json` is recorded again
  with the new answer, on one host and the lock file's packages; every earlier
  one is as it was. An arm64 Mac differs on it whatever the pandas, so runs
  there are compared with a tolerance.

## 0.1.0 - 2026-12-24

**The model leaves economicspace**, with the Rust engine, the harnesses that
check them and the documents that describe them. calc stays `1.50.0`: no
number, column or default changed.

- `modules/calc.py` is `spacemission/calc.py`. economicspace's `modules.calc`
  is this module, so every name read or set there still works.
- What it took from economicspace's `modules/_runtime.py` is
  `spacemission/_runtime.py`. It installs nothing: another spacevalue than the
  pinned one is refused, with the command that fixes it.
- An application names itself with `register()`. economicspace does, and the
  tables' stamps are compared with the modules that wrote them as before.
- New: `stage4.py`, which runs the model from here on tables economicspace's
  Stages 1 to 3 wrote, with the flags of its `run_pipeline.py`.
- New: `checks/install_prices.py`, which makes a folder price another
  destination without running a stage.
- `verify.py` keeps its check numbers. Check 6 recomputes a Stage 2 table, so
  it stayed in economicspace as `verify_stage2.py`.
- A result's manifest names the engine's commit as well as the application's.
- An `es_core` that pip built from another commit than the model's is not used,
  and the message names both. Until now only its interface was compared, so a
  build left behind by an earlier release could have run without a word.
- `rust/es_core/bitsame.py`, the rule every comparison of Rust with Python
  uses, is stricter. It took `{1: x}` for `{1.0: x}`, `{0.0: x}` for
  `{-0.0: x}`, `{1}` for `{1.0}` and a date for another with the same count in
  another unit, and it raised on an array. Each is in its self-check now.
