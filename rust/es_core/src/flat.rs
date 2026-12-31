//! The programme ladder where a rung's cost is one constant a (campaigns a
//! rig, rigs in a row) and two divisions (calc 1.52.0, spacemission 0.7.0).
//!
//! `ladder::run_ladder` prices each rung whole.  With no learning curve, no
//! interest on the programme's calendar and no reliability, everything in
//! `_mission_cost_tail` but the two development shares is the same for every
//! fleet that flies the same campaigns a rig and rigs in a row: the fleet
//! enters as F / N, whose exact value is 1 / W for all of them, so the rounded
//! one is too.  `Tail` keeps that constant, summed in the general code's own
//! order up to the first development share; `Book` keeps the sale's grant order
//! and its market keys, which the general code sorts and compares again at
//! every rung.  Every float is the one `run_ladder` makes; `ladder`'s tests hold the
//! two to the same bits, and anything not covered here answers None and is
//! priced there.
use crate::cargo;
use crate::ladder::{saw_rung, key_gt, key_le, objective_key, planted_capped, rig_age, ships_built, In, Pro};
use crate::{helpers, py_div, py_max, py_min};

/// Campaigns a rig up to here have a slot of their own; more are priced whole.
const TRIPS: usize = 16;

/// One rung's cost but for the development shares.
#[derive(Clone, Copy, Default)]
struct Tail {
    rows: i64,
    /// `upfront_lines` up to and with the launch insurance
    lines: f64,
    credit: f64,
}

/// `tail_total` for a programme of whole rigs: `n == fleet x w x rows`,
/// `w <= trips`.  None where Python raises.
fn tail(p: &Pro, trips: i64, trip_cap: Option<i64>, w: i64, rows: i64, many: bool) -> Option<Tail> {
    let mut rig_terminal_value = 0.0f64;
    if many {
        let mut life_used = py_div(rig_age(w, p.stay_yr, p.cadence, p.rig_ages_waiting), p.life_yr)?;
        if let Some(cap) = trip_cap {
            let duty = if p.rig_ages_waiting { cap } else { trips };
            life_used = py_max(life_used, py_div(w as f64, duty as f64)?);
        }
        life_used = py_min(1.0, life_used);
        rig_terminal_value = p.mining_rig_cost_total * (1.0 - life_used) * p.salvage;
    }
    let div = w as f64;
    let mining_rig_cost = (p.mining_rig_cost_total - rig_terminal_value) / div;
    let credit = rig_terminal_value / div;
    let (mut launch_cost, mut outbound_prop_cost, mut tank_base) = (p.launch_cost, p.outbound_prop_cost, p.tank_base);
    if let (Some((r0, r1, r2)), true) = (p.repeat_saved, many) {
        let repeat_share = 1.0 - 1.0 / w as f64;
        launch_cost -= repeat_share * r0;
        outbound_prop_cost -= repeat_share * r1;
        tank_base -= repeat_share * r2;
    }
    let mut capsule_cost = p.capsule_base;
    if let (Some(u), true) = (p.reuse.as_ref(), many) {
        let in_a_row = w * rows;
        let (built, rigs) = ships_built(in_a_row, w, u.slots_away, u.trips, u.rigs_too);
        let again = (in_a_row - built) as f64 / in_a_row as f64 * u.back;
        let with_rig = rigs as f64 / in_a_row as f64 * u.back;
        let (r0, r1) = p.repeat_saved.map_or((0.0, 0.0), |r| (r.0, r.1));
        let launch_less = again * (p.launch_cost - r0 - u.flight_usd) + with_rig * (r0 - u.rig_usd);
        let fuel_less = again * (p.outbound_prop_cost - r1 - u.fuel_usd) + with_rig * (r1 - u.rig_fuel_usd);
        let ships = p.capsule_base * (1.0 - again * (1.0 - u.refit));
        if capsule_cost - ships + launch_less + fuel_less > 0.0 {
            launch_cost -= launch_less;
            outbound_prop_cost -= fuel_less;
            capsule_cost = ships;
        }
    }
    let power_system_cost = p.power_base;
    let ep_system_cost = if p.ep_kw > 0.0 { p.ep_base } else { 0.0 };
    let tank_cost = if p.tank_mass > 0.0 { tank_base } else { 0.0 };
    let hardware_cost = mining_rig_cost + capsule_cost + power_system_cost + ep_system_cost + tank_cost;
    let heat_shield_cost = if p.tps_mass > 0.0 { p.tps_base } else { 0.0 };
    let book = p.mining_rig_cost_total + capsule_cost + power_system_cost + ep_system_cost + tank_cost + heat_shield_cost;
    let launch_insurance_cost = p.launch_ins_pct * (launch_cost + book);
    let lines = launch_cost + outbound_prop_cost + hardware_cost + heat_shield_cost
        + p.licensing_cost + p.liability_cost + launch_insurance_cost;
    Some(Tail { rows, lines, credit })
}

