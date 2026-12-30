//! The pre-filter's second stage in Rust (calc 1.49.6, after M4 of
//! RATIO_SEARCH.md): `_closes_carrying_its_own_stage`, with `_pass1_cascade`
//! and `_ep_stage_floor` under it, line for line.
//!
//! `Prefilter(cfg)` holds the config reads (one per body: calc builds it in
//! `evaluate_asteroid`, inside which the config cannot change);
//! `.closes(...)` answers True, False, or None where Python must answer (an
//! input that is not an exact float, the payload solver's own fallback, a
//! division Python would raise on).  None costs time and never a decision.

use crate::{py_div, py_exp, py_max, solve, Outcome};
use pyo3::exceptions::PyTypeError;
use pyo3::prelude::*;
use pyo3::types::{PyBool, PyDict, PyFloat, PyTuple};

/// The config fields the second stage reads.
struct Cfg {
    p1: P1,
    model_low_thrust_time: bool,
    size_ep_on_flown_load: bool,
    damp_sizing_loop: bool,
    separate_ep_units: bool,
    carry_ep_home: bool,
}

#[pyclass(frozen, module = "es_core")]
pub(crate) struct Prefilter {
    c: Option<Cfg>,
}

fn fx(v: &Bound<'_, PyAny>) -> Option<f64> {
    v.downcast_exact::<PyFloat>().ok().map(|f| f.value())
}

/// A config number as Python's arithmetic uses it: a float, or an int it
/// converts exactly (|n| < 2**53).
fn num(v: &Bound<'_, PyAny>) -> Option<f64> {
    if let Some(f) = fx(v) {
        return Some(f);
    }
    let n: i64 = v.downcast_exact::<pyo3::types::PyInt>().ok()?.extract().ok()?;
    if n.abs() < (1i64 << 53) { Some(n as f64) } else { None }
}

fn fo(v: &Bound<'_, PyAny>) -> Option<Option<f64>> {
    if v.is_none() { Some(None) } else { fx(v).map(Some) }
}

/// `(viable, m_outbound_prop, m_return_prop, k_ret, r_ret)` of a solve, or
/// None where the solver falls back to Python.
pub(crate) fn cascade(o: &Outcome) -> (bool, f64, f64, f64, f64) {
    match *o {
        Outcome::Infeasible { r_ret, .. } => (false, 0.0, 0.0, 1.0, r_ret),
        Outcome::Isru { m_outbound_prop, k, r_ret, .. } => (true, m_outbound_prop, 0.0, k, r_ret),
        Outcome::Full { m_outbound_prop, m_return_prop, k, r_ret, .. } => (true, m_outbound_prop, m_return_prop, k, r_ret),
    }
}

/// What `_pass1_cascade` and `_ep_stage_floor` read of the config.
#[derive(Clone, Debug)]
pub(crate) struct P1 {
    pub g0: f64,
    pub model_tank_mass: bool,
    pub model_propellant_boiloff: bool,
    pub station_keeping_floor_yr: f64,
    pub mining_hardware_kg: f64,
    pub return_vehicle_dry_kg: f64,
    pub ep_target_thrust_yr: f64,
}

/// A propellant's sizing constants: `(dv_penalty, thruster_eff_row,
/// thruster_kg_per_n_row, tank_frac, isp_s_val, boiloff_pct)`.
pub(crate) type Sc = (f64, Option<f64>, Option<f64>, f64, f64, f64);

