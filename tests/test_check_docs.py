# -*- coding: utf-8 -*-
"""check_docs.py passes on this checkout and finds a mistake planted for each check."""
import json
import os
import re
import shutil

import pytest

import check_docs

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# check, file, the text there now (first occurrence), what a mistake would say
PLANTS = [
    ("links", "README.md", "(MODEL.md)", "(MODLE.md)"),
    ("links", "README.md", "(#installing-it)", "(#instaling-it)"),
    ("structure", "MODEL.md", "\n## ", "\n#### "),
    ("dashes", "README.md", "three tables it reads,", "three tables it reads \u2014 "),
    ("dashes", "spacemission/calc.py", "# The proof is", "# The proof \u2013 is"),
    ("docstrings", "stage4.py", '    """The command line, from the two tables above."""\n', ""),
    ("ascii", "stage4.py", "is a long run.", "is a long run\u2026"),
    ("pairs", "CLAUDE.md", "## The package and who runs it",
     "The default cell went 11.29% better, 16.3739x to 13.2109x.\n\n## The package and who runs it"),
    ("help", "spacemission/calc.py", "    contingency_fraction:",
     "\n    contingency_fraction:"),
    ("stamps", "README.md", "now `1.50.1`", "now `1.50.0`"),
    ("stamps", "README.md", "spacemission@v0.1.2", "spacemission@v0.0.9"),
    ("stamps", "CLAUDE.md", "calc `1.50.1`", "calc `1.50.0`"),
    ("stamps", "CLAUDE.md", "spacemission `0.1.2`", "spacemission `0.0.9`"),
    ("stamps", "CHANGELOG.md", "## 0.1.2 - ", "## 0.0.9 - "),
    ("stamps", "pyproject.toml", 'dynamic = ["version"]', 'version = "0.1.0"'),
    ("pins", "pyproject.toml", "spacevalue@v0.10.1", "spacevalue@v0.9.1"),
    ("pins", "requirements-rust.txt", "spacevalue@v0.10.1", "spacevalue@v0.9.1"),
    ("pins", "rust/es_core/Cargo.toml", 'tag = "v0.10.1"', 'tag = "v0.9.1"'),
    ("pins", "rust/es_core/Cargo.toml", 'git = "https://github.com/loggger101/spacevalue"',
     'path = "../../../spacevalue/rust/cargo_core"'),
    ("pins", "rust/es_core/Cargo.lock", "?tag=v0.10.1#", "?tag=v0.9.1#"),
    ("pins", "spacemission/_runtime.py", 'SPACEVALUE_TAG = "v0.10.1"',
     'SPACEVALUE_TAG = "v0.9.1"'),
    ("pins", "requirements-verify.txt", "samebytes@v0.6.0", "samebytes@v0.5.0"),
    ("counts", "MODEL.md", "### Launch vehicles", "### Rockets"),
    ("counts", "spacemission/calc.py", "21 propellants' worth", "20 propellants' worth"),
    ("destinations", "MODEL.md", "| `geo`", "| `geostationary`"),
    ("prices", "MODEL.md", "| gold |", "| fool's gold |"),
    ("prices", "MODEL.md", "`metals-2026-12-02`", "`metals-2026-10-26`"),
    ("prices", "MODEL.md", "| $2,603 | used in space |", "| $2,603 | shipped to Earth |"),
    ("prices", "MODEL.md", "$92,052/kg from Mars", "$96,394/kg from Mars"),
    ("scope", "verify.py", "# 4, 5, 7, 8 only; needs", "# 4, 5, 6, 7, 8 only; needs"),
    ("scope", "verify.py", "    4. mass ledger", "    9. mass ledger"),
    ("scope", "README.md", "| 5 | never-worse", "| 6 | never-worse"),
    ("anchors", "MODEL.md", "\n## Programme scale", "\n## Scale of a programme"),
    ("anchors", "README.md", "\n## Reading `profitability_catalog.csv`", "\n## Reading it"),
    ("columns", "README.md", "| `m_dry_return_kg` |", "| `m_dry_returned_kg` |"),
    ("columns", "README.md", "`wacc_multiplier*` |", "`wacc_factor*` |"),
    ("columns", "spacemission/calc.py", '"usd_per_kg_cost"', '"cost_usd_per_kg"'),
    ("columns", "README.md", "\n## Reading `profitability_catalog.csv`", "\n## Reading it"),
    ("runtimes", "spacemission/calc.py", 'MEASURED_CELL_CALC = "1.49.10"',
     'MEASURED_CELL_CALC = "1.50.0"'),
    ("runtimes", "spacemission/calc.py", 'MEASURED_DEST_CALC = "1.49.10"',
     'MEASURED_DEST_CALC = "1.50.0"'),
    ("runtimes", "spacemission/calc.py", "(True,  True):    2_052,", "(True,  True):    2_050,"),
    ("runtimes", check_docs.RUNTIME_LOGS[0], '"wall_s": 365.6', '"wall_s": null'),
]