impl Tail {
    #[inline(always)]
    fn total(&self, p: &Pro, n: i64) -> f64 {
        let upfront_lines = self.lines + p.nre_base / n as f64 + p.autonomy_nre_total / n as f64
            + (if p.return_prop_is_ongoing { 0.0 } else { p.return_prop_cost });
        let mut upfront_with_cont = upfront_lines * p.cont;
        let mut end_with_cont = p.end_with_cont;
        if p.mult_upfront != p.mult_end && self.credit != 0.0 {
            upfront_with_cont += self.credit * p.cont;
            end_with_cont -= self.credit * p.cont;
        }
        let total = upfront_with_cont * p.mult_upfront + p.ongoing_with_cont * p.mult_ongoing + end_with_cont * p.mult_end;
        #[cfg(feature = "planted_ladder_defect")]
        let total = f64::from_bits(total.to_bits() ^ 1);
        total
    }
}

#[derive(Clone, Copy)]
struct Term {
    kg: f64,
    price: f64,
    mkt: f64,
    key: usize,
}

/// `capped_sale_value` over one hold, asked at many windows.
#[derive(Default)]
struct Book {
    terms: Vec<Term>,
    /// the grant order: dearest first, ties as listed
    order: Vec<u32>,
    grants: Vec<f64>,
    fetched: Vec<f64>,
    left: Vec<f64>,
    past: Vec<f64>,
    /// no market binds in a window this long or longer
    free: f64,
    /// a longer window never sells for less, by more than rounding (`load`)
    rising: bool,
    /// this ladder's sales: (window, value)
    sold: Vec<(f64, f64)>,
}

/// What `left` and `past` hold for a market nothing has been sold in yet.
const NONE_YET: f64 = f64::NEG_INFINITY;

impl Book {
    /// False where the general code must answer.
    ///
    /// **A longer window never sells for less** (`rising`).  The grant order is the
    /// same at every window, so a market's kilograms queue the same way in each and
    /// the x-th fetches its price times what is left of it at x / (ceiling a year x
    /// window): 1 up to the ceiling; past it nothing, a fixed share of at most 1, or
    /// (x / ceiling)^(-1/elasticity), which falls with x and so rises with the window.
    /// No price is negative, so no kilogram fetches less.  In floats a sale is a sum of
    /// such terms, none negative, each good to a few parts in 1e16; the curve's own
    /// divides a difference by 1 - 1/elasticity, so a curve within a thousandth of that
    /// being nothing is left out.  `ABOVE` is a million times what is left.
    fn load(&mut self, terms: &[(f64, f64, f64, &str)], pool: &[(f64, f64)], frac: f64) -> bool {
        self.sold.clear();
        self.rising = terms.iter().all(|t| t.0 >= 0.0 && t.1 >= 0.0) && frac <= 1.0
            && (frac >= 0.0 || (1.0 + 1.0 / frac).abs() > 1e-3);
        self.terms.clear();
        self.free = 0.0;
        if !terms.iter().all(|t| t.0.is_finite() && t.1.is_finite() && t.2 >= 0.0) {
            return false;
        }
        let mut keys = 0usize;
        for (i, t) in terms.iter().enumerate() {
            let key = match terms[..i].iter().position(|o| crate::same(o.3, t.3)) {
                Some(j) => self.terms[j].key,
                None => { keys += 1; keys - 1 }
            };
            self.terms.push(Term { kg: t.0, price: t.1, mkt: t.2, key });
        }
        self.order.clear();
        self.order.extend(0..terms.len() as u32);
        let ts = &self.terms;
        self.order.sort_by(|&a, &b| (-ts[a as usize].price).partial_cmp(&(-ts[b as usize].price)).unwrap());
        self.grants.clear();
        self.grants.resize(terms.len(), 0.0);
        self.fetched.clear();
        self.fetched.resize(terms.len(), 0.0);
        self.left.clear();
        self.left.resize(keys, NONE_YET);
        self.past.clear();
        self.past.resize(keys, NONE_YET);
        for &(kg, mkt) in pool {
            if kg > 0.0 {
                let w = kg / mkt * (1.0 + 1e-12);        // inf where nothing is bought
                if !(w <= self.free) {
                    self.free = w;
                }
            }
        }
        true
    }