/// `_pass1_cascade`: `Some(Some((cascade, dv_ret_eff)))`, `Some(None)` where
/// Python returns None (an overflow it catches), or None where Python raises
/// or the solver falls back (ask Python).
#[allow(clippy::too_many_arguments)]
pub(crate) fn pass1_cascade(
    c: &P1, leo: f64, sc: Sc, structure_frac: f64, window_wait_yr: f64,
    dv_out_m_s: f64, dv_ret_m_s: f64, tps_frac: f64, isru: bool,
) -> Option<Option<(Outcome, f64)>> {
    let (dv_penalty, _te, _tk, tank_frac0, isp, boiloff_pct) = sc;
    let tank_frac = if c.model_tank_mass { tank_frac0 } else { 0.0 };
    let dv_out = dv_out_m_s * dv_penalty;
    let dv_ret = dv_ret_m_s * dv_penalty;
    let mut dv_ret_eff = dv_ret;
    if c.model_propellant_boiloff && boiloff_pct > 0.0 && !isru {
        let outbound_yr = py_max(0.5, 0.000_23 * dv_out);
        let stay_est_yr = c.station_keeping_floor_yr + window_wait_yr;
        // an OverflowError is caught: None
        let Some(boiloff_factor) = py_exp(boiloff_pct / 100.0 * (outbound_yr + stay_est_yr) * 365.25)
            else { return Some(None) };
        // a ZeroDivisionError is not: Python raises
        let Some(r_ret_raw) = py_exp(py_div(dv_ret, isp * c.g0)?) else { return Some(None) };
        let r_ret_eff = 1.0 + (r_ret_raw - 1.0) * boiloff_factor;
        if !(r_ret_eff.is_finite() && r_ret_eff > 0.0) {
            return Some(None);
        }
        dv_ret_eff = isp * c.g0 * crate::sizing::py_log(r_ret_eff)?;
    }
    let pass1 = solve(c.g0, leo, isp, dv_out, dv_ret_eff, c.mining_hardware_kg,
                      c.return_vehicle_dry_kg, tps_frac, isru, structure_frac, tank_frac)?;
    Some(Some((pass1, dv_ret_eff)))
}

/// `_ep_stage_floor(pass1, ...)`: `(ep_kg, ep_power_w)`, None where Python
/// would raise.
pub(crate) fn ep_stage_floor(
    c: &P1, pass1: &Outcome, sc: Sc, ops: &[f64; 12], solar_w_per_kg: f64,
    tps_frac: f64, floor_basis: bool,
) -> Option<(f64, f64)> {
    let (_viable, m_out, m_ret, k_ret, r_ret) = cascade(pass1);
    let (b_out, b_ret) = if floor_basis {
        (m_out, k_ret * (1.0 + tps_frac) * c.return_vehicle_dry_kg * (r_ret - 1.0))
    } else {
        (m_out, m_ret)
    };
    #[allow(unused_mut)]
    let (mut ep_kg, ep_power_w) = ep_stage_kg(c, sc, ops, solar_w_per_kg, b_out + b_ret)?;
    #[cfg(feature = "planted_prefilter_defect")]
    {
        ep_kg *= 0.5;
    }
    Some((ep_kg, ep_power_w))
}

/// `_ep_device_consts(True, ...)` and `_ep_stage_kg` on `m` kg of fuel:
/// `(ep_kg, ep_power_w)`, None where Python would raise.
pub(crate) fn ep_stage_kg(
    c: &P1, sc: Sc, ops: &[f64; 12], solar_w_per_kg: f64, m: f64,
) -> Option<(f64, f64)> {
    let (_dv_penalty, thr_eff_row, thr_kgpn_row, _tank, isp, _boil) = sc;
    // `_ep_device_consts(True, ...)`
    let (ep_eff, ep_kg_per_kw, ppu_only) = (ops[3], ops[4], ops[6]);
    let eff_used = thr_eff_row.unwrap_or(ep_eff);
    let (thruster_kg_per_n, ppu_kg_per_kw) = match thr_kgpn_row {
        Some(v) => (v, ppu_only),
        None => (0.0, ep_kg_per_kw),
    };
    // `_ep_stage_kg`
    let t_yr = c.ep_target_thrust_yr;
    let ep_power_w = if t_yr <= 0.0 || m <= 0.0 {
        0.0
    } else {
        let ve = isp * c.g0;
        let seconds = t_yr * 365.25 * 24.0 * 3600.0;
        py_div(m * ve * ve, 2.0 * eff_used * seconds)?
    };
    let ep_thrust_n = if t_yr <= 0.0 || m <= 0.0 || isp <= 0.0 {
        0.0
    } else {
        let seconds = t_yr * 365.25 * 24.0 * 3600.0;
        py_div(m * (isp * c.g0), seconds)?
    };
    let array_kg = if solar_w_per_kg > 0.0 { py_div(ep_power_w, solar_w_per_kg)? } else { 0.0 };
    let ppu_kg = ep_power_w / 1000.0 * ppu_kg_per_kw;
    let thruster_kg = ep_thrust_n * thruster_kg_per_n;
    Some((array_kg + ppu_kg + thruster_kg, ep_power_w))
}

