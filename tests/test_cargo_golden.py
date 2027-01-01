# -*- coding: utf-8 -*-
"""What a hold is worth, held to the last bit on calls a real run made.

`spacemission/cargo.py` decides what an asteroid's hold is worth, and every
release is argued from bit-identical output.  So a change there that moves one
float is a change to the results, whether or not anything looks different.  The
fixture is a seeded sample of real calls from calc into the cargo code,
recorded inside economicspace's Stage 4 (calc 1.32.0) over
thirteen small cells that between them reach every market model, the phase
walk and the four-fraction walk, the detailed and plain phases, the flown and
the deducted refinery, and the surplus wall.  Each call keeps its arguments
before and after (the knapsack spends the `caps` dict it is given) and its
result, every float as `repr`, so the replay compares the last bit.

A failure means a number the model computes moved.  That may be right, but
it is a calc release, not a tidy-up: say so in CHANGELOG.md, and re-record the
fixture only together with that release, never to make this test pass.  The
recorder is `checks/cargo_golden.py`
(`record DIR --fixtures FILE`), run on a clean tree at the release that
changed the numbers; the directory name says which calc it was.
"""

import ast
import gzip
import json
import math
import os
import sys

import pytest

from checks import cargo_codec, cargo_golden
from spacemission import cargo

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.join(HERE, "data", "cargo-calc-1.32.0", "calls.json.gz")

with gzip.open(FIXTURE, "rt", encoding="utf-8") as _f:
    BODY = json.load(_f)
_DECODER = cargo_codec.Decoder(BODY["blobs"])

# Where the fixture was recorded: economicspace's measuring host.  A fixture
# that does not say is this one, recorded before the recorder wrote it down.
RECORDED_ON = BODY.get("host", "win32")

# The functions whose result goes through the C library's `pow`, which is not
# correctly rounded and is not the same C library on every host: macOS rounds
# two of the elasticity multiplier's recorded calls one ulp away from Windows,
# and Linux matches Windows exactly.  economicspace does not promise
# bit-identity across hosts either (its `platform_check.py` says whether two
# hosts' hashes are comparable).  So on the recording host every call is held
# to the bit, and on another host these, and only these, to one ulp.
LIBM_ROUTED = ("saturation_price_multiplier",)


def _within_one_ulp(got, want):
    """Both encode one float, and they are at most one ulp apart."""
    if not (got and want and got[0] == "f" and want[0] == "f"):
        return False
    a, b = float(got[1]), float(want[1])
    return abs(a - b) <= math.ulp(b)


def _text(dtype):
    """A column type's name.  A text column is `str` from pandas 3, where this was
    recorded, and `object` before it, with the same values in it."""
    return "object" if dtype == "str" else dtype


def _expand(e, blobs):
    """An encoding with every blob reference replaced by the blob."""
    if isinstance(e, list):
        if len(e) == 2 and e[0] == "ref":
            return _expand(blobs[e[1]], blobs)
        if e and e[0] == "R":
            e = ["R", _text(e[1]), *e[2:]]
        elif e and e[0] == "D":
            e = ["D", [[name, _text(dtype), cells] for name, dtype, cells in e[1]], *e[2:]]
        return [_expand(v, blobs) for v in e]
    return e


def _calls(fn):
    return [c for c in BODY["calls"] if c["fn"] == fn]


@pytest.mark.parametrize("fn", BODY["boundary"])
def test_every_recorded_call_gives_the_same_bits(fn):
    calls = _calls(fn)
    enc = cargo_codec.Encoder()
    one_ulp = fn in LIBM_ROUTED and sys.platform != RECORDED_ON
    differ, ulp = [], 0
    for c in calls:
        args = _DECODER.dec(c["args"])
        kwargs = _DECODER.dec(c["kwargs"])
        result = getattr(cargo, fn)(*args, **kwargs)
        if fn == "_hold_refining":
            # two answers more since calc 1.52.0, and of rock nobody takes apart
            # they are the hold itself and nothing
            assert result[2:] == (args[2], 0.0)
            result = result[:2]
        got = [enc.enc(result), enc.enc(list(args)), enc.enc(dict(kwargs))]
        want = [c["result"], c["args_after"], c["kwargs_after"]]
        got, want = _expand(got, enc.blobs), _expand(want, BODY["blobs"])
        if got == want:
            continue
        if one_ulp and got[1:] == want[1:] and _within_one_ulp(got[0], want[0]):
            ulp += 1
            continue
        differ.append(c["variant"])
    assert not differ, "%d of %d recorded %s calls changed (cells: %s)" % (
        len(differ), len(calls), fn, ", ".join(sorted(set(differ))))
    # Never all of them: a host whose every pow differs is not this one.
    assert ulp < max(1, len(calls) // 4), (fn, ulp, len(calls))


def test_the_relaxed_functions_are_recorded_ones():
    """A name in LIBM_ROUTED that nothing records relaxes nothing, and rots."""
    assert set(LIBM_ROUTED) <= set(BODY["boundary"])


def test_every_boundary_function_was_recorded():
    """A function with no recorded call is a function this test cannot see."""
    assert all(_calls(fn) for fn in BODY["boundary"])


def test_the_boundary_is_what_the_model_calls():
    """The functions recorded, those the recorder wraps, those the model imports,
    and that it wraps them in every module that does."""
    package = os.path.join(os.path.dirname(HERE), "spacemission")
    imported = {}
    for name in sorted(os.listdir(package)):
        if not name.endswith(".py"):
            continue
        with open(os.path.join(package, name), encoding="utf-8") as f:
            for node in ast.walk(ast.parse(f.read())):
                if isinstance(node, ast.ImportFrom) and node.module in ("spacemission.cargo", "cargo"):
                    imported.setdefault(name[:-3], []).extend(a.name for a in node.names)
    calls = {module: [n for n in names if callable(getattr(cargo, n))]
             for module, names in imported.items()}
    assert sorted(m for m, names in calls.items() if names) == sorted(cargo_golden.CALLERS)
    assert sorted(BODY["boundary"]) == sorted(cargo_golden.BOUNDARY)
    assert sorted(set(sum(calls.values(), []))) == sorted(
        cargo_golden.BOUNDARY + cargo_golden.NOT_RECORDED)
