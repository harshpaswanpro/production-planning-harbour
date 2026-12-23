import pytest
from conftest import WEEKS, make_files, write_files

from harbour import source


def test_load_counts_and_flags(folder):
    c, checks = source.load(folder)
    assert (checks["days"], checks["products"]) == (WEEKS * 7 + 3, 4)
    assert checks["never_issued"] == ["BBB001K24P"]
    weekly = source.rows(c, "weekly")
    assert len(weekly) == 4 * WEEKS, "the three days after the last full week must be left out"
    assert {r["orders"] for r in weekly if r["product"] == "AAA005L04P"} == {100.0}
    assert {r["product"]: r["plants"] for r in source.rows(c, "plants")}["AAA005L04P"] == [1, 2]


def broken(change):
    files = make_files()
    change(files)
    return files


@pytest.mark.parametrize("change, message", [
    (lambda f: f["made"][5].__setitem__(1, None), "1 blanks"),
    (lambda f: f["orders"][5].__setitem__(1, -1.0), "1 negative"),
    (lambda f: [f[k].pop(20) for k in ("orders", "made", "issued", "delivered")], "1 missing days"),
    (lambda f: f["issued"].pop(), "same days"),
    (lambda f: f["issued"].append(f["issued"][-1]), "twice"),
    (lambda f: f["issued"][0].__setitem__(1, "OTHER"), "same products"),
    (lambda f: f["made"][0].__setitem__(0, "Day"), "Date column"),
    (lambda f: f["made"].__delitem__(slice(1, None)), "no rows"),
])
def test_load_refuses_bad_files(tmp_path, change, message):
    with pytest.raises(ValueError, match=message):
        source.load(write_files(tmp_path / "data", broken(change)))


def test_load_names_missing_files(tmp_path):
    with pytest.raises(ValueError, match="orders.csv"):
        source.load(tmp_path)