/// `_BURN_RTOL`: how far past its thrust time the stage flown may burn.
pub(crate) const BURN_RTOL: f64 = 0.01;

/// `_flown_stage_floor`'s closure (calc 1.52.0): the least electric stage a
/// mission carries when its stage is sized on the fuel flown.  calc's docstring
/// is the proof.
pub(crate) struct FlownFloor {
    e_kg: f64, e_w: f64, back: f64, push: f64, w: f64, grow: f64, rig: f64, d0: f64,
    two: bool, home: bool, left_one: f64, out: f64, left_two: f64,
    load_ret: f64, launch_ret: f64, watts_ret: f64,
}

/// `_flown_stage_floor(...)`; None where Python would raise or `pass1` is a
/// refusal.
#[allow(clippy::too_many_arguments)]
pub(crate) fn flown_stage_floor(
    c: &P1, pass1: &Outcome, sc: Sc, ops: &[f64; 12], solar_w_per_kg: f64,
    structure_frac: f64, tps_frac: f64, isru: bool, two: bool, carry: bool,
) -> Option<FlownFloor> {
    let (r_out, k_out) = match *pass1 {
        Outcome::Full { r_out, k_out, .. } | Outcome::Isru { r_out, k_out, .. } => (r_out, k_out),
        Outcome::Infeasible { .. } => return None,
    };
    let (_v, _mo, _mr, k_ret, r_ret) = cascade(pass1);
    let (kg, watts) = ep_stage_kg(c, sc, ops, solar_w_per_kg, 1.0)?;
    let longest = (1.0 + BURN_RTOL) * (1.0 + 1e-9);
    let e_kg = kg / longest;
    let e_w = watts / longest;
    let ks = k_ret * (1.0 + tps_frac);
    let back = ks * (r_ret - 1.0);
    let push = k_out * (r_out - 1.0);
    let w = ks * (if isru { 1.0 } else { r_ret });
    let home = two || carry;
    let (out, ret) = (e_kg * push, e_kg * back);
    let left_two = 1.0 - out - ret;
    let (mut load_ret, mut launch_ret, mut watts_ret) = (0.0, 0.0, 0.0);
    if two && left_two > 0.0 {
        let both = out * w / left_two;
        load_ret = w * ret / left_two;
        (launch_ret, watts_ret) = (ret * (w + both), ret * (1.0 + both));
    }
    Some(FlownFloor {
        e_kg, e_w, back, push, w, grow: 1.0 + py_max(0.0, structure_frac),
        rig: c.mining_hardware_kg, d0: c.return_vehicle_dry_kg, two, home,
        left_one: 1.0 - e_kg * (if home { push * w + back } else { push }),
        out, left_two, load_ret, launch_ret, watts_ret,
    })
}

impl FlownFloor {
    /// The two layouts `stage` takes the lesser of, each as `(launch mass, watts,
    /// return fuel its own way home takes)`, the first infinite where it cannot fly.
    ///
    /// One stage flown home is W / w at the body.  Of two units the one flown home
    /// is y >= B D / c, whatever is left out there (calc's docstring: the first
    /// term of its inequality is positive).  Linear in the load, as `stage` is
    /// concave, and as `stage` they grow at least as the time they burn shrinks.
    pub(crate) fn layouts(&self, m: f64, plant_kg: f64) -> [(f64, f64, f64); 2] {
        let s = self;
        let dry = s.grow * m + s.d0;
        let others = s.rig + plant_kg + s.w * dry - m;
        let mut out = [(f64::INFINITY, 0.0, 0.0); 2];
        if s.left_one > 0.0 {
            let kg = s.e_kg * ((s.push * others + s.back * dry) / s.left_one);
            out[0] = if s.home { (s.w * kg, s.e_w * (kg / s.e_kg), s.back * kg) } else { (kg, s.e_w * (kg / s.e_kg), 0.0) };
        }
        if s.two && s.left_two > 0.0 {
            let root = (s.out * (others + s.load_ret * dry)).sqrt();
            let (kg, all) = (root + (s.launch_ret * dry).sqrt(), root + (s.watts_ret * dry).sqrt());
            out[1] = (kg * kg / s.left_two, s.e_w * (all * all / s.left_two / s.e_kg),
                      s.back * (s.e_kg * s.back * dry / s.left_two));
        }
        out
    }

