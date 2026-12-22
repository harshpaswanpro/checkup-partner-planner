"""Load and check the map data: labs grouped into deals, workplaces named by area."""

from pathlib import Path

import numpy as np
import pandas as pd

BOX = {"lat": (12.7, 13.3), "lon": (77.3, 77.9)}


class DataError(ValueError):
    """The input data cannot be used as it is."""


def km(lat_a, lon_a, lat_b, lon_b):
    """Straight-line km, good to well under 1% inside one city."""
    return np.hypot((np.asarray(lat_a) - lat_b) * 110.6, (np.asarray(lon_a) - lon_b) * 108.5)


def between(a: pd.DataFrame, b: pd.DataFrame) -> np.ndarray:
    """Distance from every row of a to every row of b."""
    return km(a["lat"].to_numpy()[:, None], a["lon"].to_numpy()[:, None], b["lat"].to_numpy(), b["lon"].to_numpy())


def read(path: Path, columns: list[str]) -> pd.DataFrame:
    table = pd.read_csv(path)
    missing = set(columns) - set(table.columns)
    if missing:
        raise DataError(f"{path.name} has no column {', '.join(sorted(missing))}")
    if table.empty:
        raise DataError(f"{path.name} is empty")
    if table["name"].isna().any():
        raise DataError(f"{path.name} has rows without a name")
    for axis, (low, high) in BOX.items():
        if not table[axis].between(low, high).all():
            raise DataError(f"{path.name} has places outside Bengaluru")
    return table


def group_labs(labs: pd.DataFrame, chains: dict[str, str], same_branch_km: float) -> pd.DataFrame:
    """Give every lab the deal that would cover it, then drop branches that were mapped twice."""
    low = labs["name"].str.lower()
    deal = pd.Series(None, index=labs.index, dtype=object)
    for chain, pattern in chains.items():
        deal[deal.isna() & low.str.contains(pattern.replace("(", "(?:"), regex=True)] = chain
    labs = labs.assign(chain=deal.notna())
    own = labs["name"].str.strip()
    repeated = own[deal.isna()].str.lower().duplicated(keep=False).reindex(labs.index, fill_value=False)
    # two unrelated labs can share a name, so the map id keeps them apart
    labs["deal"] = deal.where(deal.notna(), own.where(~repeated, own + " #" + labs["id"].astype(str).str[-4:]))
    keep, groups = [], (labs["deal"].where(labs["chain"], own.str.lower()))
    for _, rows in labs.groupby(groups, sort=True):
        kept = []
        for i, r in rows.iterrows():
            if all(km(r.lat, r.lon, labs.at[j, "lat"], labs.at[j, "lon"]) > same_branch_km for j in kept):
                kept.append(i)
        keep += kept
    return labs.loc[sorted(keep)].reset_index(drop=True)


def employers(workplaces: pd.DataFrame, not_employers: str, areas: pd.DataFrame) -> pd.DataFrame:
    """Drop shop-like outlets and repeats of one pin, then name each workplace's nearest suburb."""
    low = workplaces["name"].str.lower().str.strip()
    out = workplaces[~low.str.contains(not_employers.replace("(", "(?:"), regex=True)]
    out = out.assign(_n=low, _a=out["lat"].round(3), _b=out["lon"].round(3)).drop_duplicates(["_n", "_a", "_b"])
    out = out.drop(columns=["_n", "_a", "_b"]).reset_index(drop=True)
    return out.assign(area=areas["name"].to_numpy()[between(out, areas).argmin(axis=1)])


def prices(path: Path, packages: list[str], chains: list[str]) -> pd.DataFrame:
    table = pd.read_csv(path)
    missing = {"provider", "chain", "mode", *packages} - set(table.columns)
    if missing:
        raise DataError(f"{path.name} has no column {', '.join(sorted(missing))}")
    if table.duplicated(["provider", "mode"]).any():
        raise DataError(f"{path.name} lists a provider twice")
    if not set(table["mode"]) <= {"walk-in", "home"}:
        raise DataError(f"{path.name}: mode must be walk-in or home")
    if (table[packages] <= 0).any().any():
        raise DataError(f"{path.name} has a price of zero or less")
    unknown = set(table["chain"].dropna()) - set(chains)
    if unknown:
        raise DataError(f"{path.name} names a chain that config.yml does not: {', '.join(sorted(unknown))}")
    return table
