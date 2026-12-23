"""Write docs/index.html: one self-contained page, a harbour where each glass tank holds the stock of one product."""

import json
from pathlib import Path

from .reports import tidy
from .source import SQL


def page_data(found: dict, cfg: dict) -> dict:
    keep = ("product", "label", "group", "orders", "share", "plants", "wait", "longest")
    return tidy({
        "products": [{**{k: p[k] for k in keep}, "o": found["orders"][p["product"]], "m": found["made"][p["product"]]} for p in found["products"]],
        "limit": found["limit"], "start": cfg["first_week"], "test": cfg["test_week"], "weeks": found["weeks"], "tanks": min(cfg["tanks"], len(found["products"])),
        "first_day": found["checks"]["first_day"], "best": {k: found["best"][k] for k in ("learn", "react")},
        "factory": found["factory"], "planner": {k: found["best"][k] for k in ("early", "late", "all")},
        "tries": [{"learn": t["learn"], "react": t["react"], "stock": t["late"]["stock"], "swing": t["late"]["swing"], "opening": t["late"]["opening"]} for t in found["tries"]],
        "sql": {k: SQL[k] for k in ("weekly", "daily", "plants")},
    })


def write_page(out: Path, data: dict) -> None:
    template = Path(__file__).with_name("site.html").read_text(encoding="utf-8")
    if template.count("/*DATA*/null") != 1:
        raise ValueError("the page template has no single data slot")
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(template.replace("/*DATA*/null", text), encoding="utf-8", newline="\n")
