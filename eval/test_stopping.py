#!/usr/bin/env python3
"""Unit tests for loop.check_stopping / best_round. Run: python3 test_stopping.py"""
from loop import StoppingRules, best_round, check_stopping

R = StoppingRules(max_rounds=8, max_wall_s=6 * 3600, patience=3, min_gain_pp=2.0)


def hist(*rates, held=None):
    held = held or [None] * len(rates)
    return [
        {"round": i + 1, "pass_rate": r, "heldout_pass_rate": h}
        for i, (r, h) in enumerate(zip(rates, held))
    ]


def test_empty():
    assert check_stopping([], R, 0) is None


def test_max_rounds():
    assert "max_rounds" in check_stopping(hist(*[0.1 * i for i in range(8)]), R, 10)


def test_max_wall():
    assert "max_wall" in check_stopping(hist(0.5), R, 6 * 3600)


def test_no_improvement():
    # best 50% at round 2, then 3 stale rounds
    assert "no improvement" in check_stopping(hist(0.4, 0.5, 0.5, 0.51, 0.49), R, 10)


def test_small_gain_still_stale():
    # +1pp is not >2pp, counts as stale
    assert "no improvement" in check_stopping(hist(0.5, 0.51, 0.51, 0.51), R, 10)


def test_real_gain_resets():
    assert check_stopping(hist(0.4, 0.5, 0.5, 0.5, 0.6), R, 10) is None


def test_heldout_drop():
    assert "held-out" in check_stopping(
        hist(0.4, 0.5, held=[0.6, 0.5]), R, 10
    )


def test_heldout_stable_ok():
    assert check_stopping(hist(0.4, 0.5, held=[0.5, 0.5]), R, 10) is None


def test_best_is_not_last():
    b = best_round(hist(0.4, 0.7, 0.5))
    assert b["round"] == 2


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"ok {t.__name__}")
    print(f"{len(tests)}/{len(tests)} stopping-rule tests passed")
