//! calc's `_search_load` for a combo that won its search, in one call (calc 1.52.0).
//!
//! The same loads and ratios in the same order, each priced as `M3fHandle.key` prices
//! it, and every comparison Python's.  The powers of two come from Python, whose
//! `**` they are.
//!
//! Of the missions a body keeps only the best is written, and most of the others are
//! out of its reach whatever they load: `Parsed::reaches` says so for every load and
//! every ratio at once, for less than one of either costs to price.  `audit_reach`
//! searches those all the same and stops the run if one gets there.
use pyo3::exceptions::PyTypeError;
use pyo3::prelude::*;
use pyo3::types::PyDict;

use crate::evaluator::Cand;
use crate::frame::{self, Parsed};
use crate::{py_max, py_min};

/// A combo that won its search: what `calc._native_loop` leaves in the mission's
/// `_combo`.  Its hold may be in as few pieces as it likes (`calc._any_pieces`).
#[pyclass(frozen, module = "es_core")]
pub(crate) struct Won {
    p: Parsed,
    x: Cand,
}

impl Won {
    pub(crate) fn new(p: &Parsed, x: Cand) -> Won {
        let mut p = p.clone();
        p.c.hold_over = 0;
        Won { p, x }
    }

    /// False only where no load of this combo's has a key above `key`.
    fn may(&self, key: (f64, f64)) -> bool {
        let mut fl = None;
        self.p.bound_on_the_way(&self.x, &mut fl);
        fl.map_or(true, |fl| self.p.reaches(&self.x, &fl, Some(key), 1.0).unwrap_or(true))
    }
}

/// `(m, r)` as Python's set tells them apart.
type At = (f64, f64);

#[pymethods]
impl Won {
    /// `_search_load` from a mission with this key, load and ratio:
    /// `(priced, key, (mission, load, ratio) or None)`.
    ///
    /// None where Python must answer, and False where the mission cannot get above
    /// `beat`, the key of another.  `first` is the first smaller loads', as shares;
    /// `steps` a step down and one up for each round.
    #[allow(clippy::too_many_arguments)]
    fn loads<'py>(&self, py: Python<'py>, key: (f64, f64), load: f64, ratio: f64, conc: bool, top: f64,
                  first: Vec<f64>, steps: Vec<(f64, f64)>, beat: Option<(f64, f64)>) -> PyResult<Bound<'py, PyAny>> {
        let passed = beat.is_some_and(|b| !self.may(b));
        if passed && !cfg!(feature = "audit_reach") {
            return Ok(false.into_pyobject(py)?.to_owned().into_any());
        }
        let p = &self.p;
        let (mut n, mut key, mut at) = (0u64, key, (load, ratio));
        let mut best: Option<(frame::Key, At)> = None;
        let mut seen: Vec<At> = vec![at];
        let mut back = false;
        let mut attempt = |m: f64, r: f64, at: &mut At| -> PyResult<bool> {
            let r = if conc { py_min(top, py_max(1.0, r)) } else { r };
            if back || seen.contains(&(m, r)) || !(m > 0.0) {
                return Ok(false);
            }
            seen.push((m, r));
            let x = Cand { target_ratio: r, beneficiate: Some(conc), ..self.x };
            match frame::price(py, p, &x, m)? {
                Err(_) => back = true,
                Ok(k) => {
                    n += 1;
                    let got = frame::selection_key(&k, p.on_profit);
                    match (k, frame::key_gt(got, key)) {
                        (Some(k), Some(true)) => {
                            (key, *at) = (got, (m, r));
                            best = Some((k, *at));
                            return Ok(true);
                        }
                        (_, None) => back = true,
                        _ => {}
                    }
                }
            }
            Ok(false)
        };
        for f in first {
            attempt(load * f, ratio, &mut at)?;
            if conc {
                attempt(load * f, ratio / f, &mut at)?;
            }
        }
        const WAYS: [(usize, usize); 6] = [(0, 1), (2, 1), (1, 0), (1, 2), (0, 2), (2, 0)];
        for (down, up) in steps {
            let by = [down, 1.0, up];
            for _move in 0..8 {
                let (m, r) = at;
                let mut hit = false;
                for (a, b) in &WAYS[..if conc { 6 } else { 2 }] {
                    hit |= attempt(m * by[*a], r * by[*b], &mut at)?;
                }
                if !hit {
                    break;
                }
            }
        }
        if back {
            return Ok(py.None().into_bound(py));
        }
        if let (true, Some(b)) = (passed, beat) {
            if frame::key_gt(key, b) != Some(false) {
                return Err(PyTypeError::new_err(format!("audit_reach: a load search was out of reach of {b:?} and has {key:?}")));
            }
            return Ok(false.into_pyobject(py)?.to_owned().into_any());
        }
        let best: Option<(Bound<'py, PyDict>, f64, f64)> = match best {
            Some((k, (m, r))) => Some((frame::key_dict(py, &k)?, m, r)),
            None => None,
        };
        Ok((n, key, best).into_pyobject(py)?.into_any())
    }
}
