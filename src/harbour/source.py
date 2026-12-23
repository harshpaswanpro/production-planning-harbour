"""Read the six CSV files, check them and put them in one table. The reporting is SQL, in queries.sql."""

import logging
import re
from pathlib import Path

import duckdb

log = logging.getLogger("harbour")
KINDS = ("orders", "made", "issued", "delivered")


def queries() -> dict[str, str]:
    text = Path(__file__).with_name("queries.sql").read_text(encoding="utf-8")
    parts = re.split(r"^-- name: (\w+)\n", text, flags=re.M)[1:]
    return {name: sql.strip() for name, sql in zip(parts[::2], parts[1::2], strict=True)}


SQL = queries()


def rows(c: duckdb.DuckDBPyConnection, name: str) -> list[dict]:
    got = c.execute(SQL[name])
    names = [x[0] for x in got.description]
    return [dict(zip(names, r, strict=True)) for r in got.fetchall()]


def code(product: str) -> str:
    """Two products share one code in the source, so the second carries ".1". Plants and groups are listed under the plain code."""
    return product.removesuffix(".1")


def load(folder: Path) -> tuple[duckdb.DuckDBPyConnection, dict]:
    if missing := [f"{n}.csv" for n in (*KINDS, "plants", "groups") if not (folder / f"{n}.csv").exists()]:
        raise ValueError(f"{folder} has no {', '.join(missing)}")
    c = duckdb.connect()
    c.execute("create table moves (kind varchar, day date, product varchar, tonnes double)")
    first = None
    for kind in KINDS:
        t = c.read_csv(str(folder / f"{kind}.csv"), header=True)
        if not len(t):
            raise ValueError(f"{kind}.csv has no rows")
        if t.columns[0] != "Date":
            raise ValueError(f"{kind}.csv must start with a Date column")
        if first is not None and set(t.columns) != first:
            raise ValueError(f"{kind}.csv does not list the same products as {KINDS[0]}.csv")
        first = set(t.columns)
        c.execute("insert into moves select ?, Date::date, product, tonnes from t unpivot include nulls (tonnes for product in (* exclude Date))", [kind])
    if c.execute("select count(*) from (select 1 from moves group by kind, day, product having count(*) > 1)").fetchone()[0]:
        raise ValueError("a day appears twice in one of the files")
    if len({r[0] for r in c.execute("select count(distinct day) from moves group by kind").fetchall()}) > 1:
        raise ValueError("the files do not cover the same days")
    checks = rows(c, "checks")[0]
    if checks["blanks"] or checks["negatives"] or checks["missing_days"]:
        raise ValueError(f"the data has {checks['blanks']} blanks, {checks['negatives']} negative values and {checks['missing_days']} missing days")
    links, groups = (c.read_csv(str(folder / f"{n}.csv"), header=True) for n in ("plants", "groups"))
    c.execute('create table links as select distinct Node as product, Plant as plant, "Storage Location" as store from links')
    checks["group"] = dict(c.execute('select Node, "Group" from groups').fetchall())
    checks["never_issued"] = [r["product"] for r in rows(c, "totals") if r["made"] > 0 and not r["issued"]]
    log.info("%s days, %s products; made but never issued: %s", checks["days"], checks["products"], ", ".join(checks["never_issued"]) or "none")
    return c, checks
