# -*- coding: utf-8 -*-
"""calc 1.51.0's two searches: rounds that narrow in on the best concentration
ratio, and every fleet size in the best rung's bracket.  No tables: the mission
is a made-up one whose cost over revenue is a curve of the ratio."""
import dataclasses
import math

import pytest

from spacemission import calc

PHASES = [("rich", 0.1, 100.0)]         # saturates at 1 / (0.1 x 0.9) = 11.1


def search(monkeypatch, cost, closes=lambda r: True, **settings):
    """(the best ratio, every ratio asked for in order) of one combo's search."""
    asked = []

    def candidate(*_args, target_ratio, beneficiate, **_kw):
        """One solve: refused, or a mission of that cost for $1 of revenue."""
        if beneficiate:
            asked.append(target_ratio)
        if not (beneficiate and closes(target_ratio)):
            return None
        c = cost(target_ratio)
        return dict(ratio=target_ratio, profit_usd=1.0 - c, total_cost_usd=c,
                    gross_value_usd=1.0)

    monkeypatch.setattr(calc, "_evaluate_combo_at_ratio", candidate)
    config = dataclasses.replace(calc.CONFIG, use_beneficiation=True, **settings)
    best = calc.evaluate_combo({}, {}, {}, 1.0, 1.0, 1.0, None, config, phases=PHASES)
    return best and best["ratio"], asked


def valley(at):
    """A cost with one least point, at a ratio of `at`."""
    return lambda r: 2.0 + math.log(r / at) ** 2


@pytest.mark.parametrize("at", [1.0, 1.3, 3.3, 6.0, 10.9, 14.0, 49.0])
def test_the_rounds_only_add_ratios_and_end_nearer_the_best(monkeypatch, at):
    before, old = search(monkeypatch, valley(at), concentration_narrowing_rounds=0)
    after, new = search(monkeypatch, valley(at))
    assert new[:len(old)] == old
    assert len(old) < len(new) <= len(old) + 8
    assert valley(at)(after) <= valley(at)(before)
    # four halvings of a gap that is at most half a step wide
    assert abs(math.log(after / at)) < 0.03


def test_each_added_ratio_is_the_middle_of_two_already_priced(monkeypatch):
    _best, old = search(monkeypatch, valley(3.3), concentration_narrowing_rounds=0)
    _best, new = search(monkeypatch, valley(3.3))
    for i in range(len(old), len(new)):
        middles = {math.sqrt(a * b) for a in new[:i] for b in new[:i] if a != b}
        assert new[i] in middles


def test_a_refused_ratio_is_a_neighbour_and_never_a_centre(monkeypatch):
    """Best just inside where missions stop closing: the rounds close in on it."""
    best, asked = search(monkeypatch, lambda r: 5.0 - r / 10.0, closes=lambda r: r < 4.0)
    assert 3.7 < best < 4.0
    assert min(r for r in asked if r > 4.0) < 4.4


def test_no_round_where_nothing_closes(monkeypatch):
    best, asked = search(monkeypatch, valley(3.3), closes=lambda r: False)
    _none, old = search(monkeypatch, valley(3.3), closes=lambda r: False,
                        concentration_narrowing_rounds=0)
    assert best is None and asked == old


@pytest.mark.parametrize("steps, cap", [(8, 64), (8, 7), (5, 200), (2, 30)])
def test_the_refinement_prices_the_whole_bracket(steps, cap):
    ladder = calc.fleet_search_ladder(1, cap, steps)
    for i, best in enumerate(ladder):
        low = ladder[i - 1] if i else best
        high = ladder[i + 1] if i + 1 < len(ladder) else best
        want = [f for f in range(low, high + 1) if f not in ladder]
        assert calc.fleet_refinement(best, ladder, 1, cap) == want
        assert set(calc.fleet_refinement(best, ladder, 1, cap, False)) <= set(want)


def test_the_old_refinement_is_still_there():
    ladder = calc.fleet_search_ladder(1, 64, 8)
    assert calc.fleet_refinement(6, ladder, 1, 64, False) == [4, 5, 7, 8]
    assert calc._fleet_refinement_cached(6, ladder, False) == [4, 5, 7, 8]
    assert calc._fleet_refinement_cached(6, ladder) != [4, 5, 7, 8]
