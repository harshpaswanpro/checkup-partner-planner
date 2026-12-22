"""Two pictures for the README: reach by contract, and one package at every lab."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

INK, SOFT, TEAL, RED, GREY = "#14323b", "#5b7178", "#0c8f84", "#b3202e", "#c5d0d2"


def draw(folder: Path, summary: dict, prices: pd.DataFrame, cfg: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    plan, single = summary["plan"]["steps"], summary["single_labs"]["steps"]
    fig, ax = plt.subplots(figsize=(8, 3.9))
    ax.axhline(summary["ceiling"], color=SOFT, lw=1, ls=(0, (4, 4)))
    ax.text(0, summary["ceiling"] + 0.015, f"every lab in the city signed: {summary['ceiling']:.0%}", color=SOFT)
    for steps, colour, label in ((plan, TEAL, "Whole chains"), (single, GREY, "One lab at a time")):
        x = range(len(steps) + 1)
        ax.plot(x, [0, *steps], color=colour, lw=2.5, marker="o", ms=6, mec="white")
        ax.text(len(steps) + 0.15, steps[-1], f"{label}\n{steps[-1]:.0%}", color=INK, va="center")
    ax.set_xlim(-0.1, len(plan) + 1.9)
    ax.set_ylim(0, 1.02)
    ax.set_xticks(range(len(plan) + 1))
    ax.set_yticks([0, 0.5, 1], ["0%", "50%", "100%"])
    ax.set_xlabel("contracts signed", color=SOFT)
    ax.set_title(f"Workplaces within {cfg['reach_km']:g} km of a partner lab", loc="left", color=INK)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="y", color="#e8edee")
    ax.tick_params(length=0, colors=SOFT)
    fig.savefig(folder / "reach.png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    package = cfg["terms"]["package"]
    table = prices[prices["mode"] == "walk-in"].dropna(subset=[package]).sort_values([package, "provider"], ascending=False)
    limit = summary["most_you_can_pay"]
    fig, ax = plt.subplots(figsize=(8, 6.6))
    ax.barh(table["provider"], table[package], color=[TEAL if p <= limit else GREY for p in table[package]], height=0.68)
    for i, p in enumerate(table[package]):
        ax.text(14, i, f"{p:,.0f}", va="center", color="white" if p <= limit else INK, fontsize=9)
    ax.axvline(limit, color=RED, lw=1.5)
    ax.text(limit + 12, len(table) - 0.35, f"most you can pay: Rs {limit:,.0f}", color=RED, va="bottom")
    ax.set_xticks([])
    ax.spines[["top", "right", "bottom", "left"]].set_visible(False)
    ax.tick_params(length=0, labelcolor=INK)
    ax.set_title(f"One package, {len(table)} labs: list price of the “{package.title()}” check-up (Rs)", loc="left", color=INK, pad=22)
    fig.savefig(folder / "prices.png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)
