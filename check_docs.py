# -*- coding: utf-8 -*-
"""Do the documents still describe the code?

    python check_docs.py        exit 0 all hold, 1 a finding

`verify.py` says whether the model changed; this says whether what is written
about it is still true.  About a second, and no tables are needed.  Each check
is one function from a checkout's folder to (findings, how many claims it
read), and `CHECKS` at the end is the list.

    links          every link and anchor inside the repository resolves
    structure      fences close, tables are not ragged, headings do not jump
    dashes         no em or en dash in what a person reads
    docstrings     every module, class and function here has one
    ascii          every printed string is ASCII (a redirected Windows console)
    pairs          CLAUDE.md quotes no measurement README or MODEL.md quotes
    help           every setting has the comment economicspace's dashboard shows
    stamps         the three versions, everywhere they are written
    pins           samebytes at one tag, and nothing es_core links that can move
    counts         MODEL.md's counts of propellants and vehicles
    scope          which checks `verify.py` runs, wherever that is written
    anchors        the headings other repositories link to are still there
    columns        every output column README explains is one calc.py writes
    defaults       every default README's table of settings quotes

Most of them began in economicspace's `verify_docs.py`, whose docstring has
the mistakes that led to each.  The rules themselves are samebytes'.
"""

import ast
import os
import re
import sys

from samebytes import docs, source

from spacemission import dials

REPO = os.path.dirname(os.path.abspath(__file__))

CALC = "spacemission/calc.py"
SETTINGS = "spacemission/settings.py"
TRAJECTORY = "spacemission/trajectory.py"
MODEL = [CALC, SETTINGS, TRAJECTORY, "spacemission/loading.py", "spacemission/checking.py",
         "spacemission/writing.py", "spacemission/dials.py", "spacemission/cargo.py"]
CURRENT = ["README.md", "MODEL.md", "CLAUDE.md", "CITATIONS.md", "CHANGELOG.md"]
RUST_DOCS = ["rust/es_core/README.md", "rust/es_core/CHANGELOG.md", "rust/es_core/HANDOFF.md",
             "rust/es_core/RATIO_SEARCH.md", "rust/es_core/COMBO_LOOP.md"]
SCRIPTS = ["stage4.py", "verify.py", "check_docs.py", "tree_check.py", "platform_check.py",
           "spacemission/__init__.py", "spacemission/_runtime.py",
           "checks/bound_destinations.py", "checks/cargo_codec.py", "checks/cargo_golden.py",
           "checks/catalog_cache_check.py", "checks/composition_range.py",
           "checks/install_prices.py", "rust/es_core/source_id.py"]
PIN_FILES = ["pyproject.toml", "requirements-rust.txt", "requirements-verify.txt",
             "rust/es_core/Cargo.toml", "rust/es_core/Cargo.lock"]
FILES = CURRENT + RUST_DOCS + SCRIPTS + PIN_FILES + MODEL + ["LICENSE"]

# MODEL.md headings that economicspace's README, versions.md, LESSONS.md and
# CITATIONS.md link to by full address, which no check there can follow.  Its
# notes at the tag notes-v1.105.0 are among them and cannot be edited, so a
# heading they name keeps its name.
LINKED_FROM_OUTSIDE = {
    "README.md": ("reading-profitability_catalogcsv",),
    "MODEL.md": (
        "beneficiation", "gaps-in-what-the-model-charged-for", "programme-scale",
        "the-propulsion-and-storage-catalog", "what-a-kilogram-is-worth",
        "what-the-model-charges-for", "what-the-model-deliberately-does-not-charge-for",
        "what-the-model-does-not-capture", "what-the-rock-is-made-of",
        "where-the-material-is-sold")}


def _text(root, name):
    """One file of `root`, or "" when it is not there (its absence is reported)."""
    path = os.path.join(root, name)
    return docs.read(path) if os.path.exists(path) else ""


def _here(root, *names):
    """The names among `names` with no file behind them, as findings."""
    return docs.missing(root, list(names))


def links(root):
    """Every relative link names a file that exists, and its #anchor a heading."""
    return docs.links(root, CURRENT + RUST_DOCS)


def structure(root):
    """Balanced fences, whole tables, no heading that jumps a level."""
    return docs.structure(root, CURRENT + RUST_DOCS)


def dashes(root):
    """No em or en dash; in the model only the comments, its strings are data."""
    return docs.dashes(root, CURRENT + RUST_DOCS + SCRIPTS, prose_only=MODEL)


