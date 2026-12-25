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
    stamps         the two versions, everywhere they are written
    pins           spacevalue and samebytes, at one tag in every file
    counts         MODEL.md's counts of propellants, vehicles and storage
    destinations   MODEL.md's table of destinations, every number in it
    prices         MODEL.md's table of what a kilogram sells for, every price
                   derived again from the quotes it names
    scope          which checks `verify.py` runs, wherever that is written
    anchors        the headings other repositories link to are still there
    columns        every output column README explains is one calc.py writes
    runtimes       every measured wall clock in calc.py, against the log of
                   the run that took it

Most of them began in economicspace's `verify_docs.py`, whose docstring has
the mistakes that led to each.  The rules themselves are samebytes'.  Its check
9 still holds economicspace's README and launchers to the runtimes in calc.py;
whether those are what was measured is `runtimes` here.
"""

import ast
import contextlib
import io
import json
import os
import re
import sys

from samebytes import docs, source

REPO = os.path.dirname(os.path.abspath(__file__))

CALC = "spacemission/calc.py"
CURRENT = ["README.md", "MODEL.md", "CLAUDE.md", "CITATIONS.md", "CHANGELOG.md"]
RUST_DOCS = ["rust/es_core/README.md", "rust/es_core/HANDOFF.md",
             "rust/es_core/RATIO_SEARCH.md", "rust/es_core/COMBO_LOOP.md"]
SCRIPTS = ["stage4.py", "verify.py", "check_docs.py", "tree_check.py", "platform_check.py",
           "spacemission/__init__.py", "spacemission/_runtime.py",
           "checks/bound_destinations.py", "checks/cargo_golden.py",
           "checks/catalog_cache_check.py", "checks/composition_range.py",
           "checks/install_prices.py"]
PIN_FILES = ["pyproject.toml", "requirements-rust.txt", "requirements-verify.txt",
             "rust/es_core/Cargo.toml", "rust/es_core/Cargo.lock"]
# The records of the runs that timed what calc.py quotes, copied from spaceruns.
RUNTIME_LOGS = ["runtimes/run12_alldest_calc-1.49.10.progress.json"]
FILES = CURRENT + RUST_DOCS + SCRIPTS + PIN_FILES + RUNTIME_LOGS + [CALC, "LICENSE"]

# Files and filenames: not dials, so economicspace's dashboard shows no help
# for them (PATH_FIELDS in its ui_meta.py).
PATHS = ("input_dir", "output_dir", "transportation_subdir", "asteroid_catalog_file",
         "mineral_catalog_file", "launch_vehicles_file", "propellants_file",
         "delta_v_segments_file", "operational_costs_file", "output_filename")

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

DESTINATION_HEADER = "| Destination | Launch cost avoided | kg in LEO per kg | Chain |"
PRICE_HEADER = ("| Commodity | `earth_surface` | `leo` | `cislunar` | `lunar_surface` "
                "| `mars_surface` | Route |")
# Every number in the first of those that a price, a ratio, a burn or a share gives.
HELD = re.compile(r"\$([\d,]+)|\| (\d+\.\d\d) \||([\d,]+) m/s|(\d+)%")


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
    """No em or en dash; in calc.py only the comments, its strings are data."""
    return docs.dashes(root, CURRENT + RUST_DOCS + SCRIPTS, prose_only=[CALC])


def docstrings(root):
    """Every module, class and function has one, nested ones included."""
    return source.docstrings(root, SCRIPTS + [CALC])


def ascii_output(root):
    """Every string inside a print is ASCII."""
    return source.printed_non_ascii(root, SCRIPTS + [CALC])


def pairs(root):
    """CLAUDE.md holds rules; the numbers are README's and MODEL.md's."""
    bad, _ = docs.pairs(root, ["README.md", "MODEL.md"], "CLAUDE.md")
    return bad, len(_text(root, "CLAUDE.md").splitlines())


def settings_help(root):
    """Every setting that is not a path has a comment of its own."""
    return source.missing_help(root, CALC, "CalcConfig", skip=PATHS)


def _said(root, name, pattern, want, what, bad):
    """Hold every place in a file that `pattern` finds to `want`; how many."""
    found = re.findall(pattern, _text(root, name), re.M)
    if not found:
        bad.append("%s no longer states %s in a form this check reads (%s)"
                   % (name, what, pattern))
    bad += ["%s says %s is %s, and it is %s" % (name, what, said, want)
            for said in found if said != want]
    return len(found)


def stamps(root):
    """The model's stamp and the package's version, wherever they are typed."""
    bad = _here(root, CALC, "spacemission/__init__.py", "README.md", "CLAUDE.md",
                "CHANGELOG.md", "pyproject.toml")
    stamp = re.findall(r'^    pipeline_version: str = "([\d.]+)"$', _text(root, CALC), re.M)
    package = re.findall(r'^__version__ = "([\d.]+)"$',
                         _text(root, "spacemission/__init__.py"), re.M)
    if len(stamp) != 1 or len(package) != 1:
        return bad + ["no single pipeline_version and __version__ to read"], 1
    stamp, package = stamp[0], package[0]
    n = _said(root, "README.md", r"pipeline_version`, now `([\d.]+)`", stamp, "calc", bad)
    n += _said(root, "CLAUDE.md", r"^Current: calc `([\d.]+)`", stamp, "calc", bad)
    n += _said(root, "CLAUDE.md", r"^Current: calc `[\d.]+`, spacemission `([\d.]+)`",
               package, "spacemission", bad)
    n += _said(root, "README.md", r"loggger101/spacemission@v([\d.]+)", package,
               "spacemission", bad)
    newest = re.findall(r"^## ([\d.]+) - \d{4}-\d\d-\d\d$", _text(root, "CHANGELOG.md"), re.M)
    if newest[:1] != [package]:
        bad.append("CHANGELOG.md's newest release is %s, and the package is %s"
                   % (newest[0] if newest else "nothing this check reads", package))
    once, _ = source.version_written_once(root, "spacemission")
    return bad + once, n + 2


def pins(root):
    """spacevalue at one tag in the five files that name it, samebytes in two."""
    bad = _here(root, "spacemission/_runtime.py", *PIN_FILES)
    want = re.findall(r'^SPACEVALUE_TAG = "(v[\d.]+)"$',
                      _text(root, "spacemission/_runtime.py"), re.M)
    if len(want) != 1:
        return bad + ["spacemission/_runtime.py states no single SPACEVALUE_TAG"], 1
    want, git = want[0], "https://github.com/loggger101/spacevalue"
    n = 0
    for name, pattern in (
            ("pyproject.toml", r'^    "spacevalue @ git\+%s@([^"]+)",$' % re.escape(git)),
            ("requirements-rust.txt", r"^spacevalue_cargo_rs @ git\+%s@([^#\s]+)"
                                      r"#subdirectory=rust/cargo_py$" % re.escape(git)),
            # A path would link whatever a sibling checkout holds today.
            ("rust/es_core/Cargo.toml", r'^spacevalue_cargo_core = \{ git = "%s", '
                                        r'tag = "([^"]+)" \}$' % re.escape(git)),
            ("rust/es_core/Cargo.lock", r'^source = "git\+%s\?tag=([^#"]+)#[0-9a-f]{40}"$'
                                        % re.escape(git))):
        n += _said(root, name, pattern, want, "spacevalue's tag", bad)
    more, m = docs.pins(root, ["pyproject.toml", "requirements-verify.txt"], "loggger101",
                        packages=["samebytes"])
    return bad + more, n + m


def _spelled(number):
    """The forms a count is written in: its digits, or a word up to twenty."""
    words = ("zero one two three four five six seven eight nine ten eleven twelve thirteen "
             "fourteen fifteen sixteen seventeen eighteen nineteen twenty").split()
    return {str(number)} | ({words[number]} if number < len(words) else set())


def counts(root):
    """How many propellants, vehicles and storage systems, and how many fly.

    The tables are spacecost's, at the tag spacevalue pins.  What the default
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
        ("MODEL.md", r"^### Propellants: (\d+) rows$", len(fuels)),
        ("MODEL.md", r"^### Launch vehicles: (\d+) rows$", len(rockets)),
        ("MODEL.md", r"^### Storage systems: (\d+) rows$", len(spacecost.STORAGE_REFERENCE)),
        ("MODEL.md", r"Only the (\w+) operational rows are in the default search",
         len(flown(fuels))),
        ("MODEL.md", r"default search, and only (\w+) of those", len(usable)),
        ("MODEL.md", r"^(\w+) operational and Earth-based \(the default search\)",
         len(flown(rockets))),
        ("MODEL.md", r"took that from \d+ to (\w+)", len(flown(rockets))),
        (CALC, r"(\w+) propellants' worth of answers", len(usable)),
    ]
    for status in sorted({str(row.get("status")) for row in fuels}):
        claims.append(("MODEL.md", r"^\| %s \| (\d+) \|" % re.escape(status),
                       sum(row.get("status") == status for row in fuels)))
    bad, n = _here(root, "MODEL.md", CALC), 0
    for name, pattern, want in claims:
        found = re.findall(pattern, _text(root, name), re.M)
        n += len(found)
        if not found:
            bad.append("%s: nothing matches %r any more (expected %d)" % (name, pattern, want))
        bad += ["%s says %s where the tables give %d (%s)" % (name, said, want, pattern)
                for said in found if said not in _spelled(want)]
    return bad, n


