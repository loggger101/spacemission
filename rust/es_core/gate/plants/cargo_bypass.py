"""PLANT for the shadow's cargo gate: es_core's own cargo functions replaced by
cargo.py's Python.  Rust mode then compares the Python with itself, and
nothing reaches the Rust, so shadow_rust.py must refuse to call it a pass.

    python cargo_bypass.py OUT_DIR ROWS [stage4 flags...]     must exit 1
"""
import os
import runpy
import sys

RUST = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path[:0] = [RUST, os.path.dirname(os.path.dirname(RUST))]
import es_core  # noqa: E402
from spacemission import cargo  # noqa: E402

for name in ("optimal_payload_mix", "_hold_refining", "_capped_sale_value"):
    setattr(es_core, name, getattr(cargo, name))
sys.argv[0] = os.path.join(RUST, "shadow_rust.py")
runpy.run_path(sys.argv[0], run_name="__main__")