def docstrings(root):
    """Every module, class and function has one, nested ones included."""
    return source.docstrings(root, SCRIPTS + MODEL)


def ascii_output(root):
    """Every string inside a print is ASCII."""
    return source.printed_non_ascii(root, SCRIPTS + MODEL)


def pairs(root):
    """CLAUDE.md holds rules; the numbers are README's and MODEL.md's."""
    bad, _ = docs.pairs(root, ["README.md", "MODEL.md"], "CLAUDE.md")
    return bad, len(_text(root, "CLAUDE.md").splitlines())


def settings_help(root):
    """Every setting that is not a path has a comment of its own."""
    return source.missing_help(root, SETTINGS, "CalcConfig", skip=dials.PATHS)


def _said(root, name, pattern, want, what, bad):
    """Hold every place in a file that `pattern` finds to `want`; how many."""
    found = re.findall(pattern, _text(root, name), re.M)
    if not found:
        bad.append("%s no longer states %s in a form this check reads (%s)"
                   % (name, what, pattern))
    bad += ["%s says %s is %s, and it is %s" % (name, what, said, want)
            for said in found if said != want]
    return len(found)


def _newest(root, name, version, bad):
    """A changelog's newest release is `version`."""
    newest = re.findall(r"^## ([\d.]+) - \d{4}-\d\d-\d\d$", _text(root, name), re.M)
    if newest[:1] != [version]:
        bad.append("%s's newest release is %s, and the version is %s"
                   % (name, newest[0] if newest else "nothing this check reads", version))


def stamps(root):
    """The model's stamp, the package's version and the engine's, wherever they are typed.

    `ES_CORE_SOURCE`, which goes with the last, is held to the Rust itself by
    tests/test_es_core_source.py.
    """
    bad = _here(root, SETTINGS, "spacemission/__init__.py", "README.md", "CLAUDE.md",
                "CHANGELOG.md", "pyproject.toml", "rust/es_core/Cargo.toml",
                "rust/es_core/Cargo.lock", "rust/es_core/CHANGELOG.md")
    init = _text(root, "spacemission/__init__.py")
    found = [re.findall(r'^    pipeline_version: str = "([\d.]+)"$', _text(root, SETTINGS), re.M),
             re.findall(r'^__version__ = "([\d.]+)"$', init, re.M),
             re.findall(r'^ES_CORE_VERSION = "([\d.]+)"$', init, re.M)]
    if [len(one) for one in found] != [1, 1, 1]:
        return bad + ["no single pipeline_version, __version__ and ES_CORE_VERSION to read"], 1
    stamp, package, engine = (one[0] for one in found)
    n = _said(root, "README.md", r"pipeline_version`, now `([\d.]+)`", stamp, "calc", bad)
    n += _said(root, "CLAUDE.md", r"^Current: calc `([\d.]+)`", stamp, "calc", bad)
    n += _said(root, "CLAUDE.md", r"^Current: calc `[\d.]+`, spacemission `([\d.]+)`",
               package, "spacemission", bad)
    n += _said(root, "README.md", r"loggger101/spacemission@v([\d.]+)", package,
               "spacemission", bad)
    n += _said(root, "CLAUDE.md", r"^Current: .*, es_core `([\d.]+)`", engine, "es_core", bad)
    n += _said(root, "rust/es_core/Cargo.toml", r'^version = "([^"]+)"$', engine,
               "es_core", bad)
    n += _said(root, "rust/es_core/Cargo.lock", r'^name = "es_core"\nversion = "([^"]+)"$',
               engine, "es_core", bad)
    n += _said(root, "README.md", r"/spacemission/releases/download/([^/]+)/",
               "engine-" + engine, "the release es_core is taken from", bad)
    n += _said(root, "README.md", r"\bes_core-([\d.]+)-cp312-abi3-", engine, "es_core", bad)
    _newest(root, "CHANGELOG.md", package, bad)
    _newest(root, "rust/es_core/CHANGELOG.md", engine, bad)
    once, _ = source.version_written_once(root, "spacemission")
    return bad + once, n + 3


def pins(root):
    """samebytes at one tag in both files, and es_core from this checkout alone."""
    bad = _here(root, *PIN_FILES)
    linked = re.findall(r"^\s*([\w-]+)\s*=\s*\{[^}\n]*\b(?:git|path)\s*=",
                        _text(root, "rust/es_core/Cargo.toml"), re.M)
    linked += re.findall(r'^source = "git\+([^"]+)"$',
                         _text(root, "rust/es_core/Cargo.lock"), re.M)
    # From crates.io a version is fixed; a path links whatever is there today.
    bad += ["rust/es_core links %s from git or a folder" % name for name in linked]
    more, n = docs.pins(root, ["pyproject.toml", "requirements-verify.txt"], "loggger101",
                        packages=["samebytes", "spacecost"])
    return bad + more, n + 2


