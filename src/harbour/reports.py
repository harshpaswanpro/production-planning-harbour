"""Write the findings as JSON, CSV and an Excel workbook with live formulas."""

import csv
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


def tidy(x):
    if isinstance(x, float):
        return round(x, 4)
    if isinstance(x, dict):
        return {str(k): tidy(v) for k, v in x.items()}
    if isinstance(x, list | tuple):
        return [tidy(v) for v in x]
    return x.isoformat() if hasattr(x, "isoformat") else x


def table(book: Workbook, title: str, head: list[str], rows: list[list], formats: dict[int, str]):
    ws = book.create_sheet(title)
    for r in (head, *rows):
        ws.append(r)
    for cell in ws[1]:
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="2B1D3A")
    for i, name in enumerate(head, 1):
        letter = get_column_letter(i)
        ws.column_dimensions[letter].width = max(12, len(name) + 3)
        for cell in ws[letter][1:]:
            cell.number_format = formats.get(i, "General")
    ws.freeze_panes = "B2"
    return ws


def workbook(found: dict, out: Path) -> None:
    """The first sheet recalculates next week's plan when a yellow cell or a stock figure is changed."""
    book = Workbook()
    book.remove(book.active)
    groups, last = sorted(found["limit"]), len(found["next"]) + 1
    of = {p["product"]: p for p in found["products"]}
    rows = [[of[r["product"]]["label"], r["product"], of[r["product"]]["group"], r["forecast"], r["stock_gap"], f"=MAX(0,D{i}-$K$2*E{i})",
             f"=F{i}*MIN(1,VLOOKUP(C{i},$J$5:$K${4 + len(groups)},2,FALSE)/MAX(0.000001,SUMIF(C$2:C${last},C{i},F$2:F${last})))"] for i, r in enumerate(found["next"], 2)]
    ws = table(book, "Next week", ["Product", "Code", "Group", "Forecast (t)", "Stock above target (t)", "Wanted (t)", "Make (t)"], rows,
               {4: "#,##0.0", 5: "#,##0.0", 6: "#,##0.0", 7: "#,##0.0"})
    yellow = PatternFill("solid", fgColor="FFF2B3")
    ws["J1"], ws["J2"], ws["K2"], ws["J4"], ws["K4"] = "Settings", "Share of stock gap fixed in a week", found["best"]["react"], "Group", "Weekly limit (t)"
    for i, g in enumerate(groups, 5):
        ws[f"J{i}"], ws[f"K{i}"] = g, found["limit"][g]
        ws[f"K{i}"].fill, ws[f"K{i}"].number_format = yellow, "#,##0"
    ws["K2"].fill, ws.column_dimensions["J"].width, ws.column_dimensions["K"].width = yellow, 36, 18
    ws["J1"].font = ws["J4"].font = ws["K4"].font = Font(bold=True)
    table(book, "Products", ["Product", "Code", "Group", "Orders (t)", "Share of orders", "Average wait (days)", "Longest wait (days)", "Plants that can make it"],
          [[p["label"], p["product"], p["group"], p["orders"], p["share"], p["wait"], p["longest"], len(p["plants"])] for p in found["products"]],
          {4: "#,##0", 5: "0.0%", 6: "0.0"})
    table(book, "Settings tried", ["Learn", "React", "Opening stock, later weeks", "Average stock, later weeks", "Weekly swing, later weeks (t)"],
          [[t["learn"], t["react"], t["late"]["opening"], t["late"]["stock"], t["late"]["swing"]] for t in found["tries"]], {3: "0.00", 4: "0.00", 5: "#,##0"})
    book.save(out)


def write(out: Path, found: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    keep = {k: v for k, v in found.items() if k not in ("orders", "made", "planned")}
    (out / "summary.json").write_text(json.dumps(tidy(keep), indent=2) + "\n", encoding="utf-8", newline="\n")
    with (out / "next_week.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["product", "forecast_t", "stock_above_target_t", "make_t"])
        w.writerows([r["product"], *(round(r[k], 1) for k in ("forecast", "stock_gap", "make"))] for r in found["next"])
    workbook(found, out / "production_plan.xlsx")
