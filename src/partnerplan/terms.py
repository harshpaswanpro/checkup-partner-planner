"""Price talks: what the same package costs at each lab, and the discount below which a deal loses money."""

import pandas as pd


def most_you_can_pay(employer_pays: float, margin: float) -> float:
    if employer_pays <= 0 or not 0 <= margin < 1:
        raise ValueError("the employer price must be above zero and the margin between 0 and 1")
    return employer_pays * (1 - margin)


def discount_needed(list_price: float, employer_pays: float, margin: float) -> float:
    """Smallest discount on the list price that still leaves your margin. 0 means the list price already works."""
    return max(0.0, 1 - most_you_can_pay(employer_pays, margin) / list_price)


def compare(prices: pd.DataFrame, packages: list[str]) -> pd.DataFrame:
    """Price level: how far each lab sits from the middle walk-in price, averaged over the packages it sells. 1.0 is the middle."""
    middle = prices[prices["mode"] == "walk-in"][packages].median()
    out = prices.assign(level=(prices[packages] / middle).mean(axis=1).round(3), sells=prices[packages].notna().sum(axis=1))
    return out.sort_values(["level", "provider"]).reset_index(drop=True)


def spread(prices: pd.DataFrame, packages: list[str]) -> pd.DataFrame:
    """For each package: cheapest, middle and dearest walk-in price, and the middle home-collection price."""
    walk, home = (prices[prices["mode"] == m][packages] for m in ("walk-in", "home"))
    out = pd.DataFrame({"labs": walk.count(), "lowest": walk.min(), "middle": walk.median(), "highest": walk.max(), "home_middle": home.median()})
    out["times"] = (out["highest"] / out["lowest"]).round(2)
    out["home_saving"] = (1 - out["home_middle"] / out["middle"]).round(3)
    return out.rename_axis("package").reset_index()
