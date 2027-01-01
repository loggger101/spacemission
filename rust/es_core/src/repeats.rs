//! Which calculations a candidate need not make twice (spacemission 0.7.0).
//!
//! A solve is a pure function of its inputs, so two that never tell their
//! inputs apart are one.  Two inputs are searched whose every reader is one
//! comparison, and `saw` is called at each of them:
//!   * the engines' layout (`evaluator::FREE`, `ONE`, `TWO`), read only where
//!     `sizing::ep_units` picks one stage or two.  A free solve that picked one
//!     stage every time is the solve held to one, float for float;
//!   * the ratio asked for, read only as `min(load x ratio, the dig's limits)`.
//!     A solve where the limits won every time is the solve at any higher ratio, and
//!     so is each repair under it by itself: `frame::Kept` has the ones a search made.
//! `verify_rust.py` and the gate compare the answers with Python's, which makes
//! every one.
use std::cell::Cell;

pub(crate) const ONE_STAGE: u8 = 1;
pub(crate) const TWO_STAGES: u8 = 2;
pub(crate) const RATIO: u8 = 4;
pub(crate) const ALL: u8 = 7;

thread_local! {
    static SEEN: Cell<u8> = const { Cell::new(0) };
}

#[inline(always)]
pub(crate) fn saw(what: u8) {
    SEEN.with(|s| s.set(s.get() | what));
}

/// What has been seen since `forget` last cleared it.
#[inline(always)]
pub(crate) fn seen() -> u8 {
    SEEN.with(|s| s.get())
}

#[inline(always)]
pub(crate) fn forget(what: u8) {
    SEEN.with(|s| s.set(s.get() & !what));
}
