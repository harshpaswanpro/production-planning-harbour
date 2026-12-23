"""harbour run: analyse the data and write the reports, charts and page. harbour next: print next week's production plan."""

import argparse
import logging
import sys
from pathlib import Path

import yaml

from . import source, study

log = logging.getLogger("harbour")


def settings(root: Path) -> dict:
    cfg = yaml.safe_load((root / "config.yml").read_text(encoding="utf-8"))
    rates = [*cfg["learn"], *cfg["react"]]
    if not cfg["learn"] or not cfg["react"] or min(rates) <= 0 or max(rates) > 1 or cfg["capacity"] <= 0 or not 4 <= cfg["first_week"] < cfg["test_week"] - 1:
        raise ValueError("config.yml: learn and react must be above 0 and at most 1, capacity above 0, first_week at least 4 and test_week at least 2 later")
    return cfg


def study_of(root: Path) -> tuple[dict, dict]:
    cfg = settings(root)
    return study.run(*source.load(root / cfg["data"]), cfg), cfg


def run(root: Path) -> dict:
    from . import charts, reports, site  # slow to load, and only needed here

    found, cfg = study_of(root)
    reports.write(root / "reports", found)
    charts.draw(found, root / "assets", cfg["first_week"])
    site.write_page(root / "docs" / "index.html", site.page_data(found, cfg))
    f, b = found["factory"]["late"], found["best"]["late"]
    log.info("later weeks, planner against factory: swing %.0f and %.0f t, stock %.2f and %.2f weeks", b["swing"], f["swing"], b["stock"], f["stock"])
    return found


def main() -> None:
    p = argparse.ArgumentParser(prog="harbour", description=__doc__)
    p.add_argument("--root", type=Path, default=Path.cwd(), help="folder with config.yml")
    p.add_argument("command", choices=["run", "next"])
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stderr)
    logging.getLogger("matplotlib").setLevel(logging.WARNING)
    try:
        if a.command == "run":
            run(a.root)
            return
        found, _ = study_of(a.root)
        print(f"{'product':14}{'forecast':>10}{'make':>10}")
        for r in found["next"]:
            print(f"{r['product']:14}{r['forecast']:10.1f}{r['make']:10.1f}")
    except (OSError, ValueError) as e:
        log.error("%s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
