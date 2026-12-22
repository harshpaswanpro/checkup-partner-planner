from itertools import combinations

import numpy as np
import pandas as pd
import pytest

from partnerplan import network, terms


def test_one_chain_contract_can_beat_the_best_single_lab(make_labs, make_work):
    net = network.Network(make_labs({"Chain": [0, 10, 20], "Solo": [5]}), make_work([0, 10, 20, 5, 5]), 2)
    assert net.plan(1) == ["Chain"]
    assert net.share(["Chain"]) == 0.6
    assert net.share([]) == 0
    assert net.ceiling() == 1


def test_the_plan_equals_a_full_search_on_small_cities(make_labs, make_work):
    rng = np.random.default_rng(3)
    for _ in range(25):
        labs = make_labs({f"L{i}": list(rng.uniform(0, 30, rng.integers(1, 3))) for i in range(9)})
        net = network.Network(labs, make_work(rng.uniform(0, 30, 60)), 2)
        best = max(net.share(list(c)) for c in combinations(net.names, 3))
        found = net.share(net.plan(3))
        assert found <= best + 1e-9
        assert found >= best - 0.04  # swapping one deal at a time may stop just short


def test_swapping_improves_on_taking_the_biggest_first(make_labs, make_work):
    # Middle looks best alone, but Left and Right together cover everything
    labs = make_labs({"Middle": [5], "Left": [3], "Right": [7]})
    work = make_work([1.5, 1.6, 4.0, 4.1, 4.2, 5.8, 5.9, 6.0, 8.4, 8.5])
    net = network.Network(labs, work, 2)
    assert net.share(net.plan(2, improve=False)) < net.share(net.plan(2)) == 1


def test_no_contract_is_added_once_everything_is_reached(make_labs, make_work):
    assert len(network.Network(make_labs({"A": [0], "B": [0.1]}), make_work([0]), 2).plan(8)) == 1


def test_steps_never_fall(make_labs, make_work):
    net = network.Network(make_labs({"A": [0], "B": [6], "C": [12]}), make_work([0, 0, 0, 6, 6, 12]), 2)
    assert net.steps(net.plan(3)) == [0.5, 0.8333, 1.0]


def test_a_vital_deal_survives_a_damaged_map(make_labs, make_work):
    kept = network.stability(make_labs({"Big": [0, 1, 2, 3, 4], "Tiny": [40]}), make_work([*[2] * 40, 40]), 2, 1, 50, 0.3, 1)
    assert kept["Big"] > 0.95


def test_dark_areas_separate_unsigned_from_unreachable(make_labs, make_work):
    work = pd.concat([make_work([0], "Near"), make_work([10], "Unsigned"), make_work([50, 51], "Remote")], ignore_index=True)
    net = network.Network(make_labs({"A": [0], "B": [10]}), work, 2)
    out = network.dark_areas(work, net.reached(["A"]), net.near.any(axis=0)).set_index("area")
    assert out["dark"].to_dict() == {"Remote": 2, "Unsigned": 1}
    assert out["no_lab"].to_dict() == {"Remote": 2, "Unsigned": 0}


def test_the_discount_leaves_exactly_the_margin():
    need = terms.discount_needed(1212, 999, 0.25)
    assert 1212 * (1 - need) == pytest.approx(999 * 0.75)
    assert terms.discount_needed(687, 999, 0.25) == 0


@pytest.mark.parametrize(("pays", "margin"), [(0, 0.2), (999, 1), (999, -0.1)])
def test_impossible_terms_are_refused(pays, margin):
    with pytest.raises(ValueError):
        terms.most_you_can_pay(pays, margin)


def test_price_level_skips_packages_a_lab_does_not_sell():
    prices = pd.DataFrame({"provider": ["A", "B", "C"], "mode": "walk-in", "x": [100, 200, 300], "y": [10, np.nan, 30]})
    level = terms.compare(prices, ["x", "y"]).set_index("provider")["level"]
    assert level.to_dict() == {"A": 0.5, "B": 1.0, "C": 1.5}


def test_spread_uses_walk_in_prices_for_the_range():
    prices = pd.DataFrame({"provider": list("ABCD"), "mode": ["walk-in"] * 3 + ["home"], "x": [100, 200, 400, 50]})
    row = terms.spread(prices, ["x"]).iloc[0]
    assert (row.lowest, row.middle, row.highest, row.times, row.home_saving) == (100, 200, 400, 4, 0.75)
