"""Write docs/tool/index.html: one self-contained page that reads the city like a medical report."""

import json
from pathlib import Path

import pandas as pd


def page_data(labs: pd.DataFrame, work: pd.DataFrame, roads: pd.DataFrame, prices: pd.DataFrame, plans: dict, cfg: dict, summary: dict) -> dict:
    areas, deals, kinds = (sorted(s.unique()) for s in (work["area"], labs["deal"], work["kind"]))
    packages = list(cfg["packages"])

    def line(text: str) -> list[float]:
        return [round(float(v), 4) for pair in text.split(",") for v in pair.split(" ")]

    return {
        "areas": areas,
        "deals": deals,
        "kinds": kinds,
        "labs": [[r.lat, r.lon, deals.index(r.deal), r.name] for r in labs.itertuples(index=False)],
        "work": [[r.lat, r.lon, areas.index(r.area), kinds.index(r.kind), r.name] for r in work.itertuples(index=False)],
        "roads": [[r.kind[0], line(r.line)] for r in roads.itertuples(index=False)],
        "packages": cfg["packages"],
        "prices": [
            [r.provider, r.chain if isinstance(r.chain, str) else None, r.mode, *[None if pd.isna(getattr(r, p)) else int(getattr(r, p)) for p in packages]]
            for r in prices.itertuples(index=False)
        ],
        "plans": plans,
        "terms": cfg["terms"],
        "n": cfg["deals"],
        "reach": cfg["reach_km"],
        "summary": summary,
    }


def write_page(out: Path, data: dict) -> None:
    template = Path(__file__).with_name("report_template.html").read_text(encoding="utf-8")
    if template.count("/*DATA*/null") != 1:
        raise ValueError("the page template has no single data slot")
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(template.replace("/*DATA*/null", text), encoding="utf-8", newline="\n")
