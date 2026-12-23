"""Charts for the README."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK, SOFT, CORAL, TEAL, GREY = "#2b1d3a", "#6a5f78", "#e2502f", "#0f8f83", "#b9b2c4"


def _axes(title: str, note: str, tall: float = 4.4, left: float = 0.09):
    fig, ax = plt.subplots(figsize=(9, tall), dpi=150)
    fig.subplots_adjust(top=1 - 0.95 / tall, bottom=0.7 / tall, left=left, right=0.96)
    fig.text(0.02, 1 - 0.33 / tall, title, fontsize=14, fontweight="bold", color=INK)
    fig.text(0.02, 1 - 0.62 / tall, note, fontsize=10, color=SOFT)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#d8d2df")
    ax.tick_params(colors=SOFT, length=0)
    ax.set_axisbelow(True)
    return fig, ax


def _save(fig, out: Path) -> None:
    fig.savefig(out, facecolor="white", metadata={"Software": None})
    plt.close(fig)


def draw(found: dict, out: Path, start: int) -> None:
    out.mkdir(parents=True, exist_ok=True)
    total = {k: [sum(w) for w in zip(*found[k].values(), strict=True)] for k in ("made", "planned")}
    weeks = range(start + 1, found["weeks"] + 1)
    fig, ax = _axes("The planner makes about the same amount, with smaller jumps", "Tonnes made each week, all products")
    ax.plot(weeks, total["made"][start:], color=GREY, linewidth=2.5)
    ax.plot(weeks, total["planned"], color=CORAL, linewidth=2.5)
    top = max(*total["made"][start:], *total["planned"])
    ax.legend(["What the factory made", "What the planner would make"], frameon=False, loc="upper right", labelcolor=INK, ncols=2)
    ax.set_ylim(0, top * 1.18)
    ax.set_xlabel("Week of 2023", color=SOFT)
    ax.grid(axis="y", color="#eeeaf2")
    _save(fig, out / "weeks.png")

    fig, ax = _axes("Calmer production costs more stock", "Each dot is one setting of the planner, measured on the later weeks it was not chosen on")
    ax.scatter([t["late"]["swing"] for t in found["tries"]], [t["late"]["stock"] for t in found["tries"]], s=70, color=TEAL)
    f, b = found["factory"]["late"], found["best"]["late"]
    ax.scatter([f["swing"]], [f["stock"]], s=130, color=INK, marker="s")
    ax.scatter([b["swing"]], [b["stock"]], s=130, color=CORAL)
    ax.annotate("The factory", (f["swing"], f["stock"]), (0, -20), textcoords="offset points", ha="center", color=INK, fontweight="bold")
    ax.annotate("Chosen setting", (b["swing"], b["stock"]), (0, -20), textcoords="offset points", ha="center", color=CORAL, fontweight="bold")
    ax.set_xlabel("Average jump from one week to the next (tonnes)", color=SOFT)
    ax.set_ylabel("Average stock (weeks of orders)", color=SOFT)
    ax.margins(y=0.2)
    ax.grid(color="#eeeaf2")
    _save(fig, out / "trade_off.png")

    p = sorted((x for x in found["products"] if x["wait"] is not None), key=lambda x: -x["wait"])
    fig, ax = _axes("Most of the longest waits are for small products",
                    "Average days from order to delivery. Dark bars are products with under 1,000 tonnes of orders", 1.6 + 0.25 * len(p), 0.2)
    ax.barh(range(len(p)), [x["wait"] for x in p], color=[INK if x["orders"] < 1000 else GREY for x in p], height=0.7)
    for i, x in enumerate(p):
        ax.text(x["wait"] + 0.15, i, f"{x['wait']:.1f}", va="center", fontsize=9, color=INK)
    ax.set_yticks(range(len(p)), [x["label"] for x in p], color=INK, fontsize=9)
    ax.set_xticks([])
    ax.set_ylim(len(p) - 0.4, -0.6)
    _save(fig, out / "waits.png")
