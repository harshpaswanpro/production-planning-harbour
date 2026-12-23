import csv
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from conftest import CFG, WEEKS, make_files, write_files
from openpyxl import load_workbook

from harbour import site
from harbour.__main__ import run, settings

ROOT = Path(__file__).parents[1]


def project(root, files=None, **change):
    root.mkdir(parents=True, exist_ok=True)
    (root / "config.yml").write_text(yaml.safe_dump({**CFG, **change}), encoding="utf-8")
    if files:
        write_files(root / "data", files)
    return root


@pytest.fixture(scope="module")
def done(tmp_path_factory):
    root = project(tmp_path_factory.mktemp("project"), make_files())
    return root, run(root)


def test_run_finds_the_planted_answers(done):
    _, found = done
    of = {p["product"]: p for p in found["products"]}
    assert "TINY01L12P" not in of and len(of) == 3
    assert of["AAA005L04P"]["wait"] == pytest.approx(2) and of["BBB001K24P"]["wait"] == pytest.approx(10)
    assert found["factory"]["all"]["swing"] == pytest.approx(150), "batches of 225 and 75 tonnes in turn"
    assert found["best"]["all"]["swing"] == pytest.approx(0), "orders never change, so a planner has no reason to"
    assert found["limit"] == {"A": 210, "B": 15}
    assert {r["product"]: r["make"] for r in found["next"]} == pytest.approx({"AAA005L04P": 100, "AAA500M24P": 40, "BBB001K24P": 10})


def test_run_writes_everything(done):
    root, _ = done
    for name in ("reports/summary.json", "reports/next_week.csv", "reports/production_plan.xlsx", "docs/index.html",
                 "assets/weeks.png", "assets/trade_off.png", "assets/waits.png"):
        assert (root / name).stat().st_size > 60, name
    assert json.loads((root / "reports/summary.json").read_text(encoding="utf-8"))["weeks"] == WEEKS
    with (root / "reports/next_week.csv").open(encoding="utf-8", newline="") as f:
        assert [float(r["make_t"]) for r in csv.DictReader(f)] == [100, 40, 10]


def test_workbook_uses_live_formulas(done):
    book = load_workbook(done[0] / "reports/production_plan.xlsx")
    assert book.sheetnames == ["Next week", "Products", "Settings tried"]
    ws = book["Next week"]
    assert ws["F2"].value == "=MAX(0,D2-$K$2*E2)" and "$J$5:$K$6" in ws["G2"].value and "F$2:F$4" in ws["G2"].value
    assert [ws["J5"].value, ws["K5"].value, ws["J6"].value, ws["K6"].value] == ["A", 210, "B", 15]


def test_page_holds_the_same_numbers(done):
    root, found = done
    html = (root / "docs/index.html").read_text(encoding="utf-8")
    data = json.loads(re.search(r"^const D=(.*);$", html, re.M).group(1))
    assert data["tanks"] == 3 and data["start"] == CFG["first_week"] and data["best"]["learn"] == found["best"]["learn"]
    assert all(p["o"] == pytest.approx(found["orders"][p["product"]]) for p in data["products"])
    assert not re.search(r"<(script|link|img)[^>]+(src|href)=", html), "the page must not load anything from elsewhere"


def test_page_data_cannot_end_the_script(tmp_path):
    site.write_page(tmp_path / "i.html", {"x": "</script><b>"})
    assert "</script><b>" not in (tmp_path / "i.html").read_text(encoding="utf-8")


@pytest.mark.parametrize("bad", [{"learn": []}, {"react": [0]}, {"react": [1.5]}, {"capacity": 0}, {"first_week": 3}, {"test_week": 5}])
def test_settings_refuse_nonsense(tmp_path, bad):
    with pytest.raises(ValueError, match="config.yml"):
        settings(project(tmp_path, **bad))


@pytest.mark.parametrize("change, message", [({"test_week": 13}, "full weeks"), ({"least_tonnes": 1e9}, "no product")])
def test_run_explains_what_it_cannot_do(tmp_path, change, message):
    with pytest.raises(ValueError, match=message):
        run(project(tmp_path, make_files(), **change))


def test_next_command(done, tmp_path):
    def call(root):
        env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}
        return subprocess.run([sys.executable, "-m", "harbour", "--root", str(root), "next"], capture_output=True, text=True, encoding="utf-8", env=env)

    good, empty = call(done[0]), call(project(tmp_path / "empty"))
    assert good.returncode == 0 and re.search(r"AAA005L04P +100.0 +100.0", good.stdout)
    assert empty.returncode == 1 and "orders.csv" in empty.stderr and "Traceback" not in empty.stderr


def test_the_real_files_give_the_published_result():
    """The data is in the repository, so the numbers in the README can be checked."""
    from harbour.__main__ import study_of

    found, _ = study_of(ROOT)
    late, factory = found["best"]["late"], found["factory"]["late"]
    assert (found["best"]["learn"], found["best"]["react"]) == (0.3, 0.75)
    assert [round(x) for x in (late["swing"], factory["swing"])] == [989, 1178]
    assert [round(x, 2) for x in (late["opening"], factory["opening"], late["stock"], factory["stock"])] == [1.03, 1.39, 0.75, 0.62]