@pytest.fixture
def copy(tmp_path):
    """The files the checks read, in a folder a mistake can be planted in."""
    for name in check_docs.FILES:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(os.path.join(REPO, name), target)
    return tmp_path


@pytest.mark.parametrize("name", sorted(check_docs.CHECKS))
def test_a_copy_passes_before_anything_is_planted(copy, name):
    findings, checked = check_docs.CHECKS[name](str(copy))
    assert findings == [] and checked > 0


@pytest.mark.parametrize("name, file, now, wrong", PLANTS)
def test_a_planted_mistake_is_found(copy, name, file, now, wrong):
    path = copy / file
    text = path.read_text(encoding="utf-8")
    assert now in text, "the plant's anchor is gone from %s: %r" % (file, now)
    path.write_text(text.replace(now, wrong, 1), encoding="utf-8", newline="\n")
    findings, _ = check_docs.CHECKS[name](str(copy))
    assert findings, "%s did not notice %r" % (name, wrong)


def test_every_check_has_a_plant():
    assert {plant[0] for plant in PLANTS} == set(check_docs.CHECKS)


@pytest.mark.parametrize("name", check_docs.FILES)
def test_a_missing_file_is_a_finding(copy, name):
    os.remove(copy / name)
    assert any(check(str(copy))[0] for check in check_docs.CHECKS.values())


def test_every_price_in_the_price_table_is_held(copy):
    """One digit off in any cell is found, and so is a price printed as zero."""
    text = (copy / "MODEL.md").read_text(encoding="utf-8")
    tried = 0
    for name, cells in check_docs._price_rows(text):
        row = "| %s | %s |" % (name, " | ".join(cells))
        assert row in text
        for at, cell in enumerate(cells[:-1]):
            number = cell.partition("/")[0]
            for wrong in (number[:-1] + str((int(number[-1]) + 1) % 10), "$0.00"):
                planted = cells[:at] + [cell.replace(number, wrong)] + cells[at + 1:]
                (copy / "MODEL.md").write_text(
                    text.replace(row, "| %s | %s |" % (name, " | ".join(planted))),
                    encoding="utf-8", newline="\n")
                if number != "$0" or wrong != "$0.00":
                    assert check_docs.CHECKS["prices"](str(copy))[0], (name, at, wrong)
                    tried += 1
    assert tried > 60


def test_every_number_in_the_destination_table_is_held(copy):
    """One digit off in any price, share, ratio or burn is found."""
    text = (copy / "MODEL.md").read_text(encoding="utf-8")
    start = text.index(check_docs.DESTINATION_HEADER)
    end = text.index("\n\n", start)
    rows = text[start:end].split("\n")[2:]
    tried = 0
    for row in rows:
        for number in ["".join(found) for found in check_docs.HELD.findall(row)]:
            wrong = number[:-1] + str((int(number[-1]) + 1) % 10)
            planted = text[:start] + text[start:end].replace(
                row, row.replace(number, wrong, 1)) + text[end:]
            (copy / "MODEL.md").write_text(planted, encoding="utf-8", newline="\n")
            assert check_docs.CHECKS["destinations"](str(copy))[0], (row, number)
            tried += 1
    assert tried > 20


def test_every_measured_second_is_held(copy):
    """A second or more off in any cell of either table is found."""
    text = (copy / "spacemission/calc.py").read_text(encoding="utf-8")
    tried = 0
    for name in ("MEASURED_DEST_SECONDS", "MEASURED_CELL_SECONDS"):
        start = text.index("\n%s: " % name)
        end = text.index("\n}", start)
        for found in re.finditer(r"(?<=[ (:])\d[\d_]*(?=[,)])", text[start:end]):
            for off in (-2, 2):
                at = start + found.start(), start + found.end()
                wrong = str(int(found.group().replace("_", "")) + off)
                (copy / "spacemission/calc.py").write_text(
                    text[:at[0]] + wrong + text[at[1]:], encoding="utf-8", newline="\n")
                assert check_docs.CHECKS["runtimes"](str(copy))[0], (name, found.group())
                tried += 1
    assert tried == 2 * check_docs.CHECKS["runtimes"](REPO)[1]


def test_a_run_record_is_read_the_way_spaceruns_writes_it(tmp_path):
    """Its tests hold `record.json` to this reader; these are the keys it uses."""
    cell = {"calc_version": "1.50.0", "destination": "leo", "ore": "benef",
            "search": "off", "rc": 0, "wall_s": 12.5}
    (tmp_path / "record.json").write_text(json.dumps(
        {"done": [cell, dict(cell, ore="raw", wall_s=None), dict(cell, search="on", rc=1)]}))
    assert check_docs.timed_cells([str(tmp_path / "record.json")]) == {
        ("1.50.0", "leo", True, False): 12.5}
