# -*- coding: utf-8 -*-
"""check_docs.py passes on this checkout and finds a mistake planted for each check."""
import os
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
    ("dashes", "spacemission/writing.py", "# The proof is", "# The proof \u2013 is"),
    ("docstrings", "stage4.py", '    """The command line, from the two tables above."""\n', ""),
    ("ascii", "stage4.py", "is a long run.", "is a long run\u2026"),
    ("pairs", "CLAUDE.md", "## The package and who runs it",
     "The default cell went 11.29% better, 16.3739x to 13.2109x.\n\n## The package and who runs it"),
    ("help", "spacemission/settings.py", "    contingency_fraction:",
     "\n    contingency_fraction:"),
    ("stamps", "README.md", "now `1.52.0`", "now `1.50.0`"),
    ("stamps", "README.md", "spacemission@v0.7.0", "spacemission@v0.0.9"),
    ("stamps", "CLAUDE.md", "calc `1.52.0`", "calc `1.50.0`"),
    ("stamps", "CLAUDE.md", "spacemission `0.7.0`", "spacemission `0.0.9`"),
    ("stamps", "CHANGELOG.md", "## 0.7.0 - ", "## 0.0.9 - "),
    ("stamps", "pyproject.toml", 'dynamic = ["version"]', 'version = "0.1.0"'),
    # The engine's own line, held to `spacemission.ES_CORE_VERSION`.
    ("stamps", "CLAUDE.md", "es_core `1.1.0`", "es_core `0.0.9`"),
    ("stamps", "rust/es_core/CHANGELOG.md", "## 1.1.0 - ", "## 0.0.9 - "),
    ("stamps", "spacemission/__init__.py", '\nES_CORE_VERSION = "1.1.0"',
     '\nES_CORE_VERSION = "0.0.9"'),
    ("stamps", "rust/es_core/Cargo.toml", '\nversion = "1.1.0"', '\nversion = "0.1.0"'),
    ("stamps", "rust/es_core/Cargo.lock", 'name = "es_core"\nversion = "1.1.0"',
     'name = "es_core"\nversion = "0.1.0"'),
    ("stamps", "README.md", "/es_core-1.1.0-cp312-abi3-win", "/es_core-0.1.0-cp312-abi3-win"),
    ("stamps", "README.md", "`es_core-1.1.0-cp312-abi3-manylinux_2_28_aarch64",
     "`es_core-0.1.0-cp312-abi3-manylinux_2_28_aarch64"),
    ("stamps", "README.md", "releases/download/engine-1.1.0/", "releases/download/engine-0.1.0/"),
    # Where the files were until 0.6.0; no release of the model has any since.
    ("stamps", "README.md", "releases/download/engine-1.1.0/", "releases/download/v0.6.0/"),
    ("pins", "pyproject.toml", "loggger101/spacecost@v0.24.0", "loggger101/spacecosts@v0.24.0"),
    ("pins", "rust/es_core/Cargo.toml", 'pyo3 = { version = "=0.26.0"',
     'pyo3 = { path = "../../../pyo3"'),
    ("pins", "rust/es_core/Cargo.lock",
     'source = "registry+https://github.com/rust-lang/crates.io-index"',
     'source = "git+https://github.com/loggger101/elsewhere?tag=v1#0"'),
    ("pins", "requirements-verify.txt", "samebytes@v0.6.0", "samebytes@v0.5.0"),
    ("counts", "MODEL.md", "Of the 41 rows", "Of the 40 rows"),
    ("counts", "MODEL.md", "rows 23 are operational", "rows 22 are operational"),
    ("counts", "MODEL.md", "only 21 of those", "only 20 of those"),
    ("counts", "MODEL.md", "Of the 76 rows", "Of the 75 rows"),
    ("counts", "MODEL.md", "flies the 42 of them", "flies the 41 of them"),
    ("counts", "MODEL.md", "keeps only the 20", "keeps only the 21"),
    ("counts", "MODEL.md", "keeps only the 20 that any buyer", "keeps the 20 that any buyer"),
    ("counts", "spacemission/calc.py", "21 propellants' worth", "20 propellants' worth"),
    ("scope", "verify.py", "# 4, 5, 7, 8, 9 only; needs", "# 4, 5, 6, 7, 8, 9 only; needs"),
    ("scope", "verify.py", "    4. mass ledger", "    9. mass ledger"),
    ("scope", "README.md", "| 5 | never-worse", "| 6 | never-worse"),
    ("anchors", "MODEL.md", "\n## Programme scale", "\n## Scale of a programme"),
    ("anchors", "README.md", "\n## Reading `profitability_catalog.csv`", "\n## Reading it"),
    ("columns", "README.md", "| `m_dry_return_kg` |", "| `m_dry_returned_kg` |"),
    ("columns", "README.md", "`wacc_multiplier*` |", "`wacc_factor*` |"),
    ("columns", "spacemission/calc.py", '"usd_per_kg_cost"', '"cost_usd_per_kg"'),
    ("columns", "README.md", "\n## Reading `profitability_catalog.csv`", "\n## Reading it"),
    ("defaults", "README.md", "| `beneficiation_recovery` | `0.90` |",
     "| `beneficiation_recovery` | `0.95` |"),
    ("defaults", "README.md", "| `eval_row_cap` | `0` |", "| `eval_row_cap` | `False` |"),
    ("defaults", "README.md", "| `max_fleet_ships` |", "| `max_fleet_size` |"),
    ("defaults", "README.md", "| `demand_elasticity` | `0.5` |", "| `demand_elasticity` | 0.5 |"),
    ("defaults", "README.md", "\n## The settings that move", "\n## Settings that move"),
    ("defaults", "spacemission/settings.py", "max_fleet_ships:           int   = 64",
     "max_fleet_ships:           int   = 32"),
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


