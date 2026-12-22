"""The plan as a workbook a founder's office can run: partner tracker, price talks, employer list, interviews, weekly report."""

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

STAGES = ["To contact", "Meeting set", "Visited", "Terms shared", "Signed", "Said no"]
LEADS = ["To contact", "Meeting set", "Pitched", "Proposal sent", "Client", "Said no"]
INK, INPUT = "14323B", "FFF2C2"
QUESTIONS = [
    "When did your company last arrange health check-ups, and for how many people?",
    "Who decided, and what nearly stopped it?",
    "How did you choose the lab? What did you compare?",
    "What share of people actually went? Why did the others not go?",
    "How far would people travel from the office? Would they rather be tested at work?",
    "What did it cost for each person, and who paid?",
    "What happened after the reports came? Did anyone follow up?",
    "What would make you change provider this year?",
]


def _head(ws, titles: list[str], widths: list[int], row: int = 1) -> None:
    for i, (title, width) in enumerate(zip(titles, widths, strict=True), 1):
        cell = ws.cell(row, i, title)
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor=INK)
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = width


def _text(ws, row: int, column: int, value: str) -> None:
    """Map names stay text, so a leading = + - @ can never become a formula."""
    cell = ws.cell(row, column)
    cell.value, cell.data_type = value, "s"


def _stage(ws, column: str, last: int, stages: list[str], end: str) -> None:
    pick = DataValidation(type="list", formula1='"' + ",".join(stages) + '"', allow_blank=False)
    ws.add_data_validation(pick)
    pick.add(f"{column}2:{column}{last}")
    area = f"A2:{end}{last}"
    ws.conditional_formatting.add(area, FormulaRule(formula=[f'${column}2="{stages[4]}"'], fill=PatternFill("solid", bgColor="CFEFD9")))
    ws.conditional_formatting.add(area, FormulaRule(formula=[f'${column}2="Said no"'], font=Font(color="8A8A8A")))


def workbook(path: Path, partners: pd.DataFrame, prices: pd.DataFrame, clients: pd.DataFrame, cfg: dict) -> None:
    book = Workbook()
    terms, package = cfg["terms"], cfg["terms"]["package"]

    ws = book.active
    ws.title = "Partners"
    _head(
        ws,
        ["No.", "Lab or chain", "Branches", "Workplaces in reach", "Adds to the plan", "Total reached", "List price (Rs)", "Discount to ask for",
         "Stage", "Contact person", "Next step", "Date", "Agreed price (Rs)", "Still earns the margin?"],
        [6, 34, 10, 13, 12, 10, 12, 13, 14, 20, 30, 13, 13, 14],
    )  # fmt: skip
    for r in partners.itertuples(index=False):
        ws.append([r.order, None, r.branches, r.in_reach, r.adds, r.total])
        n = ws.max_row
        _text(ws, n, 2, r.deal)
        if pd.notna(r.price):
            ws.cell(n, 7, int(r.price))
            ws.cell(n, 8, f"=MAX(0,ROUNDUP(1-'Price talks'!$B$3/G{n},2))").number_format = "0%"
        ws.cell(n, 9, STAGES[0])
        ws.cell(n, 12).number_format = "dd mmm yyyy"
        ws.cell(n, 14, f"=IF(M{n}=\"\",\"\",IF(M{n}<='Price talks'!$B$3,\"Yes\",\"No\"))")
        for c in (5, 6):
            ws.cell(n, c).number_format = "0.0%"
        if r.order <= cfg["deals"]:
            ws.cell(n, 1).fill = ws.cell(n, 2).fill = PatternFill("solid", fgColor="D5F3EF")
    last_partner = ws.max_row
    _stage(ws, "I", last_partner, STAGES, "N")
    ws.freeze_panes = "C2"

    pt = book.create_sheet("Price talks")
    pt["A1"], pt["B1"] = "Employer pays, for each person (Rs)", terms["employer_pays"]
    pt["A2"], pt["B2"] = "Margin you must keep", terms["margin"]
    pt["A3"], pt["B3"] = "Most you can pay a lab (Rs)", "=B1*(1-B2)"
    pt["B2"].number_format = "0%"
    pt["B1"].fill = pt["B2"].fill = PatternFill("solid", fgColor=INPUT)
    pt["C1"] = "Yellow cells are examples. Put your own numbers in."
    _head(pt, ["Lab", "Where", f"List price, {package} package (Rs)", "Discount needed", "Left for you at list price (Rs)"], [36, 12, 20, 14, 18], 5)
    for r in prices.dropna(subset=[package]).sort_values([package, "provider"]).itertuples(index=False):
        pt.append([r.provider, r.mode, int(getattr(r, package))])
        n = pt.max_row
        pt.cell(n, 4, f"=MAX(0,ROUNDUP(1-$B$3/C{n},2))").number_format = "0%"
        pt.cell(n, 5, f"=$B$1-C{n}")
    pt.freeze_panes = "A6"

    cs = book.create_sheet("Employers")
    _head(cs, ["Area", "Workplace", "Kind", "Nearest planned partner", "Km", "Map", "Stage", "Contact person", "Next step"],
          [22, 42, 16, 28, 7, 8, 14, 20, 30])  # fmt: skip
    for r in clients.itertuples(index=False):
        cs.append([r.area, None, r.kind, None, r.km, "Open", LEADS[0]])
        n = cs.max_row
        _text(cs, n, 2, r.name)
        _text(cs, n, 4, r.partner)
        link = cs.cell(n, 6)
        link.hyperlink = f"https://www.google.com/maps/search/?api=1&query={r.lat}%2C{r.lon}"
        link.font = Font(color="1155CC", underline="single")
    last_client = cs.max_row
    _stage(cs, "G", last_client, LEADS, "I")
    cs.freeze_panes, cs.auto_filter.ref = "C2", f"A1:I{last_client}"

    iv = book.create_sheet("Interviews")
    _head(iv, ["Question", *[f"Person {i}" for i in range(1, 9)]], [60, *[24] * 8])
    for q in QUESTIONS:
        iv.append([q])
    for row in iv.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    iv.freeze_panes = "B2"

    wr = book.create_sheet("Weekly report")
    _head(wr, ["This week", "Now", "Target"], [44, 14, 12])
    count = "=COUNTIF({}!${}$2:${}${},\"{}\")"
    rows = [(f"Partners: {s.lower()}", count.format("Partners", "I", "I", last_partner, s), cfg["deals"] if s == "Signed" else None) for s in STAGES]
    rows.append(("Workplaces reached by signed partners, at least", f'=IFERROR(SUMIF(Partners!$I$2:$I${last_partner},"Signed",Partners!$E$2:$E${last_partner}),0)', None))
    rows += [(f"Employers: {s.lower()}", count.format("Employers", "G", "G", last_client, s), None) for s in LEADS]
    rows.append(("People interviewed", "=COUNTA(Interviews!$B$2:$I$2)", 8))
    for row in rows:
        wr.append(row)
    wr.cell(len(STAGES) + 2, 2).number_format = "0.0%"
    book.save(path)