def _destination_rows(text):
    """{destination: its cells} from MODEL.md's table, {} when it is not there."""
    rows = {}
    for line in text.partition(DESTINATION_HEADER)[2].lstrip("\n").split("\n"):
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        key = re.match(r"`([a-z_]+)`", cells[0])
        if key and len(cells) == 4:
            rows[key.group(1)] = cells
    return rows


def destinations(root):
    """MODEL.md's table: the same places the model flies to, priced as derived."""
    import spacecost
    from spacevalue import DELIVERY_DESTINATIONS, catalog
    with contextlib.redirect_stdout(io.StringIO()):      # the model's banner
        from spacemission import calc
    rows = _destination_rows(_text(root, "MODEL.md"))
    bad = _here(root, "MODEL.md")
    if set(rows) != set(calc.DELIVERY_ARCHITECTURES):
        bad.append("MODEL.md tabulates %s and the model flies to %s"
                   % (sorted(rows), sorted(calc.DELIVERY_ARCHITECTURES)))
    if set(DELIVERY_DESTINATIONS) != set(calc.DELIVERY_ARCHITECTURES):
        bad.append("spacevalue prices %s and the model flies to %s"
                   % (sorted(DELIVERY_DESTINATIONS), sorted(calc.DELIVERY_ARCHITECTURES)))
    n = 2
    for key, (_, price, ratio, chain) in sorted(rows.items()):
        if key not in DELIVERY_DESTINATIONS:
            continue
        usd = DELIVERY_DESTINATIONS[key]["usd_per_kg"]
        if usd == 0.0:                          # Earth's surface avoids no launch
            want_price = want_ratio = "-"
        else:
            hardware = round(spacecost.delivery_hardware_usd_per_kg(key))
            want_price = "$%s/kg" % format(round(usd), ",d")
            if hardware:
                want_price += " ($%s of it stage hardware)" % format(hardware, ",d")
            want_ratio = "%.2f" % spacecost.delivery_mass_ratio(key)
        n += 2
        if price != want_price:
            bad.append("%s: MODEL.md says %s, and it derives to %s" % (key, price, want_price))
        if ratio != want_ratio:
            bad.append("%s: MODEL.md says %s kg in LEO, and it derives to %s"
                       % (key, ratio, want_ratio))
        burns = {"%s" % format(round(float(leg[1])), ",d")
                 for leg in catalog._DELIVERY_LEGS.get(key) or [] if leg[0] == "burn"}
        said = set(re.findall(r"([\d,]+) m/s", chain))
        n += len(said)
        bad += ["%s: %s m/s is no burn of its chain (%s)" % (key, burn, ", ".join(sorted(burns)))
                for burn in sorted(said - burns)]
        for share in re.findall(r"(\d+)% surviving mass", chain):
            n += 1
            landed = round(100 * spacecost.MARS_LANDED_MASS_FRACTION)
            if int(share) != landed:
                bad.append("%s: MODEL.md lands %s%%, and spacecost %d%%" % (key, share, landed))
    return bad, n


