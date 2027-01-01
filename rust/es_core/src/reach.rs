//! Whether a combo can still beat the mission in hand (spacemission 0.7.0).
//!
//! `Parsed::bound` answers for a combo before anything is known, and prices its
//! programme at the shortest dig there is: many campaigns a rig, many flights in
//! a row, ships that hardly ever wear out.  A mission worth flying digs for
//! years, and gets few of any.  Here the question is asked once a key is in
//! hand, so it is a yes or no, and it is asked one stretch of digging at a time:
//! where `[lo, hi]` kilograms are dug the stay is at least `lo`'s, and with it
//!
//!   * a rig makes at most T campaigns (`rig_trips_per_ship`, which falls as the
//!     stay grows) and has aged at least as much at each;
//!   * at most S campaigns follow one another (`_launch_slots`, likewise);
//!   * a ship is back no sooner than `a` launches later and flies at most `t`
//!     times.  The first `a` launches of a line and one in `t` of all take a new
//!     ship, so of L launches at most `L - max(a, L / t)` are flown by one that
//!     is back, and of its rigs, which leave every w-th launch, only those past
//!     the first `a` can be.  How long a ship is away is its stage's burn, and
//!     one that burns for less is heavier by as much: each is priced at the
//!     longest burn that has it back so soon (`lines`).
//!
//! Every one of those limits is loosest in the longest line, so for each number of
//! campaigns a rig, w <= T, one line is priced: the longest, in the largest fleet.
//! What is left of the cost is `payload_bound`'s, and so is its proof: for a fixed
//! w the cost is concave and the sale linear on each cell of (payload, feed), so
//! `cost - x sale` is least at a corner.  A stretch whose corners all lose is done
//! with, one that does not is halved, and a stretch too short to halve is a yes.
//!
//! THE ROCK RUNS OUT.  A programme digs no more than the body has, so where at least
//! `lo` is dug each time it has at most `body / lo` missions, however many rigs and
//! ships share them (calc's `max_n`; one is always allowed).  That caps T, S and the
//! missions the development is spread over, and is constant in a stretch as they are.
//!
//! Three things a load takes are linear on those cells as well, and are left out
//! of the first bound: the room it fills, phase by phase (`shape` refuses more than
//! the hold has, and a hold sent up in pieces refuses a load that needs no more of
//! them than the search before it had), the power that concentrates it, refines it
//! and dries its water, spread over the longest dig of the stretch, and the sealed
//! store its volatiles ride home in.  The room is a limit, so the cells are cut
//! where it runs out.  Fourth is the refinery, which has the stay to put the load
//! through: it is bought and flown as the rig is.  A combo none of whose loads needs its pieces is out of reach
//! of any key.
//!
//! FUEL MADE THERE is dug as well: q kg for each kilogram that lands, at the least.
//! What is dug is then the feed and that, together under the most a rig digs
//! (`settle2a` refuses more), and the feed is what is left.  How much more than q a
//! mission digs is not known, so its feed may be anything less: the sale is the most
//! that feed gives, and what a load takes is that of the lightest work, no store and
//! the densest phase, whatever is in it.  The making takes power and a plant.
//!
//! A RANGE OF RIGS is asked about as one (`slow`, `LoopGrid.run`).  Everything here is
//! asked at some load and some amount dug, and at both a bigger rig costs more, lifts
//! less, digs sooner and may dig more.  So a rig as light and cheap as the lightest,
//! that digs as fast as the fastest, costs no more and flies no less than any of them,
//! but for its power: that is what the digging takes at the slowest one's rate, and
//! what runs over the longest dig has the slowest one's time (`work`, `plant`).  A ship
//! is back soonest at one end of the stays there are, which are from the fastest's at
//! `lo` to the slowest's at `hi` (`lines`).  The cost bends twice, where each of the two
//! has dug its first stay out: down at the slowest's, which leaves it concave, and up at
//! the fastest's, where the stretches are cut.  A range of burn times is one at the
//! longest: a stage that burns for less is priced as any that does.
//!
//! The question is asked in four places: of a combo at every rig and burn time at once
//! and before its search (both `combo_loop.rs`), of one ratio inside a search (`may_at`,
//! `frame::Solver`), and of a mission kept before its loads are searched (`loads.rs`).  A no leaves it unpriced and
//! nothing else changes: `audit_reach` prices it all the same and stops the run if it
//! wins.
use crate::frame::Parsed;
use crate::prefilter::{self, FlownFloor, Sc};
use crate::{cargo, cost, evaluator, py_max, py_min, Outcome};

/// What `bound` worked out for a combo on its way.
#[derive(Clone, Copy)]
pub(crate) struct Flight {
    pub pass1: Outcome,
    pub sc: Sc,
    pub tps_frac: f64,
    pub payload_ub: f64,
    pub duration_floor: f64,
}

/// A stretch this short is not halved again.
const NARROW: f64 = 1.02;
/// Nor are more than this many looked at.
const STRETCHES: usize = 48;
const TRIPS: usize = 12;
/// Burns looked at in a stretch, and lines.
const BURNS: usize = 4;
const LINES: usize = 1 + TRIPS * BURNS;
/// Phases `none_near` has room for.
const PHASES: usize = 32;
const REL: f64 = 1e-9;
const UP: f64 = 1.0 + REL;

/// What a load comes to: dollars, m3, Wh to make it ready, kg that ride sealed, kg
/// of work for the refinery.
#[derive(Clone, Copy, Debug, Default)]
struct Load {
    usd: f64,
    m3: f64,
    wh: f64,
    sealed: f64,
    work: f64,
}

impl Load {
    /// `self * a + other * b`
    fn mix(&self, a: f64, other: &Load, b: f64) -> Load {
        Load {
            usd: self.usd * a + other.usd * b,
            m3: self.m3 * a + other.m3 * b,
            wh: self.wh * a + other.wh * b,
            sealed: self.sealed * a + other.sealed * b,
            work: self.work * a + other.work * b,
        }
    }
}

/// The phases down to one, by price: the share of the feed they make up, what
/// that comes to per kg of feed, and a kilogram of the last.
#[derive(Clone, Copy, Debug)]
pub(crate) struct Fill {
    share: f64,
    all: Load,
    each: Load,
}

/// The work of a stretch: kg dug at the least, and what a Wh and a kg-year come to
/// over the longest it may dig, in W and in kg.
#[derive(Clone, Copy)]
struct Work {
    dug: f64,
    per_wh: f64,
    per_yr: f64,
}

