"""The weekly production rule, and a fair way to compare any two plans.

Each week, for each product:   make = forecast + react x (stock gap)
The forecast is a running average of past orders. If a product group asks for more than its weekly limit, every product in it is cut by the same share.
"""

from statistics import fmean


def forecast(past: list[float], learn: float) -> float:
    if not past:
        raise ValueError("a forecast needs at least one past week")
    level = fmean(past[:4])
    for x in past[4:]:
        level += learn * (x - level)
    return level


def limits(made: dict[str, list[float]], group: dict[str, str], share: float) -> dict[str, float]:
    """Capacity is not in the data. The best week a group ever had is used as its proven limit."""
    out = {}
    for g in set(group.values()):
        weeks = zip(*(made[p] for p in made if group[p] == g), strict=True)
        out[g] = share * max(sum(w) for w in weeks)
    return out


def week(want: dict[str, float], group: dict[str, str], limit: dict[str, float]) -> dict[str, float]:
    total = {}
    for p, x in want.items():
        total[group[p]] = total.get(group[p], 0) + x
    return {p: x * min(1, limit[group[p]] / total[group[p]]) if total[group[p]] else 0.0 for p, x in want.items()}


def plan(orders: dict[str, list[float]], group: dict[str, str], limit: dict[str, float], learn: float, react: float, start: int) -> dict[str, list[float]]:
    """Each week uses only the orders of earlier weeks. Stock is counted from the level held when planning starts."""
    weeks = len(next(iter(orders.values())))
    stock, made = dict.fromkeys(orders, 0.0), {p: [] for p in orders}
    for w in range(start, weeks):
        got = week({p: max(0.0, forecast(x[:w], learn) - react * stock[p]) for p, x in orders.items()}, group, limit)
        for p, q in got.items():
            made[p].append(q)
            stock[p] += q - orders[p][w]
    return made


def opening(made: list[float], orders: list[float]) -> float:
    """The smallest stock at the start that lets every week's orders be met."""
    level = low = 0.0
    for q, x in zip(made, orders, strict=True):
        level += q - x
        low = min(low, level)
    return -low


def average(made: list[float], orders: list[float]) -> float:
    level, seen = opening(made, orders), []
    for q, x in zip(made, orders, strict=True):
        level += q - x
        seen.append(level)
    return fmean(seen)


def measure(made: dict[str, list[float]], orders: dict[str, list[float]]) -> dict[str, float]:
    """Give each plan just enough opening stock to never run short, then compare. Stock is in weeks of orders, swing in tonnes."""
    total = [sum(w) for w in zip(*made.values(), strict=True)]
    demand = sum(map(sum, orders.values())) / len(total)
    if not demand:
        raise ValueError("there are no orders to compare plans on")
    return {
        "opening": sum(opening(made[p], orders[p]) for p in orders) / demand,
        "stock": sum(average(made[p], orders[p]) for p in orders) / demand,
        "swing": fmean(abs(b - a) for a, b in zip(total, total[1:], strict=False)),
        "busiest": max(total), "made": sum(total),
    }


def cut(x: dict[str, list[float]], a: int, b: int | None = None) -> dict[str, list[float]]:
    return {p: v[a:b] for p, v in x.items()}


def choose(tries: list[dict], factory: dict[str, float]) -> dict:
    """The calmest setting that needs no more opening stock than the factory did. If none qualifies, the one needing least."""
    safe = [t for t in tries if t["early"]["opening"] <= factory["opening"] + 1e-12]
    return min(safe, key=lambda t: t["early"]["swing"]) if safe else min(tries, key=lambda t: t["early"]["opening"])
