"""How long orders wait. Deliveries are matched to the oldest open order first."""

from collections import deque


def match(orders: list[float], delivered: list[float]) -> dict[str, float]:
    """Tonnes delivered before any matching order are counted apart, because they must answer orders from before the data starts."""
    line, days, done, early, old = deque(), 0.0, 0.0, 0.0, 0
    for d, (x, y) in enumerate(zip(orders, delivered, strict=True)):
        if x > 0:
            line.append([d, x])
        while y > 1e-9 and line:
            take = min(y, line[0][1])
            days, done, y = days + take * (d - line[0][0]), done + take, y - take
            old = max(old, d - line[0][0])
            line[0][1] -= take
            if line[0][1] < 1e-9:
                line.popleft()
        early += max(y, 0.0) if y > 1e-9 else 0.0
    return {"wait": days / done if done else None, "longest": old, "matched": done, "before": early, "open": sum(x for _, x in line)}