    /// `stage(m, plant_kg)`: the least `(launch mass, watts)` under payload m.
    pub(crate) fn stage(&self, m: f64, plant_kg: f64) -> (f64, f64) {
        let s = self;
        let dry = s.grow * m + s.d0;
        let others = s.rig + plant_kg + s.w * dry - m;
        let (mut kg, mut fuel) = (f64::INFINITY, f64::INFINITY);
        if s.left_one > 0.0 {
            fuel = (s.push * others + s.back * dry) / s.left_one;
            kg = (if s.home { s.w } else { 1.0 }) * (s.e_kg * fuel);
        }
        if s.two && s.left_two > 0.0 {
            let root = (s.out * (others + s.load_ret * dry)).sqrt();
            let units = root + (s.launch_ret * dry).sqrt();
            let units_kg = units * units / s.left_two;
            let units = root + (s.watts_ret * dry).sqrt();
            let units_fuel = units * units / s.left_two / s.e_kg;
            if units_kg < kg {
                kg = units_kg;
            }
            if units_fuel < fuel {
                fuel = units_fuel;
            }
        }
        #[cfg(feature = "planted_bound_defect")]
        {
            kg *= 1.6;
        }
        #[cfg(feature = "planted_prefilter_defect")]
        {
            kg *= 0.5;
        }
        (kg, s.e_w * fuel)
    }
}

impl Prefilter {
    #[allow(clippy::too_many_arguments)]
    pub(crate) fn closes_native(
        &self, leo: f64, sc: Sc, ops: &[f64; 12],
        solar_w_per_kg: f64, structure_frac: f64, window_wait_yr: f64,
        dv_out_m_s: f64, dv_ret_m_s: f64, tps_frac: f64, isru: bool,
    ) -> Option<bool> {
        let c = self.c.as_ref()?;
        let p1 = &c.p1;
        let (dv_penalty, _te, _tk, tank_frac0, isp, _boil) = sc;
        let tank_frac = if p1.model_tank_mass { tank_frac0 } else { 0.0 };
        if !(c.model_low_thrust_time && dv_penalty > 1.0) {
            return Some(true);
        }
        let Some((pass1, dv_ret_eff)) = pass1_cascade(p1, leo, sc, structure_frac, window_wait_yr,
                                                      dv_out_m_s, dv_ret_m_s, tps_frac, isru)?
            else { return Some(true) };
        if !cascade(&pass1).0 {
            return Some(false);
        }
        let floor_basis = c.damp_sizing_loop && !isru;
        let mut ep_kg;
        if c.size_ep_on_flown_load {
            ep_kg = flown_stage_floor(p1, &pass1, sc, ops, solar_w_per_kg, structure_frac, tps_frac, isru,
                                      c.separate_ep_units, c.carry_ep_home)?.stage(0.0, 0.0).0;
            if ep_kg == f64::INFINITY {
                return Some(false);
            }
        } else {
            (ep_kg, _) = ep_stage_floor(p1, &pass1, sc, ops, solar_w_per_kg, tps_frac, floor_basis)?;
            if floor_basis {
                ep_kg = py_max(0.0, ep_kg - 0.01 * py_max(ep_kg, 1.0));
            }
        }
        if ep_kg <= 0.0 {
            return Some(true);
        }
        let o = solve(p1.g0, leo, isp, dv_out_m_s * dv_penalty, dv_ret_eff, p1.mining_hardware_kg + ep_kg,
                      p1.return_vehicle_dry_kg, tps_frac, isru, structure_frac, tank_frac)?;
        Some(cascade(&o).0)
    }
}

