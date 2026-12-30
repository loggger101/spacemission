//! Whether a combo can still beat the mission in hand (spacemission 0.7.0).
//!
//! `Parsed::bound` answers for a combo before anything is known, and prices its
//! programme at the shortest dig there is: many campaigns a rig, many flights in
//! a row, ships that hardly ever wear out.  A mission worth flying digs for
//! years, and gets few of any.  Here the question is asked once a key is in
//! hand, so it is a yes or no, and it is asked one stretch of digging at a time:
//! over the feeds F of `[lo, hi]` the stay is at least `lo`'s, and with it
//!
//!   * a rig makes at most T campaigns (`rig_trips_per_ship`, which falls as the
//!     stay grows) and has aged at least as much at each;
//!   * at most S campaigns follow one another (`_launch_slots`, likewise);
//!   * a ship is back no sooner than `a` launches later and flies at most `t`
//!     times.  The first `a` launches of a line and one in `t` of all take a new
//!     ship, so of L launches at most `L - max(a, L / t)` are flown by one that
//!     is back, and of its rigs, which leave every w-th launch, only those past
//!     the first `a` can be.
//!
//! Every one of those limits is loosest in the longest line, so for each number of
//! campaigns a rig, w <= T, one line is priced: the longest, in the largest fleet.
//! What is left of the cost is `payload_bound`'s, and so is its proof: for a fixed
//! w the cost is concave and the sale linear on each cell of (payload, feed), so
//! `cost - x sale` is least at a corner.  A stretch whose corners all lose is done
//! with, one that does not is halved, and a stretch too short to halve is a yes.
//!
//! Three things a load takes are linear on those cells as well, and are left out
//! of the first bound: the room it fills, phase by phase (`shape` refuses more than
//! the hold has, and a hold sent up in pieces refuses a load that needs no more of
//! them than the search before it had), the power that refines it and dries its
//! water, spread over the longest dig of the stretch, and the sealed store its
//! volatiles ride home in.  The room is a limit, so the cells are cut where it runs
//! out.  A combo none of whose loads needs its pieces is out of reach of any key.
//!
//! A no leaves the combo unsearched and nothing else changes: `audit_reach`
//! searches it all the same and stops the run if it wins (`combo_loop.rs`).
use crate::frame::Parsed;
use crate::prefilter::{self, FlownFloor, Sc};
use crate::{cost, evaluator, py_max, py_min, Outcome};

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
const REL: f64 = 1e-9;
const UP: f64 = 1.0 + REL;

/// What a load comes to: dollars, m3, Wh to make it ready, kg that ride sealed.
#[derive(Clone, Copy, Default)]
struct Load {
    usd: f64,
    m3: f64,
    wh: f64,
    sealed: f64,
}

impl Load {
    /// `self * a + other * b`
    fn mix(&self, a: f64, other: &Load, b: f64) -> Load {
        Load {
            usd: self.usd * a + other.usd * b,
            m3: self.m3 * a + other.m3 * b,
            wh: self.wh * a + other.wh * b,
            sealed: self.sealed * a + other.sealed * b,
        }
    }
}

/// The phases down to one, by price: the share of the feed they make up, what
/// that comes to per kg of feed, and a kilogram of the last.
#[derive(Clone, Copy)]
struct Fill {
    share: f64,
    all: Load,
    each: Load,
}

/// What a stretch of digging says of its corners.
#[derive(Clone, Copy)]
struct Seen {
    /// the feed of a corner that may win
    wins: Option<f64>,
    /// the most room any of them fills
    m3: f64,
}

/// The longest line of rigs that make `w` campaigns each.
#[derive(Clone, Copy, Default)]
struct Line {
    /// the rig's price and freight and the development, per mission
    fixed: f64,
    /// the part of its flights a refuelled ship makes
    again: f64,
    /// what a rig sent out by one saves, per mission
    rig_saves: f64,
}

