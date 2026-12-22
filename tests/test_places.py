from math import asin, cos, radians, sin, sqrt

import pandas as pd
import pytest

from partnerplan import places


def lab(name, lat=12.97, lon=77.60, id=1):
    return {"id": id, "name": name, "lat": lat, "lon": lon}


def test_distance_agrees_with_the_haversine_formula():
    a, b, c, d = 12.83, 77.45, 13.12, 77.78  # corner to corner of the map
    h = sin(radians(c - a) / 2) ** 2 + cos(radians(a)) * cos(radians(c)) * sin(radians(d - b) / 2) ** 2
    assert places.km(a, b, c, d) == pytest.approx(2 * 6371 * asin(sqrt(h)), rel=0.005)


@pytest.mark.parametrize(
    ("name", "deal"),
    [
        ("Anand Diagnostic Laboratory", "Neuberg Anand"),
        ("Neuberg Anand Refernce Labratory", "Neuberg Anand"),
        ("Appllo Diagnostic", "Apollo Diagnostics"),
        ("Dr. Lal Path Labs", "Dr Lal PathLabs"),
        ("SRL Diagnostics", "Agilus (SRL)"),
        ("MEDALL CLUMAX DIAGNOSTICS", "Medall Clumax"),
        ("Dr. Pal's Path Lab", "Dr. Pal's Path Lab"),
        ("Anand Nursing Home and Lab", "Anand Nursing Home and Lab"),
    ],
)
def test_a_branch_joins_its_chain_and_no_other(cfg, name, deal):
    assert places.group_labs(pd.DataFrame([lab(name)]), cfg["chains"], 0.15)["deal"].tolist() == [deal]


def test_one_branch_mapped_twice_counts_once(cfg):
    two_pins = pd.DataFrame([lab("Metropolis"), lab("Metropolis Healthcare", lat=12.9705, id=2), lab("Metropolis Lab", lat=13.0, id=3)])
    assert len(places.group_labs(two_pins, cfg["chains"], 0.15)) == 2


def test_two_unrelated_labs_with_one_name_stay_two_contracts(cfg):
    out = places.group_labs(pd.DataFrame([lab("City Lab", id=11111), lab("City Lab", lat=13.05, id=22222)]), cfg["chains"], 0.15)
    assert out["deal"].nunique() == 2


def test_outlets_and_repeated_pins_are_not_employers(cfg):
    areas = pd.DataFrame([{"name": "West", "lat": 12.97, "lon": 77.5}, {"name": "East", "lat": 12.97, "lon": 77.7}])
    names = ["Infosys", "INFOSYS", "Muthoot Finance", "Block 1", "Airtel Store", "Airtel"]
    work = pd.DataFrame([{"name": n, "kind": "company", "lat": 12.97, "lon": 77.69} for n in names])
    out = places.employers(work, cfg["not_employers"], areas)
    assert out["name"].tolist() == ["Infosys", "Airtel"]
    assert set(out["area"]) == {"East"}


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("name,lat\nA,12.9\n", "no column lon"),
        ("name,lat,lon\n", "empty"),
        ("name,lat,lon\nA,28.6,77.2\n", "outside"),
        ("name,lat,lon\n,12.9,77.6\n", "without a name"),
    ],
)
def test_bad_place_files_are_refused(tmp_path, text, message):
    (tmp_path / "x.csv").write_text(text)
    with pytest.raises(places.DataError, match=message):
        places.read(tmp_path / "x.csv", ["name", "lat", "lon"])


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ("A,,walk-in,0", "zero or less"),
        ("A,,clinic,5", "walk-in or home"),
        ("A,,home,5\nA,,home,6", "twice"),
        ("A,Nobody,home,5", "Nobody"),
    ],
)
def test_bad_prices_are_refused(tmp_path, rows, message):
    (tmp_path / "p.csv").write_text("provider,chain,mode,classic\n" + rows + "\n")
    with pytest.raises(places.DataError, match=message):
        places.prices(tmp_path / "p.csv", ["classic"], ["Metropolis"])
