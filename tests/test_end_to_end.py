import json
import re
import shutil

import openpyxl
import pandas as pd
import pytest
import yaml

from partnerplan.__main__ import main


@pytest.fixture(scope="module")
def built(root, tmp_path_factory):
    out = tmp_path_factory.mktemp("project")
    shutil.copytree(root / "data", out / "data")
    shutil.copy(root / "config.yml", out)
    assert main(["run", "--root", str(out)]) == 0
    return out


def summary(folder):
    return json.loads((folder / "results" / "summary.json").read_text(encoding="utf-8"))


def test_the_published_numbers_are_reproduced(built, root):
    assert summary(built) == summary(root)


def test_the_plan_beats_the_simple_choices_and_stays_under_the_ceiling(built):
    s = summary(built)
    assert s["single_labs"]["steps"][-1] < s["biggest_chains"]["share"] < s["plan"]["steps"][-1] < s["ceiling"]


def test_the_page_holds_everything_needed_to_recompute_the_plan(built):
    html = (built / "docs" / "tool" / "index.html").read_text(encoding="utf-8")
    data = json.loads(re.search(r"^const D=(.*);$", html, re.M).group(1))
    plan = data["plans"]["2"]
    ours = [lab for lab in data["labs"] if data["deals"][lab[2]] in plan["deals"]]
    near = sum(any(((w[0] - a) * 110.6) ** 2 + ((w[1] - b) * 108.5) ** 2 <= 4 for a, b, *_ in ours) for w in data["work"])
    assert near / len(data["work"]) == pytest.approx(plan["steps"][-1], abs=1e-4)
    assert "<script src" not in html and "<link" not in html.replace('<link rel="canonical"', "")


def test_the_workbook_runs_a_founders_office(built):
    book = openpyxl.load_workbook(built / "results" / "founders_office.xlsx")
    assert book.sheetnames == ["Partners", "Price talks", "Employers", "Interviews", "Weekly report"]
    partners = book["Partners"]
    assert [partners.cell(r, 2).value for r in range(2, 10)] == summary(built)["plan"]["deals"]
    assert partners["H2"].value == "=MAX(0,ROUNDUP(1-'Price talks'!$B$3/G2,2))"
    assert book["Price talks"]["B3"].value == "=B1*(1-B2)"
    employers = book["Employers"]
    assert all(employers.cell(r, 2).data_type == "s" for r in range(2, employers.max_row + 1))


def test_a_changed_reach_changes_the_answer(built, tmp_path):
    shutil.copytree(built / "data", tmp_path / "data")
    cfg = yaml.safe_load((built / "config.yml").read_text(encoding="utf-8"))
    cfg["reach_km"], cfg["other_reach_km"], cfg["checks"]["runs"] = 3.0, [], 3
    (tmp_path / "config.yml").write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    assert main(["run", "--root", str(tmp_path)]) == 0
    assert summary(tmp_path)["plan"]["steps"][-1] > summary(built)["plan"]["steps"][-1]


def test_no_contact_details_are_published(built, root):
    for path in [*(root / "data").glob("*.csv"), built / "results" / "partners.csv"]:
        text = pd.read_csv(path).select_dtypes(exclude="number").drop(columns="line", errors="ignore").to_csv(index=False)
        assert not re.search(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)", text)
        assert not re.search(r"\w@\w", text)


def test_a_missing_file_gives_a_clean_error(tmp_path, root):
    shutil.copy(root / "config.yml", tmp_path)
    assert main(["run", "--root", str(tmp_path)]) == 1