/// What a stretch of digging says of its corners.
#[derive(Clone, Copy)]
struct Seen {
    /// what a corner that may win digs
    wins: Option<f64>,
    /// the most room any of them fills
    m3: f64,
}

/// The longest line of rigs that make so many campaigns each, flown by stages
/// that burn no longer than `burn`.
#[derive(Clone, Copy, Default)]
struct Line {
    /// the rig's price and freight and the development, per mission, less what a
    /// rig sent out by a refuelled ship saves
    fixed: f64,
    /// a kilogram of what is bought as the rig is, per mission
    part: f64,
    /// the part of its flights a refuelled ship makes
    again: f64,
    burn: f64,
    /// what a stage grows by to burn in that, the running of the mission, and the
    /// price a stage has where it would rather burn no longer
    grows: f64,
    runs: f64,
    dear: f64,
}

pub(crate) struct Reach<'a> {
    p: &'a Parsed,
    cin: &'a cost::In,
    /// a mission wins where `cost < x.0 * sale + x.1`; None asks only whether one flies
    x: Option<(f64, f64)>,
    flown: Option<FlownFloor>,
    fl: Flight,
    cap: i64,
    // per kilogram
    f: f64, grow: f64, beta: f64, per_payload: f64, base_home: f64, budget: f64, d0: f64,
    per_kg: f64, hub_kg: f64, out_tank: f64, freight: f64, capsule_kg: f64, stage_w_usd: f64,
    // the dig
    rate: f64, feed_floor: f64, feed_ub: f64, stay_least: f64, travel: f64,
    /// the slowest rig's: `rate` and `feed_floor` but for a range of rigs
    slowest: f64, slow_floor: f64,
    plant_kg_w: f64, plant_usd_w: f64, dig_w: f64, ben_wh: f64, dig_raw: f64, isru: bool,
    /// kg dug, Wh and kg-years of plant for the fuel that lands a kilogram
    q: f64, made_wh: f64, made_yr: f64,
    longest: f64, ret_usd: f64, stage_home_usd: f64, common: f64, home: f64, esc: f64, sealed_kg: f64,
    /// the development a programme pays for, the most rigs that work side by side, and
    /// the kg the body has for all its missions
    nre: f64, fleet: f64, body_kg: f64,
    /// the hold's room, and the room a load has to need more of
    room_m3: f64, over_m3: f64, pieces_m3: f64,
    /// the kg of liquid the fairing has room for
    liquid_kg: f64,
    fill: std::borrow::Cow<'a, [Fill]>,
    raw: Load,
    /// the least work a kilogram of concentrate takes
    least: Load,
    /// kg of refinery for a kg of its work in a year
    refines: f64,
    /// a heavier load costs more, all else the same
    rises: bool,
    /// whether a mission on one electric stage is asked about, and one on two units
    one: bool,
    two: bool,
}

impl Parsed {
    /// False only where nothing `x` can fly has a key above `key`.
    /// `key` None: false only where `x` can fly nothing.
    ///
    /// `slow`: this rig stands for a range of them, the slowest digging so much of what
    /// it does; 1.0 where it is one.  None where the model is set to something this does
    /// not price.
    pub(crate) fn reaches(&self, x: &evaluator::Cand, fl: &Flight, key: Option<(f64, f64)>, slow: f64) -> Option<bool> {
        let mut r = Reach::new(self, x, fl, key)?;
        (r.slowest, r.slow_floor) = (r.rate * slow, r.feed_floor * slow);
        if cfg!(feature = "planted_range_defect") {
            (r.rate, r.feed_floor) = (r.slowest, r.slow_floor);
        }
        Some(r.any())
    }
}

/// `Reach::x` of a key; None where it is no question for a `Reach`.
fn asks(on_profit: bool, key: (f64, f64)) -> Option<(f64, f64)> {
    let x = match key {
        (_, g) if on_profit && g.is_finite() => (1.0, -g),
        (1.0, g) if g.is_finite() => (1.0, -g),
        (0.0, k) if k <= -1.0 && k.is_finite() => (-k, 0.0),
        _ => return None,
    };
    // a mission of nothing sells for enough where a loss will do
    if x.1 > 0.0 { None } else { Some(x) }
}