    /// The most a sale over `window` can come to, by the sales already made.
    fn at_most(&self, window: f64) -> f64 {
        const ABOVE: f64 = 1.0 + 1e-9;
        let mut most = f64::INFINITY;
        for &(w, g) in &self.sold {
            if w >= window && g < most {
                most = g;
            }
        }
        most * ABOVE
    }

    /// `capped_sale_value(terms, window, frac).0`
    fn sell(&mut self, window: f64, frac: f64) -> f64 {
        let (sells, curve) = (frac > 0.0, frac < 0.0);
        self.left.fill(NONE_YET);
        if curve {
            self.past.fill(NONE_YET);
        }
        for &i in &self.order {
            let i = i as usize;
            let t = self.terms[i];
            let known = self.left[t.key];
            let allowance = if known == NONE_YET { t.mkt * window } else { known };
            let over = t.kg > allowance;
            self.grants[i] = if over { allowance } else { t.kg };
            self.left[t.key] = if over { 0.0 } else { allowance - t.kg };
            if curve && over {
                let ceiling = t.mkt * window;
                self.fetched[i] = NONE_YET;
                if ceiling > 0.0 {
                    let start = if self.past[t.key] == NONE_YET { 1.0 } else { self.past[t.key] };
                    let end = start + (t.kg - allowance) / ceiling;
                    self.fetched[i] = ceiling * cargo::surplus_ceilings(start, end, -frac).unwrap_or(f64::NAN);
                    self.past[t.key] = end;
                }
            }
        }
        let mut value = 0.0f64;
        for (i, t) in self.terms.iter().enumerate() {
            let granted = self.grants[i];
            if t.kg > granted {
                value += granted * t.price;
                if sells {
                    value += (t.kg - granted) * t.price * frac;
                } else if curve && self.fetched[i] != NONE_YET {
                    value += self.fetched[i] * t.price;
                }
            } else {
                value += t.kg * t.price;
            }
        }
        #[cfg(feature = "planted_knapsack_defect")]
        {
            if value != 0.0 {
                value = f64::from_bits(value.to_bits() ^ 1);
            }
        }
        value
    }
}

thread_local! {
    static BOOK: std::cell::RefCell<Book> = std::cell::RefCell::new(Book::default());
}

#[cfg(test)]
thread_local! {
    /// how many ladders were answered here
    pub(crate) static TOOK: std::cell::Cell<usize> = const { std::cell::Cell::new(0) };
    /// how many sales another settled
    pub(crate) static SPARED: std::cell::Cell<usize> = const { std::cell::Cell::new(0) };
}

/// What the ladder did, for verify.py check 8 (`ladder::LadderTrace`).
pub(crate) struct Seen<'a> {
    pub rungs: &'a mut Vec<f64>,
    pub sales: &'a mut Vec<f64>,
}

/// (n, fleet, campaigns a rig, rigs in a row, rungs priced, total, gross)
pub(crate) type Won = (i64, i64, i64, i64, i64, f64, f64);

/// `ladder::run_ladder`'s answer, or None where that must give it.
pub(crate) fn run(x: &In, p: &Pro, fleets: &[i64], every_fleet: bool, seen: Option<Seen<'_>>) -> Option<Won> {
    let flat = !x.audit && !x.model_reliability && !x.saturation_applies
        && p.lc_rate.is_some_and(|r| r >= 1.0 || r <= 0.0) && p.wacc.is_some_and(|w| w <= 0.0);
    let (trips, _, trip_cap) = p.rig_trips?;
    if !flat || trips < 1 || trips as usize >= TRIPS || fleets.is_empty() || x.programmes.len() < 2
        || !(x.mission_duration_yr > 0.0 && x.cadence_yr >= 0.0 && x.mission_duration_yr.is_finite() && x.cadence_yr.is_finite())
        || !x.programmes.iter().all(|&(n, f, w)| w.is_some_and(|w| f >= 1 && 1 <= w && w <= trips && n == f * w)) {
        return None;
    }
    BOOK.with(|b| {
        let mut b = b.try_borrow_mut().ok()?;
        let frac = if x.capacity_applies {
            let (terms, frac) = x.native_sale.as_ref()?;
            if frac.is_nan() || !b.load(terms, &x.market_pool, *frac) {
                return None;
            }
            *frac
        } else {
            0.0
        };
        let won = climb(x, p, fleets, every_fleet, trips, trip_cap, &mut b, frac, seen);
        #[cfg(test)]
        TOOK.with(|t| t.set(t.get() + usize::from(won.is_some())));
        won
    })
}

