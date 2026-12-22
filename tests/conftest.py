from pathlib import Path

import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def root():
    return ROOT


@pytest.fixture
def cfg():
    return yaml.safe_load((ROOT / "config.yml").read_text(encoding="utf-8"))


@pytest.fixture
def make_labs():
    """Labs on one street: {deal: [km east of the centre, ...]}."""

    def build(deals):
        rows = [
            {"id": 1000 + i, "name": deal, "lat": 12.97, "lon": 77.6 + east / 108.5, "deal": deal, "chain": len(places) > 1}
            for i, (deal, places) in enumerate(deals.items())
            for east in places
        ]
        return pd.DataFrame(rows)

    return build


@pytest.fixture
def make_work():
    """Workplaces on the same street, given as km east of the centre."""

    def build(easts, area="Centre"):
        return pd.DataFrame([{"name": f"Office {i}", "kind": "company", "lat": 12.97, "lon": 77.6 + e / 108.5, "area": area} for i, e in enumerate(easts)])

    return build