impl<'a> Reach<'a> {
    /// None where the model is set to something not priced here.
    pub(crate) fn new(p: &'a Parsed, x: &evaluator::Cand, fl: &Flight, key: Option<(f64, f64)>) -> Option<Reach<'a>> {
        let cin = p.cin.as_ref()?;
        let o = &cin.ops;
        let (c, bd, r) = (&p.c, &p.bd, &p.r);
        let x_ = match key {
            None => None,
            Some(key) => Some(asks(p.on_profit, key)?),
        };
        let d = &p.dials;
        let electric = r.model_low_thrust_time && c.dv_penalty > 1.0;
        let rate = p.mine_rate * 365.25;
        if !(p.svc_life && p.trip_lim && p.cal_cad && o.max_trips_raw >= 1.0 && p.life_yr > 0.0
             && d.optimise_programme_scale && d.model_programme_calendar && p.market_mode != "single_mission"
             && cin.model_repeat_manifest && !cin.model_learning_curve && !cin.apply_wacc_compounding && !p.rel
             && !(electric && !p.flown) && rate > 0.0 && r.station_keeping_floor_yr > 0.0
             && o.nre_total >= 0.0 && o.autonomy_nre_total >= 0.0 && o.ops_per_year > 0.0)
        {
            return None;
        }
        if p.bulk_value < 0.0 || !p.phases5.iter().all(|ph| ph.2 >= 0.0) {
            return None;
        }
        let (r_out, k_out) = match fl.pass1 {
            Outcome::Full { r_out, k_out, .. } | Outcome::Isru { r_out, k_out, .. } => (r_out, k_out),
            Outcome::Infeasible { .. } => return None,
        };
        let (_v, _mo, _mr, k_ret, r_ret) = prefilter::cascade(&fl.pass1);
        let flown = if electric {
            Some(prefilter::flown_stage_floor(
                &p.p1, &fl.pass1, fl.sc, &bd.ops, bd.solar_w_per_kg, bd.structure_frac, fl.tps_frac, x.isru,
                r.separate_ep_units, p.carry_ep_home)?)
        } else {
            None
        };
        let tank_frac = if r.model_tank_mass { c.tank_frac } else { 0.0 };
        let d0 = p.rvd;
        let f = py_max(0.0, bd.structure_frac);
        let grow = 1.0 + f;
        let ks = k_ret * (1.0 + fl.tps_frac);
        let beta = ks * (r_ret - 1.0);
        let esc = k_out * (r_out - 1.0);
        let home = ks * (if x.isru { 1.0 } else { r_ret });
        let (price_leo, prop) = (cin.usd_per_kg_to_leo, cin.cost_per_kg_prop);
        let per_kg = price_leo * (1.0 + esc * (1.0 + tank_frac)) + esc * prop;
        let out_tank = tank_frac * esc * o.tank_per_kg;
        let freight = if fl.tps_frac > 0.0 { None } else { cin.freight };
        let hub_kg = freight.map_or(per_kg, |v| v * (1.0 + beta * (1.0 + tank_frac)) + beta * prop);

        let stay_floor = r.station_keeping_floor_yr;
        let feed_floor = rate * stay_floor;
        let mut feed_ub = py_max(fl.payload_ub, py_min(bd.throughput_cap_kg, bd.mineable_kg));
        let (mut q, mut made_wh, mut made_yr) = (0.0f64, 0.0f64, 0.0f64);
        if x.isru {
            let ratio = c.isru_ratio?;
            if !(ratio >= 0.0 && c.isru_water_per_kg_prop >= 0.0) {
                return None;
            }
            feed_ub = if p.feed_budget { py_min(bd.throughput_cap_kg, bd.mineable_kg) } else { bd.throughput_cap_kg } * UP + 1e-6;
            q = beta * ratio * (1.0 - REL);
            if p.water_lib {
                made_wh = beta * c.isru_water_per_kg_prop * py_max(0.0, r.water_wh);
            }
            let wh = if r.model_isru_processing { c.isru_processing_wh.unwrap_or(0.0) } else { 0.0 };
            if wh > 0.0 {
                made_wh += beta * wh;
                if r.isru_plant_throughput > 0.0 {
                    made_yr = beta / r.isru_plant_throughput;
                }
            }
        }
        let (mut ep_rated, mut plant_rated) = (1.0f64, 1.0f64);
        if p.rated_on && bd.solar_w_per_kg > 0.0 {
            ep_rated = bd.ops[2] / bd.solar_w_per_kg;
            plant_rated = ep_rated * p.oversize;
        }
        let (plant_kg_w, plant_usd_w) = if x.power_rtg {
            (bd.ops[5], o.rtg_per_w)
        } else {
            (bd.plant_w_per_kg_solar, o.power_per_w * plant_rated)
        };
        let dig_w = py_max(0.0, bd.ops[0]) / (stay_floor * 365.25 * 24.0);
        let (recovery_usd, licensing) = if cin.returns_to_earth {
            (o.recovery_earth, o.licensing_earth)
        } else {
            (o.recovery_depot, o.licensing_depot)
        };
        let capsule_kg = if cin.needs_lander {
            o.lander_per_kg
        } else if cin.returns_to_earth {
            o.capsule_earth_per_kg
        } else {
            o.berthing_per_kg
        };
        let overlap = py_min(py_max(cin.nre_recurring_overlap_fraction, 0.0), 1.0);
        let fleet = cin.nre_amortization_missions.max(1).max(d.max_fleet_ships).max(1);

        let density = match p.density_gcm3 {
            Some(d) if d > 0.0 => d,
            _ => 2.0,
        };
        let (piece_m3, hold_most) = c.hold(x.aero == Some(true));
        let sealed_kg = if p.contain { py_max(0.0, bd.ops[11]) } else { 0.0 };
        let water_wh = if p.water_lib { py_max(0.0, r.water_wh) } else { 0.0 };
        let refining = p.native.as_deref().and_then(|n| n.refining());
        let rock = p.native.as_deref().and_then(|n| n.rock());
        let mut raw_usd = p.bulk_value;
        let shares: f64 = p.phases5.iter().map(|ph| ph.1).sum();
        if shares > 0.0 {
            raw_usd = py_max(raw_usd, p.phases5.iter().map(|ph| ph.1 * ph.2).sum::<f64>() / shares);
        }
        let mut fill: std::borrow::Cow<'a, [Fill]> = std::borrow::Cow::Borrowed(&[]);
        if r.use_beneficiation {
            let recovery = p.search.as_ref()?.recovery;
            // one a body, shared by its combos
            fill = std::borrow::Cow::Borrowed(p.fill.get_or_init(|| fills(p, recovery, density, water_wh)).as_deref()?);
        }
        let least = |of: fn(&Load) -> f64| fill.iter().map(|f| of(&f.each)).fold(f64::INFINITY, f64::min);
        let least_of = if fill.is_empty() { Load::default() } else { Load { wh: least(|l| l.wh), work: least(|l| l.work), ..Load::default() } };
        let (least_wh, least_work) = (least_of.wh, least_of.work);
        let mut over_m3 = piece_m3 * c.hold_over as f64 / UP;
        if let (false, Some(s)) = (p.cargo_vol && !p.dens5.is_empty(), p.search.as_ref()) {
            // the room is then the whole load's, and up to this share of it is nothing
            // that sells, which no load here has
            over_m3 *= py_min(1.0, s.recovery);
        }
        if x.isru && !fill.is_empty() {
            // whatever is in it (the module's note on fuel made there)
            let (m3, most) = (least(|l| l.m3), fill.iter().map(|f| f.each.m3).fold(0.0, f64::max));
            over_m3 *= m3 / most;
            for f in fill.to_mut() {
                f.each = Load { m3, wh: least_wh, sealed: 0.0, work: least_work, ..f.each };
                f.all = Load { m3: m3 * f.share, wh: least_wh * f.share, sealed: 0.0, work: least_work * f.share, ..f.all };
            }
        }
        let stay_least = stay_floor + bd.window_wait_yr;
        Some(Reach {
            p, cin, x: x_, flown, fl: *fl, cap: evaluator::py_int(o.max_trips_raw)?.max(1),
            f, grow, beta, per_payload: home * grow - 1.0, base_home: home * d0,
            budget: c.leo_cap * (1.0 + p.rtol) * UP / (k_out * r_out) - p.mhk - home * d0,
            d0, per_kg, hub_kg, out_tank, freight: freight.unwrap_or(0.0), capsule_kg,
            stage_w_usd: o.power_per_w * ep_rated + o.ep_drive_per_kw / 1000.0,
            rate, slowest: rate, slow_floor: feed_floor, feed_floor, feed_ub, stay_least, travel: py_max(0.0, fl.duration_floor - stay_least) / UP,
            plant_kg_w, plant_usd_w: if plant_usd_w >= 0.0 { plant_usd_w } else { 0.0 }, dig_w,
            ben_wh: py_max(0.0, bd.ops[1]),
            dig_raw: if x.isru || p.raw_ex { dig_w } else { 0.0 }, isru: x.isru, q, made_wh, made_yr,
            longest: p.p1.ep_target_thrust_yr * (1.0 + prefilter::BURN_RTOL),
            ret_usd: if x.isru { cin.isru_processing_usd_per_kg } else { prop } + tank_frac * o.tank_per_kg,
            // a stage flown home is as heavy as its fuel says, and has a heat shield too
            stage_home_usd: if beta > 0.0 { fl.tps_frac * o.tps_per_kg / beta } else { 0.0 },
            home, esc, sealed_kg, room_m3: piece_m3 * hold_most as f64 * UP, over_m3, pieces_m3: piece_m3 * c.hold_over as f64 / UP,
            liquid_kg: if p.liquid && p.fairing_m3 * p.rho > 0.0 { p.fairing_m3 * 1000.0 * p.rho * UP } else { f64::INFINITY },
            common: recovery_usd + licensing
                // and a launch for every piece of the hold
                + c.hold_over as f64 * (o.recovery_depot + o.licensing_depot)
                + (if cin.charge_insurance && o.liability_cost > 0.0 { o.liability_cost } else { 0.0 }),
            nre: o.nre_total * (1.0 - overlap) + o.autonomy_nre_total, fleet: fleet as f64,
            body_kg: if p.budget { p.body_kg.map_or(f64::INFINITY, |kg| kg * UP) } else { f64::INFINITY },
            fill, least: least_of,
            // what flies grows by more than the ship does, and a ship by more than its
            // landing gear is cheaper
            one: x.layout != evaluator::TWO,
            two: x.layout != evaluator::ONE,
            rises: home >= 1.0 && hub_kg >= freight.unwrap_or(0.0) && (0.0..=1.0).contains(&cin.ship_refit_fraction)
                && f * capsule_kg >= cin.landing.map_or(0.0, |l| l.1 * (capsule_kg - l.2)),
            refines: if bd.has_refinery && r.refinery_throughput > 0.0 { 1.0 / r.refinery_throughput } else { 0.0 },
            raw: Load { usd: raw_usd, m3: 1.0 / (density * 1000.0),
                        wh: refining.map_or(0.0, |(_, raw)| py_max(0.0, raw)) + water_wh * py_max(0.0, p.ice_frac),
                        sealed: py_max(0.0, p.ice_frac) + rock.map_or(0.0, |k| py_max(0.0, k.raw_cold)),
                        work: match refining { Some((_, raw)) if raw > 0.0 => rock.map_or(1.0, |k| py_max(0.0, k.raw_work)), _ => 0.0 } },
        })
    }

    /// The least power, the mass it and what it runs have, and the part of that which
    /// is bought as the rig is, for `m` that comes to `load`.
    fn plant(&self, m: f64, w: &Work, conc: bool, load: &Load) -> (f64, f64, f64) {
        let lands = self.grow * m + self.d0;
        let watts = (if conc { self.dig_w } else { self.dig_raw }) * py_min(w.dug, self.slow_floor)
            + w.per_wh * (load.wh + if conc { self.ben_wh * m } else { 0.0 } + self.made_wh * lands);
        let bought = w.per_yr * (self.refines * load.work + self.made_yr * lands);
        (watts, if self.plant_kg_w > 0.0 { watts / self.plant_kg_w } else { 0.0 } + bought, bought)
    }

    fn stage(&self, m: f64, plant_kg: f64) -> (f64, f64) {
        self.flown.as_ref().map_or((0.0, 0.0), |s| {
            if self.one && self.two {
                return s.stage(m, plant_kg);
            }
            let (kg, watts, _) = s.layouts(m, plant_kg)[if self.one { 0 } else { 1 }];
            (kg, watts)
        })
    }

    /// No load of more than this fits, or none does (None), where `w` is dug.
    ///
    /// What flies beside the rig is concave in the load and rises with it, and so
    /// is the liquid.  A chord of such a function is under it, so where the chord
    /// from nothing to a load too heavy meets the limit is too heavy still.
    fn largest(&self, w: &Work, conc: bool) -> Option<f64> {
        let least = if conc { &self.least } else { &self.raw };
        let more = |m: f64| {
            let plant_kg = self.plant(m, w, conc, &least.mix(m, least, 0.0)).1;
            self.per_payload * m + self.stage(m, plant_kg).0 + plant_kg
        };
        let mut hi = self.fl.payload_ub;
        let (at_none, mut at) = (more(0.0), more(hi));
        if !(at_none <= self.budget) {
            return None;
        }
        for _ in 0..4 {
            if at <= self.budget * (1.0 + 1e-3) {
                break;
            }
            hi = hi * ((self.budget - at_none) / (at - at_none)) * UP;
            at = more(hi);
        }
        if self.liquid_kg < f64::INFINITY {
            let liquid = |m: f64, more: f64| (self.p.mhk + self.base_home + more) * self.esc
                + if self.isru { 0.0 } else { self.beta * (self.grow * m + self.d0) };
            let none = liquid(0.0, at_none);
            if !(none <= self.liquid_kg) {
                return None;
            }
            for _ in 0..4 {
                let has = liquid(hi, at);
                if has <= self.liquid_kg * (1.0 + 1e-3) {
                    break;
                }
                hi = hi * ((self.liquid_kg - none) / (has - none)) * UP;
                at = more(hi);
            }
        }
        Some(hi)
    }

    /// The most missions there is rock for where each digs `dug` or more.
    fn missions(&self, dug: f64) -> f64 {
        let most = self.body_kg / dug;
        if most >= 1.0 { most.floor() } else if most < 1.0 { 1.0 } else { f64::INFINITY }
    }

    /// The most that is dug where the rock is no limit to a line: 0.0 if it always is one.
    fn plenty(&self) -> f64 {
        let slots = if self.p.launch_years > 0.0 { 1.0 + self.p.launch_years * UP / (self.stay_least / UP) } else { 0.0 };
        self.body_kg / py_max(slots, self.cap as f64)
    }

    /// The lines worth pricing where between `lo` and `hi` is dug.
    ///
    /// The first is flown by new ships alone.  The others are by when a ship is
    /// back: the longest burn has it back after so many launches and good for so
    /// many flights, and either changes only at a burn short enough.  Under each
    /// of those the cost is least at the longest burn it allows, or at the one it
    /// would choose if that is shorter (`wins`); past `BURNS` of them the last
    /// takes the soonest there is.
    fn lines(&self, lo: f64, hi: f64, out: &mut [Line; LINES]) -> Option<usize> {
        let (p, cin, o) = (self.p, self.cin, &self.cin.ops);
        let (stay, stay_most, most) = (self.stay(lo), self.stay_most(hi), self.missions(lo));
        let stay = stay / UP;
        let every = |s: f64| if p.windows { py_max(s, py_max(0.0, p.synodic / UP)) } else { s };
        let cadence = every(stay);
        let mut trips = self.cap;
        if stay <= p.life_yr {
            trips = trips.min(1 + ((p.life_yr * UP - stay) / cadence).floor().min(1e6) as i64);
        } else {
            trips = 1;
        }
        if trips as usize > TRIPS {
            return None;
        }
        let slots = if p.launch_years > 0.0 { 1 + (p.launch_years * UP / cadence).floor().min(1e6) as i64 } else { 0 };
        let longest = if self.flown.is_some() { self.longest } else { self.travel };
        let least = self.fl.duration_floor;
        let at = |burn: f64| Line {
            burn,
            grows: self.longest / burn,
            runs: o.ops_per_year * py_max(least, burn + self.stay_least),
            dear: o.ops_per_year * burn * burn / self.longest,
            ..Line::default()
        };
        // the ships: none is back before `back` launches have gone, none flies `turns`
        // times more, where the stage burns for no more than `burn`
        let mut burns = [(Line::default(), 0i64, 0.0f64); BURNS];
        let mut n_burns = 0;
        if self.freight > 0.0 || self.hub_kg < self.per_kg {
            let ends = [stay, py_max(stay_most, stay) * UP];
            let laid = cin.ship_turnaround_yr;
            let turns_at = |burn: f64| (cin.ship_life_yr * UP / (burn + laid + stay)).floor();
            let back_at = |burn: f64| {
                let away = |s: f64| (burn + laid + s) / every(s);
                ((py_min(away(ends[0]), away(ends[1])) - 1e-6).ceil() as i64).max(1)
            };
            let mut burn = py_max(self.travel, longest);
            let (mut turns, mut back) = (turns_at(burn / UP), back_at(burn / UP));
            loop {
                if n_burns == BURNS - 1 {
                    (turns, back) = (turns_at(self.travel), back_at(self.travel));
                }
                if turns > 1.0 {
                    burns[n_burns] = (at(py_min(burn, longest)), back, turns);
                    n_burns += 1;
                }
                if n_burns == BURNS {
                    break;
                }
                // the longest burn that has a ship back a launch sooner, or gives it a flight more
                let sooner = |s: f64| (back - 1) as f64 * every(s) - s;
                let sooner = if back > 1 { py_max(sooner(ends[0]), sooner(ends[1])) - laid + 2e-6 * every(ends[1]) * UP } else { 0.0 };
                let more = cin.ship_life_yr * UP / (turns + 1.0) - laid - stay;
                let next = py_max(sooner, more) * UP;
                if !(next > self.travel && next < burn) {
                    break;
                }
                if sooner * UP * UP >= next {
                    back -= 1;
                }
                if more * UP * UP >= next {
                    turns += 1.0;
                }
                burn = next;
            }
        }
        let mut n = 1;
        out[0] = Line { fixed: f64::INFINITY, part: f64::INFINITY, ..at(longest) };
        let (trips, slots) = (trips.min(py_min(most, 1e6) as i64), slots.min(py_min(most, 1e6) as i64));
        for w in 1..=trips {
            let rows = (slots / w).max(1);
            let long = (w * rows) as f64;
            let used = py_min(1.0, py_max((stay + (w - 1) as f64 * cadence) / (p.life_yr * UP), w as f64 / self.cap as f64));
            let share = 1.0 / w as f64;
            let part = share * (o.hw_per_kg * (1.0 - (1.0 - used) * o.salvage));
            let fixed = p.mhk * (part + share * (self.per_kg + self.out_tank)) + self.nre / py_min(long * self.fleet, most);
            out[0].fixed = py_min(out[0].fixed, fixed);
            out[0].part = py_min(out[0].part, part);
            for &(line, back, turns) in &burns[..n_burns] {
                let again = 1.0 - py_max(back as f64 / long, 1.0 / turns);
                if again > 0.0 {
                    let kept = rows - (back + w - 1) / w;
                    let saves = kept.max(0) as f64 / long * p.mhk * py_max(0.0, self.per_kg - self.hub_kg);
                    out[n] = Line { fixed: fixed - saves, part, again, ..line };
                    n += 1;
                }
            }
        }
        Some(n)
    }

    /// Whether a mission carrying `m`, which comes to `load`, may sell for enough
    /// where `dug` is dug in the stretch `w`.
    fn wins(&self, m: f64, dug: f64, conc: bool, load: &Load, w: &Work, lines: &[Line]) -> bool {
        let Some((times, spare)) = self.x else { return false };
        if !(m > 0.0 && load.usd > 0.0) {
            return false;
        }
        !(self.costs(m, dug, conc, load, w, lines) >= times * load.usd * UP + spare)
    }

    /// The least such a mission costs.
    fn costs(&self, m: f64, dug: f64, conc: bool, load: &Load, w: &Work, lines: &[Line]) -> f64 {
        let (cin, o) = (self.cin, &self.cin.ops);
        let (plant_w, plant_kg, bought) = self.plant(m, &Work { dug, ..*w }, conc, load);
        // what the sealed store weighs, and what that comes to at the body
        let store = self.sealed_kg * py_min(load.sealed, m);
        let dry = self.d0 + self.f * m + store;
        let flies = self.base_home + self.per_payload * m + self.home * store + plant_kg;
        let ship = dry * self.capsule_kg
            - cin.landing.map_or(0.0, |l| cost::landing_discount(l, m, self.capsule_kg));
        let lands = self.grow * m + self.d0 + store;
        let rest = self.common + self.beta * lands * self.ret_usd + self.fl.tps_frac * lands * o.tps_per_kg
            + plant_w * self.plant_usd_w + flies * self.out_tank
            + (if dug > self.feed_floor { o.ops_per_year * ((dug - self.feed_floor) / self.rate) } else { 0.0 });
        let new = flies * self.per_kg + ship;
        // what a flight by a ship that is back saves
        let nearer = self.per_kg - self.hub_kg;
        let saves = flies * nearer + dry * self.freight + ship * (1.0 - cin.ship_refit_fraction);
        // the stage by either layout: its price, and what of that a refuelled ship saves
        let stages = self.flown.as_ref().map(|s| {
            let price = |(kg, watts, home): (f64, f64, f64), asked: bool| if asked && kg < f64::INFINITY {
                (kg * (self.per_kg + self.out_tank) + watts * self.stage_w_usd + home * (self.ret_usd + self.stage_home_usd),
                 kg * nearer)
            } else {
                (f64::INFINITY, 0.0)
            };
            let [one, two] = s.layouts(m, plant_kg + self.home * store);
            [price(one, self.one), price(two, self.two)]
        });
        let mut usd = f64::INFINITY;
        for l in lines {
            let mut line = l.fixed + l.part * bought + new - l.again * saves;
            let mut runs = l.runs;
            if let Some([one, two]) = stages {
                let priced = py_min(one.0 - l.again * one.1, two.0 - l.again * two.1);
                if priced >= l.dear {
                    line += priced * l.grows;
                } else {
                    // it would rather burn for less
                    let least = self.fl.duration_floor;
                    let burn = py_min(l.burn, py_max(least - self.stay_least, (priced * self.longest / o.ops_per_year).sqrt()));
                    line += priced * (self.longest / burn);
                    runs = o.ops_per_year * py_max(least, burn + self.stay_least);
                }
            }
            usd = py_min(usd, line + runs);
        }
        (1.0 + cin.contingency_fraction) * (usd + rest) * (1.0 - REL)
            * (if cfg!(feature = "planted_reach_defect") { 1.25 } else { 1.0 })
    }

    /// True only where no concentrate the stretch gives may win: its corners a few
    /// at a time.
    ///
    /// Digging `hi` gives the best mix there is for every load, and digging `lo`,
    /// with the lightest work and nothing sealed, costs the least.  That cost rises
    /// with the load (`rises`), so a corner that costs enough for what a heavier one
    /// sells for has settled every corner between them.
    fn none_near(&self, lo: f64, hi: f64, m_max: f64, w: &Work, lines: &[Line]) -> bool {
        let Some((times, spare)) = self.x else { return false };
        if !self.rises {
            return false;
        }
        let mut corners = [(0.0f64, 0.0f64); PHASES];
        let (mut n, mut below, mut had) = (0, 0.0f64, 0.0f64);
        for p in self.fill.iter() {
            let feed = (hi - self.q * self.d0) / (1.0 + self.q * self.grow * p.share);
            if !(feed > 0.0) {
                break;
            }
            if n == PHASES {
                return false;
            }
            let (m, usd) = (p.share * feed, p.all.usd * feed);
            if m <= m_max {
                (corners[n], below, had) = ((m, usd), m, usd);
                n += 1;
                continue;
            }
            let part = py_min(1.0, py_max(0.0, (m_max - below) / (m - below)));
            corners[n] = (m_max, had + part * (usd - had));
            n += 1;
            break;
        }
        let mut k = 0;
        while k < n {
            let m = corners[k].0;
            let load = Load { wh: self.least.wh * m, work: self.least.work * m, ..Load::default() };
            let costs = self.costs(m, lo, true, &load, w, lines);
            let from = k;
            while k < n && costs >= times * corners[k].1 * UP + spare {
                k += 1;
            }
            if k == from {
                return false;
            }
        }
        true
    }

    /// The corners of the loads that digging `[lo, hi]` gives.
    fn stretch(&self, lo: f64, hi: f64) -> Seen {
        let (won, m3) = (std::cell::Cell::new(None), std::cell::Cell::new(0.0f64));
        let seen = || Seen { wins: won.get(), m3: m3.get() };
        let Some(work) = self.work(lo, hi) else { return seen() };
        let mut room = [Line::default(); LINES];
        let n = if self.x.is_none() { 0 } else {
            match self.lines(lo, hi, &mut room) {
                Some(n) => n,
                None => return Seen { wins: Some(hi), m3: f64::INFINITY },
            }
        };
        let lines = &room[..n];
        let corner = |m: f64, dug: f64, conc: bool, load: Load| {
            m3.set(py_max(m3.get(), load.m3));
            if won.get().is_none() && self.wins(m, dug, conc, &load, &work, lines) {
                won.set(Some(dug));
            }
        };
        // what is dug for a feed of `f` and a load of `m`, and the feed there is
        // where `dug` is dug and the load is `share` of it
        let (q, grow, d0) = (self.q, self.grow, self.d0);
        let digs = |f: f64, m: f64| f + q * (grow * m + d0);
        let feeds = |dug: f64, share: f64| (dug - q * d0) / (1.0 + q * grow * share);
        // raw rock: the load is the feed
        if let Some(most) = self.largest(&work, false) {
            let most = py_min(py_min(feeds(hi, 1.0), most), self.room_m3 / self.raw.m3);
            let mut least = py_max(0.0, feeds(lo, 1.0));
            if self.isru {
                least = py_min(least, most);    // more than q dug, and less of a load
            }
            if least <= most {
                for m in [most, least] {
                    corner(m, py_max(lo, digs(m, m)), false, self.raw.mix(m, &self.raw, 0.0));
                }
            }
        }
        if self.fill.is_empty() {
            return seen();
        }
        let Some(m_max) = self.largest(&work, true) else { return seen() };
        if won.get().is_none() && self.none_near(lo, hi, m_max, &work, lines) {
            return seen();
        }
        // every load where so much is dug and a phase runs out, up to the most
        // there is the lift or the room for
        let walk = |dug: f64| {
            let (mut below, mut had) = (0.0f64, Load::default());
            for p in self.fill.iter() {
                let feed = feeds(dug, p.share);
                if !(feed > 0.0) {
                    break;
                }
                let (m, load) = (p.share * feed, p.all.mix(feed, &p.each, 0.0));
                if m <= m_max && load.m3 <= self.room_m3 {
                    corner(m, dug, true, load);
                    (below, had) = (m, load);
                    continue;
                }
                // the part of the way there that fits
                let part = py_min(1.0, py_min((m_max - below) / (m - below), (self.room_m3 - had.m3) / (load.m3 - had.m3)));
                let part = if part > 0.0 { part } else { 0.0 };
                corner(below + part * (m - below), dug, true, had.mix(1.0 - part, &load, part));
                break;
            }
        };
        walk(hi);
        if lo > 0.0 {
            walk(lo);
        }
        let inside = |dug: f64| {
            if lo < dug && dug < hi {
                walk(dug);
            }
        };
        // where a phase's line meets the limits, and where the limits meet
        let (mut share, mut all) = (0.0f64, Load::default());
        for p in self.fill.iter() {
            if p.share > 0.0 {
                let feed = py_min(m_max / p.share, self.room_m3 / p.all.m3);
                inside(digs(feed, p.share * feed));
            }
            let feed = (self.room_m3 - m_max * p.each.m3) / (all.m3 - share * p.each.m3);
            if share * feed <= m_max * UP && m_max <= p.share * feed * UP {
                inside(digs(feed, m_max));
            }
            (share, all) = (p.share, p.all);
        }
        seen()
    }

    /// The most room any load fills, over what `hold_over` pieces of the hold have.
    ///
    /// For fuel made there, whose `fill` says nothing of what a load is made of.  Its
    /// feed may be anything up to what the making leaves, so the loads are all those
    /// under that line and the most that lifts.  What they fill is linear between the
    /// lines where a phase runs out, and so is most at an end of one of them, or
    /// where the two limits meet.
    fn roomiest(&self) -> f64 {
        let hi = py_max(self.feed_floor, self.feed_ub);
        let longest = hi / self.slowest * UP;
        let work = Work { dug: 0.0, per_wh: 1.0 / (longest * 365.25 * 24.0), per_yr: 1.0 / longest };
        let feeds = |share: f64| (hi - self.q * self.d0) / (1.0 + self.q * self.grow * share);
        let raw = self.largest(&work, false).map_or(0.0, |most| py_min(feeds(1.0), most) * self.raw.m3);
        let (Some(m_max), Some(Some(fill))) = (self.largest(&work, true), self.p.fill.get()) else { return raw };
        let (mut most, mut share, mut all) = (raw, 0.0f64, 0.0f64);
        for f in fill {
            let feed = feeds(f.share);
            if f.share * feed <= m_max {
                most = py_max(most, f.all.m3 * feed);
            } else {
                most = py_max(most, f.all.m3 * (m_max / f.share));
                let feed = hi - self.q * (self.grow * m_max + self.d0);
                if share * feed <= m_max {
                    most = py_max(most, all * feed + (m_max - share * feed) * f.each.m3);
                }
            }
            (share, all) = (f.share, f.all.m3);
        }
        most * UP
    }

    /// False only where no mission has a key above `key` that asks for `r` kg of feed
    /// a kilogram of load (`conc`), or that loads the rock as it is dug.
    ///
    /// Its feed is `r` times the load, or the most that is dug where that is less, and
    /// never less than the load (`settle1`).  So what is dug for a load lies on one of
    /// three lines, and each is asked about as `any` asks.
    pub(crate) fn may_at(&mut self, r: f64, conc: bool, key: (f64, f64)) -> bool {
        self.x = asks(self.p.on_profit, key);
        if self.isru || self.x.is_none() || (conc && self.fill.is_empty()) {
            return true;
        }
        let most = py_min(self.p.bd.throughput_cap_kg, self.p.bd.mineable_kg);
        if !conc {
            return self.may_along(self.raw, 1.0, false, 0.0, most);
        }
        let Some((each, by)) = self.mixed(r) else { return true };
        if self.may_along(each, by, true, 0.0, most) || self.may_full(most, r) {
            return true;
        }
        if !(self.feed_ub > most) {
            return false;
        }
        let Some((each, by)) = self.mixed(1.0) else { return true };
        self.may_along(each, by, true, most, self.feed_ub)
    }

    /// A kilogram of the best mix `r` kg of feed gives for each kilogram asked for, and
    /// the feed it takes: more than `r` where there is not a kilogram in that.
    fn mixed(&self, r: f64) -> Option<(Load, f64)> {
        let (mut left, mut had, mut load) = (1.0f64, 0.0f64, Load::default());
        for p in self.fill.iter() {
            let take = py_min(left, (p.share - had) * r);
            load = load.mix(1.0, &p.each, take);
            left -= take;
            had = p.share;
            if !(left > 0.0) {
                break;
            }
        }
        let loaded = if left > 0.0 { 1.0 - left } else { 1.0 };
        if !(loaded > 0.0) {
            return None;
        }
        Some((load.mix(1.0 / loaded, &load, 0.0), r / loaded))
    }

    /// Whether a load of `each`, `r` kg dug for a kilogram of it, may win where from
    /// `from` to `end` is dug.
    fn may_along(&self, each: Load, r: f64, conc: bool, from: f64, end: f64) -> bool {
        let mut todo = [(0.0f64, 0.0f64); STRETCHES];
        let mut left = self.cut(from, end, &mut todo);
        let mut looked = 0;
        let mut room = [Line::default(); LINES];
        while left > 0 {
            left -= 1;
            looked += 1;
            let (lo, hi) = todo[left];
            let Some(work) = self.work(lo, hi) else { continue };
            let Some(most) = self.largest(&work, conc) else { continue };
            let (least, most) = (lo / r, py_min(py_min(most, hi / r), self.room_m3 / each.m3));
            if !(least <= most && each.m3 * most > self.over_m3) {
                continue;
            }
            let Some(n) = self.lines(lo, hi, &mut room) else { return true };
            let at = |m: f64| self.wins(m, py_max(lo, py_min(m * r, hi)), conc, &each.mix(m, &each, 0.0), &work, &room[..n]);
            let dug = if at(most) { most * r } else if at(least) { lo } else { continue };
            if !(lo > 0.0) || hi <= lo * NARROW || looked >= STRETCHES || left + 2 > STRETCHES {
                return true;
            }
            let mid = (lo * hi).sqrt();
            let (first, then) = if dug < mid { ((lo, mid), (mid, hi)) } else { ((mid, hi), (lo, mid)) };
            todo[left] = then;
            todo[left + 1] = first;
            left += 2;
        }
        false
    }

    /// Whether a load may win that all of `end` is dug for, and is more than `r` asks.
    ///
    /// Along a phase's part of that line both ends are asked, and the lightest load
    /// there that needs more than `hold_over` pieces where the first end does not.
    fn may_full(&self, end: f64, r: f64) -> bool {
        let Some(work) = self.work(end, end) else { return false };
        let Some(most) = self.largest(&work, true) else { return false };
        if !(end / r < most * UP) {
            return false;
        }
        let mut room = [Line::default(); LINES];
        let Some(n) = self.lines(end, end, &mut room) else { return true };
        let (mut below, mut had) = (0.0f64, Load::default());
        for p in self.fill.iter() {
            let (m, load) = (p.share * end, p.all.mix(end, &p.each, 0.0));
            // a phase that runs out under the ratio asked is on the line of that
            if m * UP > end / r && m > below {
                let part = py_min(1.0, py_min((most - below) / (m - below), (self.room_m3 - had.m3) / (load.m3 - had.m3)));
                let part = if part > 0.0 { part } else { 0.0 };
                let at = |part: f64| {
                    let load = had.mix(1.0 - part, &load, part);
                    load.m3 * UP > self.over_m3 && self.wins(below + part * (m - below), end, true, &load, &work, &room[..n])
                };
                if at(part) {
                    return true;
                }
                if had.m3 < self.over_m3 {
                    let over = py_max((self.over_m3 - had.m3) / (load.m3 - had.m3), (end / r - below) / (m - below));
                    if over < part && at(over) {
                        return true;
                    }
                }
                if part < 1.0 {
                    break;
                }
            }
            (below, had) = (m, load);
        }
        false
    }

    fn stay(&self, dug: f64) -> f64 {
        self.stay_least + py_max(0.0, dug - self.feed_floor) / self.rate
    }

    fn stay_most(&self, dug: f64) -> f64 {
        self.stay_least + py_max(0.0, dug - self.slow_floor) / self.slowest
    }

    /// The work of digging between `lo` and `hi`; None where even `lo` takes too long.
    fn work(&self, lo: f64, hi: f64) -> Option<Work> {
        if self.fl.duration_floor + self.stay(lo) - self.stay_least > self.p.max_dur * UP {
            return None;
        }
        let longest = py_max(hi, self.slow_floor) / self.slowest * UP;
        Some(Work { dug: lo, per_wh: 1.0 / (longest * 365.25 * 24.0), per_yr: 1.0 / longest })
    }

    /// The stretches to begin with, the last of them first to look at: cut where the
    /// stay begins to grow, and where the rock begins to run out.
    fn cut(&self, from: f64, end: f64, todo: &mut [(f64, f64); STRETCHES]) -> usize {
        let plenty = self.plenty();
        let ends = [py_min(plenty, self.feed_floor), py_max(plenty, self.feed_floor)];
        let (mut n, mut hi) = (0, end);
        for at in [ends[1], ends[0]] {
            if from < at && at < hi {
                todo[n] = (at, hi);
                (n, hi) = (n + 1, at);
            }
        }
        todo[n] = (from, hi);
        n + 1
    }

    /// Whether any mission may win.
    fn any(&self) -> bool {
        if self.isru && self.p.c.hold_over > 0 && !self.fill.is_empty() && !(self.roomiest() > self.pieces_m3) {
            return false;
        }
        if self.x.is_none() {
            // is there a load that needs more of the hold than `hold_over` pieces?
            return self.p.c.hold_over <= 0
                || self.stretch(0.0, py_max(self.feed_floor, self.feed_ub)).m3 > self.over_m3;
        }
        let may = |s: &Seen| if s.m3 > self.over_m3 { s.wins } else { None };
        let mut todo = [(0.0f64, 0.0f64); STRETCHES];
        let (mut left, mut looked) = (self.cut(0.0, self.feed_ub, &mut todo), 0);
        while left > 0 {
            left -= 1;
            looked += 1;
            let (lo, hi) = todo[left];
            let Some(dug) = may(&self.stretch(lo, hi)) else { continue };
            if !(lo > 0.0) || hi <= lo * NARROW || looked >= STRETCHES || left + 2 > STRETCHES {
                return true;
            }
            // the half that may win is looked at first
            let mid = (lo * hi).sqrt();
            let (first, then) = if dug < mid { ((lo, mid), (mid, hi)) } else { ((mid, hi), (lo, mid)) };
            todo[left] = then;
            todo[left + 1] = first;
            left += 2;
        }
        false
    }
}

/// `p`'s phases by price, filled one after another; None where one is not priced here.
fn fills(p: &Parsed, recovery: f64, density: f64, water_wh: f64) -> Option<Vec<Fill>> {
    let refining = p.native.as_deref().and_then(|n| n.refining());
    let mut order: Vec<usize> = (0..p.phases5.len()).collect();
    order.sort_by(|&i, &j| p.phases5[j].2.partial_cmp(&p.phases5[i].2).unwrap_or(std::cmp::Ordering::Equal));
    // the rock is melted for the most any one thing out of it needs, so what is loaded
    // of the first is all there is to pay for: the rest comes out with it
    let rock = p.native.as_deref().and_then(|n| n.rock());
    let apart = |name: &str| rock.and_then(|k| k.fracs.iter().find(|(n, _)| n == name).map(|(_, f)| (k, *f)));
    let mut melted = false;
    let mut fill = Vec::with_capacity(order.len());
    let (mut share, mut all) = (0.0f64, Load::default());
    for i in order {
        let ph = &p.phases5[i];
        let water = ph.0 == "water";
        let known = if p.cargo_vol { p.dens5.iter().find(|(n, _)| *n == ph.0).map(|(_, d)| *d) } else { None };
        let per_wh = refining.map_or(0.0, |(per, _)| py_max(0.0, per(&ph.0)));
        let (mut wh, mut work, mut cold) = (per_wh, if per_wh > 0.0 { 1.0 } else { 0.0 }, false);
        if let Some((k, frac)) = apart(&ph.0) {
            let made = if melted { 0.0 } else { py_max(0.0, k.made) / frac };
            wh += made * py_max(0.0, k.wh_per_kg);
            work = if k.wh_per_kg > 0.0 { made * py_max(0.0, k.load) } else { 0.0 };
            cold = ph.0 == cargo::COLD;
            melted |= ph.1 > 0.0;
        }
        let each = Load {
            usd: ph.2,
            m3: 1.0 / (known.unwrap_or(density) * 1000.0),
            wh: wh + if water { water_wh } else { 0.0 },
            sealed: if water || cold { 1.0 } else { 0.0 },
            work,
        };
        if !(each.m3 > 0.0 && each.m3.is_finite() && ph.1 >= 0.0) {
            return None;
        }
        let part = ph.1 * recovery;
        share += part;
        all = all.mix(1.0, &each, part);
        fill.push(Fill { share, all, each });
    }
    Some(fill)
}