#[pymethods]
impl Prefilter {
    /// `cfg`: the config fields above by name, and `g0`.  A value of the
    /// wrong type makes every answer None (Python's).
    #[new]
    fn new(cfg: Bound<'_, PyDict>) -> PyResult<Self> {
        let get = |n: &str| -> PyResult<Bound<'_, PyAny>> {
            cfg.get_item(crate::pykey(cfg.py(), n))?.ok_or_else(|| PyTypeError::new_err(format!("Prefilter: missing {n:?}")))
        };
        let bx = |v: &Bound<'_, PyAny>| v.downcast_exact::<PyBool>().ok().map(|b| b.is_true());
        let c = (|| -> PyResult<Option<Cfg>> {
            Ok(Some(Cfg {
                p1: P1 {
                    g0: match fx(&get("g0")?) { Some(v) => v, None => return Ok(None) },
                    model_tank_mass: match bx(&get("model_tank_mass")?) { Some(v) => v, None => return Ok(None) },
                    model_propellant_boiloff: match bx(&get("model_propellant_boiloff")?) { Some(v) => v, None => return Ok(None) },
                    station_keeping_floor_yr: match num(&get("station_keeping_floor_yr")?) { Some(v) => v, None => return Ok(None) },
                    mining_hardware_kg: match num(&get("mining_hardware_kg")?) { Some(v) => v, None => return Ok(None) },
                    return_vehicle_dry_kg: match num(&get("return_vehicle_dry_kg")?) { Some(v) => v, None => return Ok(None) },
                    ep_target_thrust_yr: match num(&get("ep_target_thrust_yr")?) { Some(v) => v, None => return Ok(None) },
                },
                model_low_thrust_time: match bx(&get("model_low_thrust_time")?) { Some(v) => v, None => return Ok(None) },
                size_ep_on_flown_load: match bx(&get("size_ep_on_flown_load")?) { Some(v) => v, None => return Ok(None) },
                damp_sizing_loop: match bx(&get("damp_sizing_loop")?) { Some(v) => v, None => return Ok(None) },
                separate_ep_units: match bx(&get("separate_ep_units")?) { Some(v) => v, None => return Ok(None) },
                carry_ep_home: match bx(&get("carry_ep_home")?) { Some(v) => v, None => return Ok(None) },
            }))
        })()?;
        Ok(Prefilter { c })
    }

    /// `_closes_carrying_its_own_stage(leo, sizing_consts, ops, ...)` minus
    /// its `config`: True, False, or None (ask Python).
    #[allow(clippy::too_many_arguments)]
    fn closes(
        &self, leo: Bound<'_, PyAny>, sizing_consts: Bound<'_, PyAny>, ops: Bound<'_, PyAny>,
        solar_w_per_kg: Bound<'_, PyAny>, structure_frac: Bound<'_, PyAny>,
        window_wait_yr: Bound<'_, PyAny>, dv_out_m_s: Bound<'_, PyAny>, dv_ret_m_s: Bound<'_, PyAny>,
        tps_frac: Bound<'_, PyAny>, isru: Bound<'_, PyAny>,
    ) -> Option<bool> {
        let sct = sizing_consts.downcast_exact::<PyTuple>().ok()?;
        if sct.len() != 6 {
            return None;
        }
        let it = |i: usize| sct.get_item(i).ok();
        let sc = (fx(&it(0)?)?, fo(&it(1)?)?, fo(&it(2)?)?, fx(&it(3)?)?, fx(&it(4)?)?, fx(&it(5)?)?);
        let opt = ops.downcast_exact::<PyTuple>().ok()?;
        if opt.len() != 12 {
            return None;
        }
        let mut o = [0.0f64; 12];
        for (i, slot) in o.iter_mut().enumerate() {
            *slot = fx(&opt.get_item(i).ok()?)?;
        }
        let isru = isru.downcast_exact::<PyBool>().ok()?.is_true();
        self.closes_native(fx(&leo)?, sc, &o, fx(&solar_w_per_kg)?, fx(&structure_frac)?,
                           fx(&window_wait_yr)?, fx(&dv_out_m_s)?, fx(&dv_ret_m_s)?, fx(&tps_frac)?, isru)
    }
}
