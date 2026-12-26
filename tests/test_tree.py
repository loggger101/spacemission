# -*- coding: utf-8 -*-
"""The repository's own files: what a clone puts on disk is what git holds."""
import os
import subprocess

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.mark.skipif(not os.path.exists(os.path.join(REPO, ".git")),
                    reason="an unpacked copy has no index to ask")
def test_no_clone_can_change_a_line_ending():
    """Windows' git rewrites every file .gitattributes does not name, and
    tree_check.py then says the tree is not verified.  One file stored with
    CRLF did that in a fresh clone (2026-12-24).  A file it is told to leave
    alone (`-text`, the price tables) may hold any ending."""
    said = subprocess.run(["git", "-C", REPO, "ls-files", "--eol"],
                          capture_output=True, text=True, check=True).stdout
    assert said
    loose = [line for line in said.splitlines()
             if "attr/-text" not in line and not line.startswith("i/-text")]
    assert [line for line in loose
            if "eol=" not in line.split("attr/", 1)[1].split("\t")[0]] == []
    assert [line for line in loose if line.split()[0] in ("i/crlf", "i/mixed")] == []


@pytest.mark.skipif(not os.path.exists(os.path.join(REPO, ".git")),
                    reason="an unpacked copy has no index to ask")
def test_git_would_run_the_hooks():
    """On Linux git skips a hook without the executable bit, and says nothing
    to most people.  Windows cannot see the bit, so the index is asked."""
    said = subprocess.run(["git", "-C", REPO, "ls-files", "-s", ".githooks"],
                          capture_output=True, text=True, check=True).stdout
    modes = {line.split("\t")[1]: line.split()[0] for line in said.splitlines()}
    assert modes and set(modes.values()) == {"100755"}
