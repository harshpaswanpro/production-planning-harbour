"""A small made-up factory in the same format as the real files, with known answers planted in it."""

import csv
from datetime import date, timedelta

import pytest

FIRST, WEEKS = date(2023, 1, 1), 14  # a Sunday
CFG = {"data": "data", "least_tonnes": 50, "first_week": 4, "test_week": 9, "learn": [0.2, 0.5], "react": [0.5, 1.0], "capacity": 1.0, "tanks": 4}
GROUP = {"AAA005L04P": "A", "AAA500M24P": "A", "BBB001K24P": "B", "TINY01L12P": "B"}
PLANTS = {"AAA005L04P": [1, 2], "AAA500M24P": [2], "BBB001K24P": [3], "TINY01L12P": [3]}
DELAY = {"AAA005L04P": 2, "AAA500M24P": 2, "BBB001K24P": 10, "TINY01L12P": 0}


def make_files():
    """Every product is ordered on Mondays. A is delivered 2 days later and B 10 days later. The factory makes big and small batches in turn."""
    days, names = WEEKS * 7 + 3, list(GROUP)
    size = {"AAA005L04P": 100.0, "AAA500M24P": 40.0, "BBB001K24P": 10.0, "TINY01L12P": 0.1}
    out = {k: [[0.0] * len(names) for _ in range(days)] for k in ("orders", "made", "issued", "delivered")}
    for i, p in enumerate(names):
        for w in range(WEEKS):
            out["orders"][7 * w + 1][i] = size[p]
            out["made"][7 * w][i] = size[p] * (1.5 if w % 2 == 0 else 0.5)
            if p != "BBB001K24P":
                out["issued"][7 * w][i] = size[p]
            if 7 * w + 1 + DELAY[p] < days:
                out["delivered"][7 * w + 1 + DELAY[p]][i] = size[p]
    return {k: [["Date", *names], *([str(FIRST + timedelta(days=d)), *v] for d, v in enumerate(x))] for k, x in out.items()}


def write_files(folder, files):
    folder.mkdir(parents=True, exist_ok=True)
    extra = {"plants": [["Node", "Plant", "Storage Location"], *([p, x, 10 * x] for p, v in PLANTS.items() for x in v)],
             "groups": [["Node", "Group", "Sub-Group"], *([p, g, g] for p, g in GROUP.items())]}
    for name, rows in {**extra, **files}.items():
        with (folder / f"{name}.csv").open("w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(rows)
    return folder


@pytest.fixture(scope="session")
def folder(tmp_path_factory):
    return write_files(tmp_path_factory.mktemp("factory") / "data", make_files())
