"""Which partner contracts put the most workplaces within reach of a lab?"""

import numpy as np
import pandas as pd

from .places import between


class Network:
    def __init__(self, labs: pd.DataFrame, work: pd.DataFrame, reach_km: float):
        self.names = sorted(labs["deal"].unique())
        near = between(labs, work) <= reach_km
        deal = labs["deal"].to_numpy()
        self.near = np.array([near[deal == name].any(axis=0) for name in self.names])  # deals x workplaces
        self.size = len(work)

    def reached(self, deals: list[str]) -> np.ndarray:
        rows = [self.names.index(d) for d in deals]
        return self.near[rows].any(axis=0) if rows else np.zeros(self.size, bool)

    def share(self, deals: list[str]) -> float:
        return float(self.reached(deals).mean())

    def ceiling(self) -> float:
        """Share reached if every lab in the city signed."""
        return float(self.near.any(axis=0).mean())

    def _greedy(self, n: int, among: list[int]) -> list[int]:
        chosen, open_ = [], np.ones(self.size, bool)
        among = list(among)
        while len(chosen) < n and among:
            gain = (self.near[among] & open_).sum(axis=1)
            if gain.max() == 0:
                break
            best = among.pop(int(gain.argmax()))  # ties go to the first name in the alphabet
            chosen.append(best)
            open_ &= ~self.near[best]
        return chosen

    def plan(self, n: int, improve: bool = True) -> list[str]:
        """Take the deal that adds most, n times. Then swap single deals while any swap helps. Biggest gain first."""
        chosen = self._greedy(n, range(len(self.names)))
        better = improve
        while better:
            better = False
            for old in list(chosen):
                rest = self.near[[c for c in chosen if c != old]].any(axis=0)
                gain = (self.near & ~rest).sum(axis=1)
                new = int(gain.argmax())
                if gain[new] > gain[old]:
                    chosen[chosen.index(old)] = new
                    better = True
        return [self.names[i] for i in self._greedy(n, sorted(chosen))]

    def steps(self, deals: list[str]) -> list[float]:
        """Share reached after each contract, in order."""
        return [round(self.share(deals[: i + 1]), 4) for i in range(len(deals))]


def stability(labs: pd.DataFrame, work: pd.DataFrame, reach_km: float, n: int, runs: int, missing: float, seed: int) -> pd.Series:
    """Take places off the map at random and plan again. In what share of runs is each deal chosen?"""
    rng = np.random.default_rng(seed)
    picks = []
    for _ in range(runs):
        some_labs = labs[rng.random(len(labs)) >= missing]
        some_work = work[rng.random(len(work)) >= missing]
        picks += Network(some_labs, some_work, reach_km).plan(n, improve=False)
    return (pd.Series(picks).value_counts() / runs).sort_index().sort_values(ascending=False, kind="stable")


def dark_areas(work: pd.DataFrame, reached: np.ndarray, reachable: np.ndarray) -> pd.DataFrame:
    """Suburbs with the most workplaces that no signed partner reaches, and how many of those no lab at all could reach."""
    table = work.assign(dark=~reached, no_lab=~reachable).groupby("area").agg(
        workplaces=("name", "size"), dark=("dark", "sum"), no_lab=("no_lab", "sum")
    )
    return table[table["dark"] > 0].sort_values(["dark", "workplaces"], ascending=False, kind="stable").reset_index()
