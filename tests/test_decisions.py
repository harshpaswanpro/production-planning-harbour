import pytest

from harbour import planner, waits
from harbour.study import label


def test_forecast_follows_orders():
    assert planner.forecast([10, 20], 0.5) == 15
    assert planner.forecast([10, 10, 10, 10, 30], 0.5) == 20
    with pytest.raises(ValueError):
        planner.forecast([], 0.5)


def test_opening_and_average_stock():
    assert planner.opening([5, 5, 20], [10, 10, 10]) == 10
    assert planner.average([5, 5, 20], [10, 10, 10]) == pytest.approx((5 + 0 + 10) / 3)
    assert planner.opening([10, 10], [5, 5]) == 0


def test_a_group_over_its_limit_is_cut_by_the_same_share():
    got = planner.week({"a": 60, "b": 40, "c": 5, "d": 0}, {"a": "A", "b": "A", "c": "B", "d": "D"}, {"A": 50, "B": 50, "D": 0})
    assert got == {"a": 30, "b": 20, "c": 5, "d": 0}


def test_limits_use_the_best_week_of_a_group():
    assert planner.limits({"a": [1, 5], "b": [6, 1], "c": [3, 2]}, {"a": "A", "b": "A", "c": "C"}, 1.0) == {"A": 7, "C": 3}


def test_plan_cannot_see_the_week_it_is_planning():
    base, group, limit = {"a": [10.0] * 8}, {"a": "A"}, {"A": 1000}
    other = {"a": [10.0] * 7 + [99.0]}
    assert planner.plan(base, group, limit, 0.3, 0.5, 4) == planner.plan(other, group, limit, 0.3, 0.5, 4)


def test_plan_puts_back_what_a_busy_week_took():
    made = planner.plan({"a": [10.0, 10, 10, 10, 30, 10, 10]}, {"a": "A"}, {"A": 1000}, 1e-9, 0.5, 4)["a"]
    assert made == pytest.approx([10, 20, 15], abs=1e-6)


def test_measure_and_choice():
    m = planner.measure({"a": [10, 20]}, {"a": [15, 15]})
    assert m["opening"] == pytest.approx(1 / 3) and m["swing"] == 10 and m["busiest"] == 20
    with pytest.raises(ValueError):
        planner.measure({"a": [1, 2]}, {"a": [0, 0]})
    tries = [{"n": n, "early": {"opening": o, "swing": s}} for n, o, s in (("calm", 0.9, 1), ("good", 0.5, 5), ("wild", 0.4, 9))]
    assert planner.choose(tries, {"opening": 0.6})["n"] == "good"
    assert planner.choose(tries, {"opening": 0.1})["n"] == "wild"


def test_waits_serve_the_oldest_order_first():
    got = waits.match([10, 10, 0, 0], [5, 0, 15, 0])
    assert got["matched"] == 20 and got["longest"] == 2
    assert got["wait"] == pytest.approx((5 * 0 + 5 * 2 + 10 * 1) / 20)


def test_waits_keep_earlier_and_open_orders_apart():
    got = waits.match([0, 10], [7, 4])
    assert (got["before"], got["matched"], got["open"]) == (7, 4, 6)
    assert waits.match([0, 5], [0, 0])["wait"] is None


@pytest.mark.parametrize("code, name", [
    ("SOS005L04P", "SOS 5L x4"), ("SOS500M24P", "SOS 500ml x24"), ("ATN01K24P", "ATN 1kg x24"), ("POPF01L12P", "POPF 1L x12"),
    ("MASR025K", "MASR 25kg"), ("AT5X5K", "AT 5x5kg"), ("POP001L12P.1", "POP 1L x12 (second)"), ("ODD", "ODD"),
])
def test_labels(code, name):
    assert label(code) == name