def _price_rows(text):
    """[(commodity, its cells)] from MODEL.md's price table, [] when it is gone."""
    rows = []
    for line in text.partition(PRICE_HEADER)[2].lstrip("\n").split("\n"):
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if not set(cells[0]) <= set("-:"):
            rows.append((cells[0], cells[1:]))
    return rows


def prices(root):
    """MODEL.md's prices are the ones the quotes it names give at this pin."""
    from spacevalue import catalog
    text = _text(root, "MODEL.md")
    rows, bad = _price_rows(text), _here(root, "MODEL.md")
    named = re.search(r"quote\s+snapshot\s+`(metals-[\w-]+)`", text)
    if not rows or not named:
        return bad + ["MODEL.md no longer has its price table, or the quotes it is from"], 0
    quotes = {q.ticker: q for q in catalog.load_metal_snapshot(named.group(1))}
    with contextlib.redirect_stdout(io.StringIO()):
        live = catalog.metal_prices_from_quotes(quotes)
    on_earth = {row["name"]: row["ref_price_usd_per_kg"] for row in catalog.MINERAL_REFERENCE}
    on_earth.update(zip(live["name"], live["live_price_usd_per_kg"]))
    places = re.findall(r"`(\w+)`", PRICE_HEADER)
    n = 0
    for name, cells in rows:
        if name not in on_earth or len(cells) != len(places) + 1:
            bad.append("%s: no such commodity, or a cell is missing" % name)
            continue
        routes = set()
        for place, cell in zip(places, cells):
            n += 1
            sold = catalog.in_space_price_usd_per_kg(name, place, on_earth[name])
            price, route = sold or (on_earth[name], None)
            routes.add(route)
            said = re.fullmatch(r"\$([\d,]+(?:\.(\d+))?)(?:/kg)?", cell)
            want = "$" + format(price, ",.%df" % len(said.group(2) or "")) if said else "a price"
            if not said or "$" + said.group(1) != want or (want.strip("$0.") == "" and price):
                bad.append("%s at %s: MODEL.md says %s, and it derives to $%s"
                           % (name, place, cell, format(price, ",.3f")))
        if routes - {None} != {cells[-1]}:
            bad.append("%s: MODEL.md says %r, and its routes are %s"
                       % (name, cells[-1], sorted(routes - {None})))
    for place, spelled in (("mars_surface", "Mars"), ("lunar_surface", "the Moon")):
        n += _said(root, "MODEL.md", r"\$([\d,]+)/kg\s+from\s+%s" % spelled.replace(" ", r"\s+"),
                   format(round(catalog.downleg_cost_usd_per_kg(place)), ",d"),
                   "the downleg from " + spelled, bad)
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


