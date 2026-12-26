"""partnerplan run        rebuild results/, assets/ and docs/tool/index.html from data/"""

import argparse
import json
import logging
import sys
from pathlib import Path

import pandas as pd
import yaml

from . import charts, kit, network, places, site, terms

log = logging.getLogger("partnerplan")


def partner_table(net: network.Network, labs: pd.DataFrame, plan: list[str], prices: pd.DataFrame, package: str, more: int = 12) -> pd.DataFrame:
    """The plan, then the next deals to try if one of them says no."""
    order = list(plan)
    while len(order) < len(plan) + more:
        reached = net.reached(order)
        gain = pd.Series([int((row & ~reached).sum()) for row in net.near], index=net.names).drop(order)
        if gain.max() == 0:
            break
        order.append(gain.idxmax())
    walk = prices[(prices["mode"] == "walk-in") & prices["chain"].notna()].set_index("chain")[package]
    steps = net.steps(order)
    return pd.DataFrame(
        {
            "order": range(1, len(order) + 1),
            "deal": order,
            "branches": [int((labs["deal"] == d).sum()) for d in order],
            "in_reach": [int(net.reached([d]).sum()) for d in order],
            "adds": [round(b - a, 4) for a, b in zip([0, *steps], steps, strict=False)],
            "total": steps,
            "price": [walk.get(d) for d in order],
        }
    )


def client_list(labs: pd.DataFrame, work: pd.DataFrame, plan: list[str], reach_km: float) -> pd.DataFrame:
    """Workplaces the plan can serve, busiest areas first, each with its nearest planned partner."""
    ours = labs[labs["deal"].isin(plan)].reset_index(drop=True)
    away = places.between(work, ours)
    out = work.assign(km=away.min(axis=1).round(2), partner=ours["deal"].to_numpy()[away.argmin(axis=1)])[away.min(axis=1) <= reach_km]
    return out.assign(_n=out.groupby("area")["name"].transform("size")).sort_values(["_n", "area", "km", "name"], ascending=[False, True, True, True])


def run(root: Path) -> dict:
    cfg = yaml.safe_load((root / "config.yml").read_text(encoding="utf-8"))
    data, packages, reach, n = root / "data", list(cfg["packages"]), cfg["reach_km"], cfg["deals"]
    raw = places.read(data / "labs.csv", ["id", "name", "lat", "lon"])
    labs = places.group_labs(raw, cfg["chains"], cfg["same_branch_km"])
    areas = places.read(data / "areas.csv", ["name", "lat", "lon"])
    work = places.employers(places.read(data / "workplaces.csv", ["name", "kind", "lat", "lon"]), cfg["not_employers"], areas)
    prices = places.prices(data / "prices.csv", packages, list(cfg["chains"]))
    log.info("%s labs under %s contracts, %s workplaces, %s price lists", len(labs), labs["deal"].nunique(), len(work), len(prices))

    net = network.Network(labs, work, reach)
    plan = net.plan(n)
    singles = network.Network(labs.assign(deal=labs["deal"] + " " + labs["id"].astype(str)), work, reach)
    best_singles = singles.plan(n)
    chains = labs[labs["chain"]].groupby("deal").size().sort_values(ascending=False, kind="stable")
    plans = {}
    for km in sorted({reach, *cfg["other_reach_km"]}):
        other = net if km == reach else network.Network(labs, work, km)
        chosen = plan if km == reach else other.plan(n)
        plans[f"{km:g}"] = {"deals": chosen, "steps": other.steps(chosen), "ceiling": round(other.ceiling(), 4)}
    checks = cfg["checks"]
    kept = network.stability(labs, work, reach, n, checks["runs"], checks["missing"], checks["seed"])
    dark = network.dark_areas(work, net.reached(plan), net.near.any(axis=0))
    package, pays, margin = (cfg["terms"][k] for k in ("package", "employer_pays", "margin"))
    walk = prices[prices["mode"] == "walk-in"].dropna(subset=[package])
    limit = terms.most_you_can_pay(pays, margin)
    summary = {
        "labs": len(labs),
        "contracts": int(labs["deal"].nunique()),
        "chains": len(chains),
        "workplaces": len(work),
        "ceiling": round(net.ceiling(), 4),
        "plan": {"deals": plan, "steps": net.steps(plan), "branches": int(labs["deal"].isin(plan).sum())},
        "single_labs": {"steps": singles.steps(best_singles)},
        "biggest_chains": {"deals": list(chains.index[:n]), "share": round(net.share(list(chains.index[:n])), 4)},
        "kept_in_checks": kept[kept >= 0.1].round(3).to_dict(),
        "dark_areas": dark.head(12).to_dict("records"),
        "dark_workplaces": int(dark["dark"].sum()),
        "no_lab_workplaces": int(dark["no_lab"].sum()),
        "price_spread": terms.spread(prices, packages).to_dict("records"),
        "most_you_can_pay": round(limit, 2),
        "labs_that_work_at_list_price": int((walk[package] <= limit).sum()),
        "labs_priced": len(walk),
    }

    results = root / "results"
    results.mkdir(exist_ok=True)
    partners = partner_table(net, labs, plan, prices, package)
    partners.to_csv(results / "partners.csv", index=False, lineterminator="\n")
    terms.compare(prices, packages).to_csv(results / "price_levels.csv", index=False, lineterminator="\n")
    kit.workbook(results / "founders_office.xlsx", partners, prices, client_list(labs, work, plan, reach), cfg)
    text = json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False)
    (results / "summary.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    charts.draw(root / "assets", summary, prices, cfg)
    page = {k: summary[k] for k in ("labs", "contracts", "workplaces", "ceiling", "single_labs", "biggest_chains", "kept_in_checks")}
    site.write_page(root / "docs" / "tool" / "index.html", site.page_data(labs, work, pd.read_csv(data / "roads.csv"), prices, plans, cfg, page))
    log.info("%s contracts reach %.1f%% of workplaces, %s single labs reach %.1f%%", n, 100 * net.share(plan), n, 100 * singles.share(best_singles))
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="partnerplan", description=__doc__)
    parser.add_argument("command", choices=["run"])
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        run(args.root)
    except (places.DataError, FileNotFoundError, ValueError) as error:
        log.error("%s", error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
