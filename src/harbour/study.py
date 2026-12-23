"""Put the pieces together: forecasts, plans, waiting times and plants."""

import re
from statistics import fmean

from . import planner, source, waits

UNIT = {"L": "L", "M": "ml", "K": "kg", "G": "g"}


def label(product: str) -> str:
    """SOS005L04P becomes SOS 5L x4. Reading the code this way is my guess: the source hides the product names."""
    name = source.code(product)
    if m := re.fullmatch(r"([A-Z]+?)0*(\d+)([LMKG])(\d+)P", name):
        name = f"{m[1]} {m[2]}{UNIT[m[3]]} x{int(m[4])}"
    elif m := re.fullmatch(r"([A-Z]+?)0*(\d+)(X\d+)?K", name):
        name = f"{m[1]} {m[2]}{(m[3] or '').lower()}kg"
    return name + (" (second)" if product.endswith(".1") else "")


def misses(orders: dict[str, list[float]], guess, start: int) -> float:
    off = sum(abs(x[w] - guess(x[:w])) for x in orders.values() for w in range(start, len(x)))
    return off / sum(sum(x[start:]) for x in orders.values())


def run(c, checks: dict, cfg: dict) -> dict:
    totals = [t for t in source.rows(c, "totals") if t["orders"] >= cfg["least_tonnes"]]
    if not totals:
        raise ValueError("no product has enough orders to plan")
    names = [t["product"] for t in totals]
    orders, made = {p: [] for p in names}, {p: [] for p in names}
    for r in source.rows(c, "weekly"):
        if r["product"] in orders:
            orders[r["product"]].append(r["orders"])
            made[r["product"]].append(r["made"])
    weeks, a, b = len(orders[names[0]]), cfg["first_week"], cfg["test_week"]
    if weeks < b + 2:
        raise ValueError(f"planning needs at least {b + 2} full weeks, the data has {weeks}")
    group = {p: checks["group"][source.code(p)] for p in names}
    limit = planner.limits(made, group, cfg["capacity"])

    def score(m: dict) -> dict:
        """m starts at week a."""
        return {"early": planner.measure(planner.cut(m, 0, b - a), planner.cut(orders, a, b)), "late": planner.measure(planner.cut(m, b - a), planner.cut(orders, b)),
                "all": planner.measure(m, planner.cut(orders, a))}

    factory = score(planner.cut(made, a))
    tries = [{"learn": x, "react": y, **score(planner.plan(orders, group, limit, x, y, a))} for x in cfg["learn"] for y in cfg["react"]]
    best = planner.choose(tries, factory["early"])
    planned = planner.plan(orders, group, limit, best["learn"], best["react"], a)

    daily = {p: ([], []) for p in names}
    for r in source.rows(c, "daily"):
        if r["product"] in daily:
            daily[r["product"]][0].append(r["orders"])
            daily[r["product"]][1].append(r["delivered"])
    where = {r["product"]: r["plants"] for r in source.rows(c, "plants")}
    everything = sum(t["orders"] for t in source.rows(c, "totals"))
    products = [{"product": p, "label": label(p), "group": group[p], "orders": t["orders"], "share": t["orders"] / everything, "plants": where.get(source.code(p), []),
                 **waits.match(*daily[p]), "need_factory": planner.opening(made[p][a:], orders[p][a:]), "need_plan": planner.opening(planned[p], orders[p][a:]),
                 "week": fmean(orders[p][a:])} for p, t in zip(names, totals, strict=True)]
    gap = {p: sum(q - x for q, x in zip(planned[p], orders[p][a:], strict=True)) for p in names}
    ahead = {p: planner.forecast(orders[p], best["learn"]) for p in names}
    make = planner.week({p: max(0.0, ahead[p] - best["react"] * gap[p]) for p in names}, group, limit)
    swing = [sum(x[w] for x in orders.values()) for w in range(a, weeks)]
    return {
        "checks": {k: v for k, v in checks.items() if k != "group"}, "weeks": weeks, "products": products, "orders": orders, "made": made, "planned": planned, "limit": limit,
        "factory": factory, "tries": tries, "best": best, "orders_swing": fmean(abs(y - x) for x, y in zip(swing, swing[1:], strict=False)),
        "forecast": {"last week": misses(orders, lambda x: x[-1], a), "average of last 4 weeks": misses(orders, lambda x: fmean(x[-4:]), a),
                     **{f"running average, {v}": misses(orders, lambda x, v=v: planner.forecast(x, v), a) for v in cfg["learn"]}},
        "weekdays": source.rows(c, "weekdays"), "next": [{"product": p, "forecast": ahead[p], "stock_gap": gap[p], "make": make[p]} for p in names],
    }