def _constants(text, prefix):
    """The literals a module assigns to names that start with `prefix`."""
    got = {}
    for node in ast.parse(text).body:
        name = (node.target if isinstance(node, ast.AnnAssign)
                else node.targets[0] if isinstance(node, ast.Assign) else None)
        if isinstance(name, ast.Name) and name.id.startswith(prefix):
            got[name.id] = ast.literal_eval(node.value)
    return got


def timed_cells(paths):
    """{(calc, destination, concentrated, searched): seconds} in these run logs.

    A run made for its results timed nothing, and its cells are left out.
    spaceruns' tests read its own records with this, so its name and what it
    returns are a contract (`tests/test_check_docs.py`).
    """
    got = {}
    for path in paths:
        with io.open(path, encoding="utf-8") as fh:
            done = json.load(fh).get("done", [])
        for cell in done:
            if cell.get("rc") == 0 and cell.get("wall_s") is not None:
                got[cell["calc_version"], cell["destination"], cell["ore"] == "benef",
                    cell["search"] == "on"] = cell["wall_s"]
    return got


def runtimes(root):
    """The seconds calc.py quotes, each against the log of the run that took them.

    Every banner in economicspace derives from these, and a wrong one is
    printed to a user on every run.  A cell with no log at the release it is
    stamped with is a finding: nobody could say where its figure came from.
    """
    bad = _here(root, CALC, *RUNTIME_LOGS)
    said = _constants(_text(root, CALC), "MEASURED_")
    timed = timed_cells(filter(os.path.isfile, (os.path.join(root, name)
                                                for name in RUNTIME_LOGS)))
    quoted = {("MEASURED_CELL_SECONDS", said.get("MEASURED_CELL_CALC"), "cislunar") + cell: s
              for cell, s in said.get("MEASURED_CELL_SECONDS", {}).items()}
    for place, row in said.get("MEASURED_DEST_SECONDS", {}).items():
        for at, seconds in enumerate(row):
            quoted["MEASURED_DEST_SECONDS", said.get("MEASURED_DEST_CALC"), place,
                   at > 1, at % 2 == 1] = seconds
    if not quoted:
        bad.append("calc.py has no measured seconds this check can read")
    for (table, stamp, place, ore, search), seconds in quoted.items():
        cell = "%s, %s, %s at calc %s" % (place, "concentrate" if ore else "raw ore",
                                          "searched" if search else "one mission", stamp)
        took = timed.get((stamp, place, ore, search))
        if took is None:
            bad.append("%s has %s, and no log in runtimes/ timed it" % (table, cell))
        # The logs carry tenths; the constants are whole seconds.
        elif abs(seconds - took) > 0.5:
            bad.append("%s says %d s for %s, and the log says %.1f"
                       % (table, seconds, cell, took))
    return bad, len(quoted)


CHECKS = {"links": links, "structure": structure, "dashes": dashes,
          "docstrings": docstrings, "ascii": ascii_output, "pairs": pairs,
          "help": settings_help, "stamps": stamps, "pins": pins, "counts": counts,
          "destinations": destinations, "prices": prices, "scope": scope,
          "anchors": anchors, "columns": columns, "runtimes": runtimes}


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
