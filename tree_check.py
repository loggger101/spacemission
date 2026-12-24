# -*- coding: utf-8 -*-
"""Does the working tree contain the bytes git says it contains?

`samebytes.tree`, bound to this repository.  A synced folder can serve stale
or absent bytes while `git status` stays clean, and only a content hash sees
it; that module's docstring has the account.

    python tree_check.py      exit 0 verified, 1 a finding, 2 skipped

Every harness here calls `assert_tree()` before it reads anything.
"""
import os
import re

import samebytes
from samebytes import tree as _tree

REPO = os.path.dirname(os.path.abspath(__file__))


def require_samebytes():
    """Refuse any samebytes but the one requirements-verify.txt pins: another
    release may compare another way and still print a verdict."""
    with open(os.path.join(REPO, "requirements-verify.txt"), encoding="utf-8") as fh:
        pin = re.search(r"^samebytes @ git\+\S+@(v[\d.]+)$", fh.read(), re.M).group(1)
    if samebytes.__version__ != pin[1:]:
        raise SystemExit("samebytes %s is installed and this repository needs %s.  Run:  "
                         "pip install --force-reinstall --no-deps -r requirements-verify.txt"
                         % (samebytes.__version__, pin))


require_samebytes()


def verify_tree():
    """(findings, files verified, skip reason) for this repository."""
    return _tree.verify_tree(REPO)


def assert_tree(label=""):
    """Print this repository's one-line verdict; False only on a real finding."""
    return _tree.assert_tree(REPO, label)


if __name__ == "__main__":
    raise SystemExit(_tree.main(REPO))