struct Reach<'a> {
    p: &'a Parsed,
    cin: &'a cost::In,
    /// a mission wins where `cost < x.0 * sale + x.1`; None asks only whether one flies
    x: Option<(f64, f64)>,
    flown: Option<FlownFloor>,
    fl: Flight,
    cap: i64,
    // per kilogram
    f: f64, grow: f64, beta: f64, per_payload: f64, base_home: f64, budget: f64, d0: f64, tank_frac: f64,
    per_kg: f64, hub_kg: f64, out_tank: f64, freight: f64, capsule_kg: f64, stage_w_usd: f64,
    // the dig
    rate: f64, feed_floor: f64, feed_ub: f64, stay_least: f64, travel: f64,
    plant_kg_w: f64, plant_usd_w: f64, dig_w: f64, ben_w: f64, dig_raw: f64, isru: bool,
    longest: f64, ret_usd: f64, common: f64, nre: f64, home: f64, esc: f64, sealed_kg: f64,
    /// the hold's room, and the room a load has to need more of
    room_m3: f64, over_m3: f64,
    /// the kg of liquid the fairing has room for
    liquid_kg: f64,
    fill: Vec<Fill>,
    raw: Load, raw_most: f64,
}

impl Parsed {
    /// False only where nothing `x` can fly has a key above `key`.
    /// `key` None: false only where `x` can fly nothing.
    pub(crate) fn reaches(&self, x: &evaluator::Cand, fl: &Flight, key: Option<(f64, f64)>) -> bool {
        match Reach::new(self, x, fl, key) {
            Some(r) => r.any(),
            None => true,
        }
    }
}

