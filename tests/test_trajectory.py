# -*- coding: utf-8 -*-
"""trajectory.py: its published comparison table, and that it stands alone."""
import inspect
import os
import re
import subprocess
import sys

import pytest

import spacemission.calc as calc
from spacemission import trajectory

# "Bennu   (a=1.126, e=0.204, i=6.0°)   4.64 km/s   ~5.1 km/s (published)"
ROW = re.compile(r"\(a=([\d.]+), e=([\d.]+), i=([\d.]+)°\) +([\d.]+) km/s +~?([\d.]+) km/s")


def test_the_table_in_the_docstring_is_what_it_computes():
    """Five bodies beside published figures: the estimator's column is its own,
    and it reads 1% to 14% low, as the comment above the constants says."""
    rows = ROW.findall(inspect.getdoc(trajectory.asteroid_transfer_dv_km_s))
    assert len(rows) == 5
    low = []
    for a, e, i, said, reference in rows:
        legs = trajectory.asteroid_transfer_dv_km_s(float(a), float(e), float(i))
        assert "%.2f" % legs["dv_out"] == said, (a, e, i)
        assert legs["rendezvous_apsis"] == "aphelion"
        low.append(1 - legs["dv_out"] / float(reference))
    assert (round(min(low), 2), round(max(low), 2)) == (0.01, 0.14)


@pytest.mark.parametrize("elements", [
    (None, 0.1, 5), (0.0, 0.1, 5), (-1.0, 0.1, 5), (1.2, 1.0, 5), (1.2, -0.1, 5),
    (1.2, 0.1, 181), (float("nan"), 0.1, 5), ("x", 0.1, 5)])
def test_an_orbit_it_cannot_use_has_no_transfer(elements):
    assert trajectory.asteroid_transfer_options_km_s(*elements) == []
    assert trajectory.asteroid_transfer_dv_km_s(*elements) is None


def test_the_rust_engine_is_handed_constants_that_exist():
    """`calc._native_dv_options` reads these by name, only when Rust is installed."""
    for name in calc._DV_CONSTS:
        assert isinstance(getattr(trajectory, name), float), name


def test_it_needs_nothing_but_python():
    """No catalog reader, no settings, no money: a formula, usable on its own."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(trajectory.__file__)))
    said = subprocess.run(
        [sys.executable, "-c", "import sys, spacemission.trajectory;"
         "print(sorted(m for m in sys.modules if m.split('.')[0] in"
         " ('numpy', 'pandas', 'spacevalue', 'spacecost') or m.startswith('spacemission.')))"],
        capture_output=True, text=True, cwd=root)
    assert said.stdout.strip() == "['spacemission.trajectory']", said.stderr
