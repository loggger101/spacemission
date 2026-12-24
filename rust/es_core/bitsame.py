# -*- coding: utf-8 -*-
"""Bit-for-bit comparison of two results, shared by the gate scripts.

`verify_rust.py`, `shadow_rust.py` and `bench_rust.py` each compare a Python
answer with a Rust one; this is the one rule they all use.  Two results are
the same when any downstream reader would see the same thing: same type,
same keys in the same order, floats and numpy scalars equal as bit patterns
(so NaN equals NaN and -0.0 differs from 0.0), recursively through dicts and
their keys, lists, tuples, sets and arrays.  A type it has no rule for is never called equal unless
it is the same object or compares equal.
"""
import struct

import numpy as np


def bits(x):
    """A float's IEEE-754 bit pattern."""
    return struct.pack("<d", x)


def _member(x):
    """A stand-in for a set's member that is equal only where `same` says so."""
    if isinstance(x, (tuple, frozenset)):
        return type(x), type(x)(_member(v) for v in x)
    if isinstance(x, float):
        return type(x), bits(x)
    if isinstance(x, np.generic):
        return type(x), str(x.dtype), x.tobytes()
    return type(x), x


def _keys_differ(a, b):
    """Whether two dicts' keys are other values, or in another order."""
    return len(a) != len(b) or any(
        x != y if type(x) is type(y) is str else not same(x, y) for x, y in zip(a, b))


def diffs(a, b, path="result", out=None):
    """Every path at which `a` and `b` differ (an empty list: identical)."""
    out = [] if out is None else out
    if type(a) is not type(b):
        out.append("%s type %s vs %s" % (path, type(a).__name__, type(b).__name__))
    elif isinstance(a, float):
        if bits(a) != bits(b):
            out.append("%s %s vs %s" % (path, bits(a).hex(), bits(b).hex()))
    elif isinstance(a, np.generic):
        if a.dtype != b.dtype or a.tobytes() != b.tobytes():
            out.append("%s np %r vs %r" % (path, a, b))
    elif isinstance(a, np.ndarray):
        if a.dtype != b.dtype or a.shape != b.shape:
            out.append("%s array %s %s vs %s %s" % (path, a.dtype, a.shape, b.dtype, b.shape))
        elif a.dtype.hasobject:
            diffs(a.ravel().tolist(), b.ravel().tolist(), path, out)
        elif a.tobytes() != b.tobytes():
            out.append("%s array values differ" % path)
    elif isinstance(a, dict):
        if _keys_differ(a, b):
            out.append("%s keys differ" % path)
        else:
            for (k, x), y in zip(a.items(), b.values()):
                diffs(x, y, "%s.%s" % (path, k), out)
    elif isinstance(a, (list, tuple)):
        if len(a) != len(b):
            out.append("%s len %d vs %d" % (path, len(a), len(b)))
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                diffs(x, y, "%s[%d]" % (path, i), out)
    elif isinstance(a, (set, frozenset)):
        if {_member(x) for x in a} != {_member(x) for x in b}:
            out.append("%s members differ" % path)
    elif a is None or isinstance(a, (str, bool, int)):
        if a != b:
            out.append("%s %r vs %r" % (path, a, b))
    elif not (a is b or a == b):
        # anything else would need its own rule; refuse to call it equal
        out.append("%s unhandled %s" % (path, type(a).__name__))
    return out


def same(a, b):
    """True when `a` and `b` are identical bit for bit (see `diffs`)."""
    return not diffs(a, b)


def outcome(f, *a, **kw):
    """`("ok", result)`, or `("raised", type name, message)`: an exception is
    compared like a result, never swallowed."""
    try:
        return ("ok", f(*a, **kw))
    except Exception as exc:  # noqa: BLE001 - compared, not swallowed
        return ("raised", type(exc).__name__, str(exc))


if __name__ == "__main__":
    # self-check: the cases the rule exists for
    nan = float("nan")
    assert same(nan, nan) and not same(0.0, -0.0)
    assert not same(1, 1.0) and not same(True, 1)
    assert same({"a": (1.0, [nan])}, {"a": (1.0, [nan])})
    assert not same({"a": 1.0, "b": 2.0}, {"b": 2.0, "a": 1.0})
    assert not same((0.0,), (-0.0,)) and not same([1.0], [1.0, 2.0])
    assert same(np.float64(nan), np.float64(nan))
    assert not same(np.float64(0.0), np.float64(-0.0))
    # keys and set members are values too: 1 == 1.0 and 0.0 == -0.0 to Python
    assert not same({1: 5}, {1.0: 5}) and not same({0.0: 5}, {-0.0: 5})
    assert not same({"a": 5}, {np.str_("a"): 5})
    assert same({nan: 5}, {float("nan"): 5}) and same({(1, "a"): 5}, {(1, "a"): 5})
    assert not same({1}, {1.0}) and not same({(0.0,)}, {(-0.0,)})
    assert not same(frozenset([1]), frozenset([True])) and not same({1}, {1, 2})
    assert same({1, "a", (2.0, nan)}, {(2.0, float("nan")), "a", 1})
    zero = np.array([0.0, nan])
    assert same(zero, zero.copy()) and not same(zero, np.array([-0.0, nan]))
    assert not same(zero, zero.astype("f4")) and not same(zero, zero.reshape(2, 1))
    assert not same(np.array([1, "a"], object), np.array([1.0, "a"], object))
    assert same(np.array([1, "a"], object), np.array([1, "a"], object))
    assert not same(np.datetime64(1, "D"), np.datetime64(1, "s"))
    assert outcome(int, "x")[0] == "raised" and outcome(int, "3") == ("ok", 3)
    print("bitsame self-check OK")