impl<'a> Reach<'a> {
    /// None where the model is set to something not priced here.
    fn new(p: &'a Parsed, x: &evaluator::Cand, fl: &Flight, key: Option<(f64, f64)>) -> Option<Reach<'a>> {
        let cin = p.cin.as_ref()?;
        let o = &cin.ops;
        let (c, bd, r) = (&p.c, &p.bd, &p.r);
        let x_ = match key {
            None => None,
            Some((_, g)) if p.on_profit && g.is_finite() => Some((1.0, -g)),
            Some((1.0, g)) if g.is_finite() => Some((1.0, -g)),
            Some((0.0, k)) if k <= -1.0 && k.is_finite() => Some((-k, 0.0)),
            _ => return None,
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
        let feed_ub = py_max(fl.payload_ub, py_min(bd.throughput_cap_kg, bd.mineable_kg));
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
        let ben_w = py_max(0.0, bd.ops[1]) * rate / (py_max(feed_ub, feed_floor) * 365.25 * 24.0) / UP;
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
        let mut raw_usd = p.bulk_value;
        let shares: f64 = p.phases5.iter().map(|ph| ph.1).sum();
        if shares > 0.0 {
            raw_usd = py_max(raw_usd, p.phases5.iter().map(|ph| ph.1 * ph.2).sum::<f64>() / shares);
        }
        let mut fill = Vec::with_capacity(p.phases5.len());
        if r.use_beneficiation {
            let recovery = p.search.as_ref()?.recovery;
            let mut order: Vec<usize> = (0..p.phases5.len()).collect();
            order.sort_by(|&i, &j| p.phases5[j].2.partial_cmp(&p.phases5[i].2).unwrap_or(std::cmp::Ordering::Equal));
            let (mut share, mut all) = (0.0f64, Load::default());
            for i in order {
                let ph = &p.phases5[i];
                let water = ph.0 == "water";
                let known = if p.cargo_vol { p.dens5.iter().find(|(n, _)| *n == ph.0).map(|(_, d)| *d) } else { None };
                let each = Load {
                    usd: ph.2,
                    m3: 1.0 / (known.unwrap_or(density) * 1000.0),
                    wh: refining.map_or(0.0, |(per, _)| py_max(0.0, per(&ph.0))) + if water { water_wh } else { 0.0 },
                    sealed: if water { 1.0 } else { 0.0 },
                };
                if !(each.m3 > 0.0 && each.m3.is_finite() && ph.1 >= 0.0) {
                    return None;
                }
                let part = ph.1 * recovery;
                share += part;
                all = all.mix(1.0, &each, part);
                fill.push(Fill { share, all, each });
            }
        }
        let stay_least = stay_floor + bd.window_wait_yr;
        let mut it = Reach {
            p, cin, x: x_, flown, fl: *fl, cap: evaluator::py_int(o.max_trips_raw)?.max(1),
            f, grow, beta, per_payload: home * grow - 1.0, base_home: home * d0,
            budget: c.leo_cap * (1.0 + p.rtol) * UP / (k_out * r_out) - p.mhk - home * d0,
            d0, tank_frac, per_kg, hub_kg, out_tank, freight: freight.unwrap_or(0.0), capsule_kg,
            stage_w_usd: o.power_per_w * ep_rated + o.ep_drive_per_kw / 1000.0,
            rate, feed_floor, feed_ub, stay_least, travel: py_max(0.0, fl.duration_floor - stay_least) / UP,
            plant_kg_w, plant_usd_w: if plant_usd_w >= 0.0 { plant_usd_w } else { 0.0 }, dig_w, ben_w,
            dig_raw: if x.isru || p.raw_ex { dig_w } else { 0.0 }, isru: x.isru,
            longest: p.p1.ep_target_thrust_yr * (1.0 + prefilter::BURN_RTOL),
            ret_usd: if x.isru { cin.isru_processing_usd_per_kg } else { prop } + tank_frac * o.tank_per_kg,
            home, esc, sealed_kg, room_m3: piece_m3 * hold_most as f64 * UP, over_m3: piece_m3 * c.hold_over as f64 / UP,
            liquid_kg: if p.liquid && p.fairing_m3 * p.rho > 0.0 { p.fairing_m3 * 1000.0 * p.rho * UP } else { f64::INFINITY },
            common: recovery_usd + licensing
                // and a launch for every piece of the hold
                + c.hold_over as f64 * (o.recovery_depot + o.licensing_depot)
                + (if cin.charge_insurance && o.liability_cost > 0.0 { o.liability_cost } else { 0.0 }),
            nre: (o.nre_total * (1.0 - overlap) + o.autonomy_nre_total) / fleet as f64,
            fill, raw_most: 0.0,
            raw: Load { usd: raw_usd, m3: 1.0 / (density * 1000.0),
                        wh: refining.map_or(0.0, |(_, raw)| py_max(0.0, raw)) + water_wh * py_max(0.0, p.ice_frac),
                        sealed: py_max(0.0, p.ice_frac) },
        };
        it.raw_most = py_min(it.largest(0.0, false), bd.throughput_cap_kg);
        Some(it)
    }

    fn plant(&self, m: f64, feed: f64, conc: bool) -> f64 {
        let dug = if feed < self.feed_floor { feed } else { self.feed_floor };
        if conc { self.dig_w * dug + self.ben_w * m } else { self.dig_raw * dug }
    }

    fn stage(&self, m: f64, plant_kg: f64) -> (f64, f64) {
        self.flown.as_ref().map_or((0.0, 0.0), |s| s.stage(m, plant_kg))
    }

    /// `payload_bound`'s: no stack heavier than this fits, digging `feed` or more.
    fn largest(&self, feed: f64, conc: bool) -> f64 {
        let fits = |m: f64| {
            let plant_kg = if self.plant_kg_w > 0.0 { self.plant(m, feed, conc) / self.plant_kg_w } else { 0.0 };
            let more = self.per_payload * m + self.stage(m, plant_kg).0 + plant_kg;
            let back = if self.isru { 0.0 } else { self.beta * (self.grow * m + self.d0) };
            more <= self.budget && (self.p.mhk + self.base_home + more) * self.esc + back <= self.liquid_kg
        };
        let (mut lo, mut hi) = (0.0f64, self.fl.payload_ub);
        if fits(hi) {
            return hi;
        }
        if !fits(0.0) {
            return 0.0;
        }
        while hi - lo > 1e-3 * hi {
            let mid = 0.5 * (lo + hi);
            if fits(mid) { lo = mid } else { hi = mid }
        }
        hi
    }

    /// The lines worth pricing where the stay is between these two.
    fn lines(&self, stay: f64, stay_most: f64, out: &mut [Line; TRIPS]) -> Option<usize> {
        let (p, cin, o) = (self.p, self.cin, &self.cin.ops);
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
        // the ships: none is back before `back` launches have gone, none flies `turns` times more
        let spent = self.travel + cin.ship_turnaround_yr;
        let mut turns = 1.0;
        let mut back = 1i64;
        if self.freight > 0.0 || self.hub_kg < self.per_kg {
            let away = |s: f64| (spent + s) / every(s);
            turns = (cin.ship_life_yr * UP / (spent + stay)).floor();
            back = ((py_min(away(stay), away(py_max(stay_most, stay) * UP)) - 1e-6).ceil() as i64).max(1);
        }
        for w in 1..=trips {
            let rows = (slots / w).max(1);
            let long = (w * rows) as f64;
            let used = py_min(1.0, py_max((stay + (w - 1) as f64 * cadence) / (p.life_yr * UP), w as f64 / self.cap as f64));
            let share = 1.0 / w as f64;
            let mut line = Line {
                fixed: share * p.mhk * (o.hw_per_kg * (1.0 - (1.0 - used) * o.salvage) + self.per_kg + self.out_tank)
                    + self.nre / long,
                ..Line::default()
            };
            if turns > 1.0 {
                line.again = py_max(0.0, 1.0 - py_max(back as f64 / long, 1.0 / turns));
                let kept = rows - (back + w - 1) / w;
                line.rig_saves = kept.max(0) as f64 / long * p.mhk * py_max(0.0, self.per_kg - self.hub_kg);
            }
            out[w as usize - 1] = line;
        }
        Some(trips as usize)
    }

    /// Whether a mission carrying `m` off `feed`, which comes to `load`, may sell
    /// for enough; `per_wh` is the least power a Wh of the work on it takes.
    fn wins(&self, m: f64, feed: f64, conc: bool, load: &Load, per_wh: f64, lines: &[Line]) -> bool {
        let Some((times, spare)) = self.x else { return false };
        if !(m > 0.0 && load.usd > 0.0) {
            return false;
        }
        let (cin, o) = (self.cin, &self.cin.ops);
        let plant_w = self.plant(m, feed, conc) + load.wh * per_wh;
        let plant_kg = if self.plant_kg_w > 0.0 { plant_w / self.plant_kg_w } else { 0.0 };
        // what the sealed store weighs, and what that comes to at the body
        let store = self.sealed_kg * py_min(load.sealed, m);
        let (stage_kg, stage_w) = self.stage(m, plant_kg + self.home * store);
        let dry = self.d0 + self.f * m + store;
        let flies = self.base_home + self.per_payload * m + self.home * store + plant_kg;
        let ship = dry * self.capsule_kg
            - cin.landing.map_or(0.0, |l| cost::landing_discount(l, m, self.capsule_kg));
        let lands = self.grow * m + self.d0 + store;
        let rest = self.common + self.beta * lands * self.ret_usd + self.fl.tps_frac * lands * o.tps_per_kg
            + plant_w * self.plant_usd_w + flies * self.out_tank
            + (if feed > self.feed_floor { o.ops_per_year * ((feed - self.feed_floor) / self.rate) } else { 0.0 });
        let least = self.fl.duration_floor;
        // what a line's flights cost, `again` of them by a ship that is back
        let flights = |again: f64| -> f64 {
            let per_kg = self.per_kg + again * (self.hub_kg - self.per_kg);
            let mut usd = flies * per_kg - dry * again * self.freight
                + ship * (1.0 - again * (1.0 - cin.ship_refit_fraction));
            let mut years = least;
            if stage_kg > 0.0 {
                let priced = stage_kg * (per_kg + self.out_tank) + stage_w * self.stage_w_usd;
                let burn = py_min(self.longest, py_max(least - self.stay_least, (priced * self.longest / o.ops_per_year).sqrt()));
                usd += priced * (self.longest / burn);
                years = py_max(least, burn + self.stay_least);
            }
            usd + o.ops_per_year * years
        };
        let new = flights(0.0);
        let mut usd = f64::INFINITY;
        let (mut was, mut had) = (0.0, new);
        for l in lines {
            usd = py_min(usd, l.fixed + new);
            if l.again > 0.0 {
                if l.again != was {
                    (was, had) = (l.again, flights(l.again));
                }
                usd = py_min(usd, l.fixed + had - l.rig_saves);
            }
        }
        let total = (1.0 + cin.contingency_fraction) * (usd + rest) * (1.0 - REL);
        !(total >= times * load.usd * UP + spare)
    }

    /// The corners of the loads that digging `[lo, hi]` gives.
    fn stretch(&self, lo: f64, hi: f64, m_max: f64) -> Seen {
        let mut seen = Seen { wins: None, m3: 0.0 };
        let stay = |feed: f64| self.stay_least + py_max(0.0, feed - self.feed_floor) / self.rate;
        if self.fl.duration_floor + stay(lo) - self.stay_least > self.p.max_dur * UP {
            return seen;
        }
        let mut room = [Line::default(); TRIPS];
        // under ISRU the fuel's feed is dug too, and the stay may be any longer one
        let (mut stay_most, mut per_wh) = (1e9, 0.0);
        if !self.isru {
            stay_most = stay(hi);
            per_wh = 1.0 / (py_max(hi, self.feed_floor) / self.rate * UP * 365.25 * 24.0);
        }
        let n = if self.x.is_none() { 0 } else {
            match self.lines(stay(lo), stay_most, &mut room) {
                Some(n) => n,
                None => return Seen { wins: Some(hi), m3: f64::INFINITY },
            }
        };
        let lines = &room[..n];
        let mut corner = |m: f64, feed: f64, conc: bool, load: Load| {
            seen.m3 = py_max(seen.m3, load.m3);
            if seen.wins.is_none() && self.wins(m, feed, conc, &load, per_wh, lines) {
                seen.wins = Some(feed);
            }
        };
        let raw = py_min(hi, self.raw_most);
        if raw >= lo {
            for m in [raw, lo] {
                corner(m, m, false, self.raw.mix(m, &self.raw, 0.0));
            }
        }
        if self.fill.is_empty() || m_max <= 0.0 {
            return seen;
        }
        // every load off one feed where a phase runs out, up to the most there is
        // the lift or the room for
        let mut walk = |feed: f64| {
            let (mut below, mut had) = (0.0f64, Load::default());
            for p in &self.fill {
                let (m, load) = (p.share * feed, p.all.mix(feed, &p.each, 0.0));
                if m <= m_max && load.m3 <= self.room_m3 {
                    corner(m, feed, true, load);
                    (below, had) = (m, load);
                    continue;
                }
                let m = py_min(m_max, below + py_max(0.0, self.room_m3 - had.m3) / p.each.m3);
                corner(m, feed, true, had.mix(1.0, &p.each, m - below));
                break;
            }
        };
        walk(hi);
        if lo > 0.0 {
            walk(lo);
        }
        let mut inside = |feed: f64| {
            if lo < feed && feed < hi {
                walk(feed);
            }
        };
        // where a phase's line meets the limits, and where the limits meet
        let (mut share, mut all) = (0.0f64, Load::default());
        for p in &self.fill {
            if p.share > 0.0 {
                inside(py_min(m_max / p.share, self.room_m3 / p.all.m3));
            }
            let feed = (self.room_m3 - m_max * p.each.m3) / (all.m3 - share * p.each.m3);
            if share * feed <= m_max * UP && m_max <= p.share * feed * UP {
                inside(feed);
            }
            (share, all) = (p.share, p.all);
        }
        seen
    }

    /// Whether any mission may win.
    fn any(&self) -> bool {
        if self.x.is_none() && self.p.c.hold_over <= 0 {
            return true;
        }
        let knee = py_min(self.feed_floor, self.feed_ub);
        let m_max = self.largest(0.0, true);
        if self.x.is_none() {
            // is there a load that needs more of the hold than `hold_over` pieces?
            return self.stretch(0.0, py_max(self.feed_floor, self.feed_ub), m_max).m3 > self.over_m3;
        }
        let may = |s: &Seen| if s.m3 > self.over_m3 { s.wins } else { None };
        if may(&self.stretch(0.0, knee, m_max)).is_some() {
            return true;
        }
        if self.feed_floor >= self.feed_ub {
            return false;
        }
        let m_max = self.largest(self.feed_floor, true);
        let mut todo = [(0.0f64, 0.0f64); STRETCHES];
        todo[0] = (self.feed_floor, self.feed_ub);
        let (mut left, mut looked) = (1, 0);
        while left > 0 {
            left -= 1;
            looked += 1;
            let (lo, hi) = todo[left];
            let Some(feed) = may(&self.stretch(lo, hi, m_max)) else { continue };
            if hi <= lo * NARROW || looked >= STRETCHES || left + 2 > STRETCHES {
                return true;
            }
            // the half that may win is looked at first
            let mid = (lo * hi).sqrt();
            let (first, then) = if feed < mid { ((lo, mid), (mid, hi)) } else { ((mid, hi), (lo, mid)) };
            todo[left] = then;
            todo[left + 1] = first;
            left += 2;
        }
        false
    }
}