def _spelled(number):
    """The forms a count is written in: its digits, or a word up to twenty."""
    words = ("zero one two three four five six seven eight nine ten eleven twelve thirteen "
             "fourteen fifteen sixteen seventeen eighteen nineteen twenty").split()
    return {str(number)} | ({words[number]} if number < len(words) else set())


def counts(root):
    """How many propellants and vehicles there are, and how many fly.

    The tables are spacecost's, at the tag pyproject.toml pins.  What the default
    search can use is what its filters leave: operational, able to relight for
    a return burn years later, and not a sail.
    """
    import spacecost
    fuels, rockets = spacecost.PROPELLANTS_REFERENCE, spacecost.LAUNCH_VEHICLES_REFERENCE

    def flown(rows):
        """The rows whose status is operational."""
        return [row for row in rows if row.get("status") == "operational"]

    usable = [row for row in flown(fuels)
              if row.get("restartable", True) and not row.get("propellantless", False)]
    claims = [
        ("MODEL.md", r"Of the (\d+) rows \d+ are operational, and only \d+ of those can",
         len(fuels)),
        ("MODEL.md", r"Of the \d+ rows (\d+) are operational, and only \d+ of those can",
         len(flown(fuels))),
        ("MODEL.md", r"are operational, and only (\d+) of those can", len(usable)),
        ("MODEL.md", r"Of the (\d+) rows \d+ are operational, and the default", len(rockets)),
        ("MODEL.md", r"Of the \d+ rows (\d+) are operational, and the default",
         len(flown(rockets))),
        ("MODEL.md", r"flies the (\d+) of them that somebody outside a government",
         sum(row.get("availability") not in ("government_only", "sold_out")
             for row in flown(rockets))),
        ("MODEL.md", r"keeps only the (\d+) that any buyer can book",
         sum(row.get("availability") == "open" for row in flown(rockets))),
        (CALC, r"(\w+) propellants' worth of answers", len(usable)),
    ]
    bad, n = _here(root, "MODEL.md", CALC), 0
    for name, pattern, want in claims:
        found = re.findall(pattern, _text(root, name), re.M)
        n += len(found)
        if not found:
            bad.append("%s: nothing matches %r any more (expected %d)" % (name, pattern, want))
        bad += ["%s says %s where the tables give %d (%s)" % (name, said, want, pattern)
                for said in found if said not in _spelled(want)]
    return bad, n


def _numbers(phrase):
    """The check numbers in "1, 4, 5 and 7" or "4 to 8"."""
    out = set()
    for part in re.split(r",| and ", phrase):
        span = re.match(r"^\s*(\d+)(?:\s*to\s*(\d+))?\s*$", part)
        if span:
            out |= set(range(int(span.group(1)), int(span.group(2) or span.group(1)) + 1))
    return out


def scope(root):
    """Which checks `verify.py` runs, against each list and sentence that says.

    What a run prints is the truth: `print("\\n<N>. <NAME>")` in the function
    of each subcommand, and check 1, which the comparison prints itself.
    Number 6 is economicspace's and is listed as such.
    """
    bad = _here(root, "verify.py", "README.md")
    harness, readme = _text(root, "verify.py"), _text(root, "README.md")

    def printed(function):
        """The numbers one top-level function prints as headings."""
        body = harness.partition("\ndef %s(" % function)[2].partition("\ndef ")[0]
        return {int(n) for n in re.findall(r'print\(\s*"\\n(\d+)\.\s', body)}

    check, invariants = printed("cmd_check") | {1}, printed("cmd_invariants")
    if not invariants or not check > invariants:
        return bad + ["verify.py prints no numbered checks this can read"], 1
    listed = {int(n) for n in re.findall(r"^    (\d+)\. \S", harness.split('"""')[1], re.M)}
    tabled = {int(n) for n in re.findall(
        r"^\| (\d+) \|", readme.partition("## Verifying a change")[2]
        .partition("| # | check | catches |")[2].partition("\n\n")[0], re.M)}
    claims = [("verify.py's list", listed - {6}, check), ("README's table", tabled, check)]
    for name, text, pattern, want in (
            ("verify.py", harness, r"--skip prune parallel  # ~5 min: ([\d, to and]+)$",
             check - {2, 3}),
            ("verify.py", harness, r"verify\.py invariants\s+# ([\d, to and]+) only; needs no",
             invariants),
            ("README.md", readme, r"verify\.py invariants` runs ([\d, to and]+) and needs no",
             invariants)):
        found = re.findall(pattern, text, re.M)
        if not found:
            bad.append("%s no longer says which checks run in a form this reads (%s)"
                       % (name, pattern))
        claims += [("%s: %r" % (name, said), _numbers(said), want) for said in found]
    bad += ["%s names checks %s, and the code runs %s" % (where, sorted(said), sorted(want))
            for where, said, want in claims if said != want]
    return bad, len(claims)