#[allow(clippy::too_many_arguments)]
fn climb(x: &In, p: &Pro, ladder: &[i64], every_fleet: bool, trips: i64, trip_cap: Option<i64>,
         book: &mut Book, frac: f64, mut seen: Option<Seen<'_>>) -> Option<Won> {
    // [one rig a line, a line of rigs], by campaigns a rig; `rows` 0 is unset
    let mut tails = [[Tail::default(); 2]; TRIPS];
    let mut best: Won = (0, 0, 0, 0, 0, 0.0, 0.0);
    let mut best_key = (f64::NEG_INFINITY, f64::NEG_INFINITY);
    let mut priced = 0i64;
    let mut sold: Vec<(i64, i64)> = Vec::new();
    let mut attempt = |n: i64, f: i64, w: i64, rows: i64, best: &mut Won| -> Option<()> {
        let total = if n > 1 {
            let t = &mut tails[w as usize][(rows > 1) as usize];
            if t.rows != rows {
                *t = tail(p, trips, trip_cap, w, rows, true)?;
            }
            t.total(p, n)
        } else {
            tail(p, trips, trip_cap, w, rows, false)?.total(p, n)
        };
        priced += 1;
        let mut g = x.gross_base;
        if x.capacity_applies {
            let window = if x.model_market_wave_clock {
                (x.mission_duration_yr + (w * rows - 1) as f64 * x.cadence_yr) / n as f64
            } else {
                let steady = py_max(0.0, x.cadence_yr) / f as f64;
                (py_max(0.0, x.mission_duration_yr) + (n - 1) as f64 * steady) / n as f64
            };
            if window < book.free && x.market_pool.iter().any(|&(kg, mkt)| kg > mkt * window) {
                if x.rung_bound && priced > 1 {
                    let ub = x.rung_gross_ub;
                    let k = objective_key(ub - total, ub, total, x.on_profit);
                    if k.0.is_nan() || k.1.is_nan() {
                        return None;
                    }
                    if key_le(k, best_key) {
                        if let Some(s) = seen.as_mut() {
                            saw_rung(s.rungs, total);
                        }
                        return Some(());
                    }
                }
                // a sale already made over a longer window may settle it.  Check 8 is
                // shown every sale the general code makes, so there each is made
                if seen.is_none() && book.rising && priced > 1 {
                    let most = book.at_most(window);
                    if most < f64::INFINITY && key_le(objective_key(most - total, most, total, x.on_profit), best_key) {
                        #[cfg(test)]
                        SPARED.with(|t| t.set(t.get() + 1));
                        return Some(());
                    }
                }
                g = planted_capped(book.sell(window, frac));
                if g.is_nan() {
                    return None;
                }
                book.sold.push((window, g));
                // the general code remembers a fleet's sale, so check 8 sees it once
                if let Some(s) = seen.as_mut() {
                    if !sold.contains(&(n, f)) {
                        sold.push((n, f));
                        s.sales.push(g);
                    }
                }
            }
        }
        if let Some(s) = seen.as_mut() {
            saw_rung(s.rungs, total);
        }
        let key = objective_key(g - total, g, total, x.on_profit);
        if key.0.is_nan() || key.1.is_nan() {
            return None;
        }
        if priced == 1 || key_gt(key, best_key) {
            best_key = key;
            *best = (n, f, w, rows, 0, total, g);
        }
        Some(())
    };
    // `_rows_most`: the most rigs that may follow one another, and the rock lasts for
    let rows_most = |n: i64, w: i64| -> Option<i64> {
        let most = x.launch_slots / w;
        if most > 1 && (n * most) as f64 > x.max_n {
            return crate::evaluator::py_int(crate::evaluator::py_floordiv(x.max_n, n as f64)?);
        }
        Some(most)
    };
    for &(n, f, w) in &x.programmes {
        attempt(n, f, w?, 1, &mut best)?;
    }
    if x.launch_slots != 0 {
        for &(n, f, w) in &x.programmes {
            let w = w?;
            let rows = rows_most(n, w)?;
            if rows > 1 {
                attempt(n * rows, f, w, rows, &mut best)?;
            }
        }
    }
    let (_, f_best, w, rows, ..) = best;
    for f in helpers::fleet_refinement(f_best, ladder, ladder[0], ladder[ladder.len() - 1], every_fleet)? {
        let n = f * w * rows;
        if n < x.n_floor || (n as f64) > x.max_n {
            continue;
        }
        attempt(n, f, w, rows, &mut best)?;
    }
    if x.launch_slots != 0 {
        let (f, rows) = (best.1, best.3);
        for g in (1..=rows_most(f * w, w)?).rev() {
            if g != rows && f * w * g >= x.n_floor {
                attempt(f * w * g, f, w, g, &mut best)?;
            }
        }
    }
    best.4 = priced;
    Some(best)
}
