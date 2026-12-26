# Changelog of es_core

The releases of the Rust engine, each under a tag `engine-X.Y.Z` with one file for
each kind of computer and their `SHA256SUMS`. The model that uses it has
[its own](../../CHANGELOG.md), and names the engine it wants by version and by the
fingerprint of its source (`spacemission.ES_CORE_VERSION`, `ES_CORE_SOURCE`).

An engine never moves a number on its own: it gives the bits calc.py's Python gives,
and `gate/` holds it to them. So an entry here says what the Rust does, and the
measurement of a changed model is in the model's changelog.

## 1.0.0 - 2026-12-26

The first release of its own, for spacemission 0.5.0.

- `es_core.SOURCE`, the fingerprint of the source it was built from (`build.rs`).
- Nothing else differs from the engine in spacemission 0.2.0 to 0.4.1, whose
  `src/` was the same in all four.

The history before that is the model's: spacemission's changelog, and economicspace's
[versions.md](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md)
from master v1.77.0 on.