def anchors(root):
    """The headings economicspace links to by full address."""
    bad, read = [], 0
    for name, wanted in LINKED_FROM_OUTSIDE.items():
        have = docs.slugs(_text(root, name))
        read += len(wanted)
        bad += ["%s has no heading for #%s, which economicspace links to" % (name, anchor)
                for anchor in wanted if anchor not in have]
    return bad, read


def columns(root):
    """Every column README's guide to the output names is a key in calc.py.

    The guide came from economicspace on 2026-12-24, where nothing would have
    noticed a column renamed here.  `x_*` stands for every column that starts
    or ends that way, and at least one has to.
    """
    text = _text(root, "README.md")
    at = text.find("\n## Reading `profitability_catalog.csv`")
    guide = text[at:text.find("\n## ", at + 1)] if at >= 0 else ""
    named = [name for row in re.findall(r"^\| (`[^|]*)\|", guide, re.M)
             for name in re.findall(r"`([^`]+)`", row)]
    keys = set(re.findall(r"""["']([A-Za-z][\w$]*)["']""", _text(root, CALC)))
    bad = [] if named else ["README has no table of output columns this check can read"]
    for name in named:
        want = re.compile(re.escape(name).replace(r"\*", r"\w*") + r"\Z")
        if not any(want.match(key) for key in keys):
            bad.append("README explains the column %s, and calc.py writes no such name" % name)
    return bad, len(named)


def _defaults(root):
    """{setting: its default}, read off the source, literals only."""
    got = {}
    for node in ast.walk(ast.parse(_text(root, SETTINGS))):
        if isinstance(node, ast.ClassDef) and node.name == "CalcConfig":
            for field in node.body:
                if isinstance(field, ast.AnnAssign):
                    try:
                        got[field.target.id] = ast.literal_eval(field.value)
                    except ValueError:      # a folder, worked out at import
                        pass
    return got


def defaults(root):
    """Every default README's table of settings quotes is the one in the source.

    Compared as values of one type: `0.90` is 0.9, and `0` is not `False`.
    """
    text = _text(root, "README.md")
    at = text.find("\n## The settings that move the answer")
    table = text[at:text.find("\n## ", at + 1)] if at >= 0 else ""
    quoted = re.findall(r"^\| `(\w+)` \| `([^`]+)` \|", table, re.M)
    bad = _here(root, "README.md", SETTINGS)
    if len(quoted) != len(re.findall(r"^\| `", table, re.M)) or not quoted:
        bad.append("README's table of settings has a row this check cannot read, or no row")
    real = _defaults(root)
    for name, said in quoted:
        if name not in real:
            bad.append("README explains the setting %s, and there is none" % name)
        elif repr(ast.literal_eval(said)) != repr(real[name]):
            bad.append("README says %s is %s, and it is %r" % (name, said, real[name]))
    return bad, len(quoted)


CHECKS = {"links": links, "structure": structure, "dashes": dashes,
          "docstrings": docstrings, "ascii": ascii_output, "pairs": pairs,
          "help": settings_help, "stamps": stamps, "pins": pins, "counts": counts,
          "scope": scope,
          "anchors": anchors, "columns": columns, "defaults": defaults}


def main():
    """Run every check, print what each read and found; the exit code."""
    failed = 0
    for name, check in CHECKS.items():
        findings, read = check(REPO)
        print("  %-13s %5d read, %d wrong" % (name, read, len(findings)))
        for finding in findings:
            print("      ! " + finding)
        failed += bool(findings)
    print("\n%s" % ("OK" if not failed else "*** %d CHECKS FAILED ***" % failed))
    return 1 if failed else 0


if __name__ == "__main__":
    # tree_check refuses a samebytes other than the pinned one when imported.
    import tree_check
    sys.exit(max(main(), 0 if tree_check.assert_tree() else 1))
