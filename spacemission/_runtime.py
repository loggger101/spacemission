# -*- coding: utf-8 -*-
"""What the model needs before its own code runs, and what an application tells it.

    console encoding     UTF-8 on stdout and stderr, before anything prints
    worker quiet mode    a spawned worker's stdout goes to devnull
    DEFAULT_OUTPUT_DIR   where the catalogs are read and written unless told not to
    require()            refuses a spacevalue that is not the pinned one
    register()           an application names its Stage 1 to 3 modules and its commit
    source()             the commit this engine was installed or checked out from
    another_commit()     an es_core left behind by an earlier spacemission

The first three happen when this file is imported, which `calc` does before
anything else.  Standard library only.  Nothing here installs a package: pip
does, or the application's own pin guard.
"""

import importlib.metadata as metadata
import json
import os
import subprocess
import sys

# Windows consoles default to cp1252.  Every print in the model is ASCII, so
# this is for what the source does not control: tqdm's bars, a traceback
# quoting a non-ASCII path, data reaching stdout.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# Windows has no fork, so every worker of the pool imports `spacemission.calc`
# and would replay its banners, 60 lines each, into the run log an application
# parses.  The parent sets ASTEROID_PIPELINE_WORKER before it makes the pool.
# "silenced" rather than cleared: economicspace's own `_runtime` has the same
# block, and whichever is imported second must do nothing.  stderr is left
# alone, so a worker that dies still says so.
if os.environ.get("ASTEROID_PIPELINE_WORKER") == "1":
    os.environ["ASTEROID_PIPELINE_WORKER"] = "silenced"
    sys.stdout = open(os.devnull, "w", encoding="utf-8")

# ./asteroid_pipeline under the working directory, or wherever
# ASTEROID_PIPELINE_OUTPUT_DIR says.  Read once.  economicspace computes the
# same rule for Stages 1 to 3 and refuses to start if the two differ.
DEFAULT_OUTPUT_DIR = (os.environ.get("ASTEROID_PIPELINE_OUTPUT_DIR")
                      or os.path.join(os.getcwd(), "asteroid_pipeline"))

# The spacevalue whose cargo valuation this model was measured with.  Typed in
# pyproject.toml, requirements-rust.txt and rust/es_core/Cargo.toml as well;
# check_docs.py holds the four together.
SPACEVALUE_TAG = "v0.10.1"

_owner = None
_commit = None


def register(owner, commit):
    """An application introduces itself.

    `owner(name)` is its module for "catalog", "mineral_value" or
    "transportation", or None while it is not imported; `stamp_check` compares
    the tables on disk with it.  `commit()` is {"commit", "dirty"} for the
    application's own checkout, which a result's manifest names.
    """
    global _owner, _commit
    _owner, _commit = owner, commit


def owner(name):
    """The application's module that writes this stage's table, or None."""
    return _owner(name) if _owner else None


def application_commit():
    """The application's {"commit", "dirty"}, or None when there is none."""
    return _commit() if _commit else None


def require():
    """Refuse any spacevalue but the pinned one.

    `spacevalue.cargo` decides what a hold is worth, so another release is
    another model.  The version is read off the copy that imports, and the
    revision off pip's record of the install, because `__version__` moves only
    on a release and a branch past the tag still reports the tag's.
    """
    import spacevalue
    fix = ("pip install --force-reinstall --no-deps "
           "git+https://github.com/loggger101/spacevalue@" + SPACEVALUE_TAG)
    if spacevalue.__version__ != SPACEVALUE_TAG[1:]:
        raise RuntimeError("spacevalue %s is installed and spacemission needs %s.  Run:  %s"
                           % (spacevalue.__version__, SPACEVALUE_TAG, fix))
    revision = _pip_record("spacevalue").get("vcs_info", {}).get("requested_revision")
    if revision not in (None, SPACEVALUE_TAG):
        raise RuntimeError("spacevalue was installed from %r and spacemission needs %s.  Run:  %s"
                           % (revision, SPACEVALUE_TAG, fix))


def _pip_record(name):
    """pip's direct_url.json for `name`: {} for an install without one."""
    try:
        return json.loads(metadata.distribution(name).read_text("direct_url.json") or "{}")
    except metadata.PackageNotFoundError:
        return {}


def _checkout():
    """The checkout this engine runs from, or None for an installed copy."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return root if os.path.exists(os.path.join(root, ".git")) else None


def another_commit(name):
    """How `name`, built from this repository too, is another commit's: a
    phrase naming both, or None.

    Installing a new spacemission leaves es_core as it was, and a build from
    another tag can have the interface this one expects.  Only two installs
    from git can be compared; a wheel built by hand, and a checkout, cannot.
    """
    ours, theirs = (_pip_record(n).get("vcs_info", {}) for n in ("spacemission", name))
    commits = [r.get("commit_id") for r in (ours, theirs)]
    if _checkout() or None in commits or commits[0] == commits[1]:
        return None
    ours, theirs = ("%s (%s)" % (r.get("requested_revision") or "a commit", r["commit_id"][:7])
                    for r in (ours, theirs))
    return "the installed %s was built from %s and spacemission is %s" % (name, theirs, ours)


def source():
    """{"commit", "dirty"} of this engine; None values when nothing records it.

    A checkout answers from git, an installed copy with the commit pip
    installed it from; nothing here looks for an edit to an installed file.
    """
    root = _checkout()
    if root is None:
        commit = _pip_record("spacemission").get("vcs_info", {}).get("commit_id")
        return {"commit": commit, "dirty": None}

    def git(*args):
        """One git command in this checkout; its stdout, stripped."""
        return subprocess.run(["git", "-C", root] + list(args),
                              capture_output=True, text=True, timeout=20,
                              check=True).stdout.strip()

    try:
        return {"commit": git("rev-parse", "HEAD"),
                "dirty": bool(git("status", "--porcelain", "--untracked-files=no"))}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "dirty": None}
