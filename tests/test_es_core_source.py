# -*- coding: utf-8 -*-
"""Which Rust an es_core was built from: rust/es_core/source_id.py, and the two
constants it keeps in spacemission/__init__.py.

That Rust works out the same fingerprint is not here, since most of these runs
have no es_core: rust.yml asks it of each file it tests.
"""
import os
import re
import shutil
import subprocess
import sys

import pytest

import spacemission

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRATE = os.path.join(REPO, "rust", "es_core")
sys.path.insert(0, CRATE)

import source_id  # noqa: E402

READ = ["Cargo.lock", "Cargo.toml", "build.rs", "pyproject.toml", "src/lib.rs", "src/cargo.rs"]


@pytest.fixture
def copy(tmp_path):
    """The crate and the package's `__init__.py`, free to be edited."""
    shutil.copytree(CRATE, tmp_path / "rust" / "es_core", ignore=shutil.ignore_patterns(
        "__pycache__", "target", "dist*", "gate"))
    (tmp_path / "spacemission").mkdir()
    shutil.copy(os.path.join(REPO, "spacemission", "__init__.py"), tmp_path / "spacemission")
    return tmp_path


def run(root, *args, **env):
    """source_id.py of that copy: (exit code, what it said)."""
    done = subprocess.run([sys.executable, str(root / "rust" / "es_core" / "source_id.py"), *args],
                          capture_output=True, text=True, env=dict(os.environ, **env))
    return done.returncode, done.stdout + done.stderr


def test_the_constants_are_this_checkouts():
    """After an edit to the Rust: python rust/es_core/source_id.py --write"""
    assert spacemission.ES_CORE_VERSION == source_id.version(CRATE)
    assert spacemission.ES_CORE_SOURCE == source_id.fingerprint(CRATE)


@pytest.mark.parametrize("name", READ)
def test_one_byte_of_any_file_is_another_source(copy, name):
    crate = copy / "rust" / "es_core"
    before = source_id.fingerprint(crate)
    with open(crate / name, "ab") as fh:
        fh.write(b" ")
    assert source_id.fingerprint(crate) != before


def test_a_file_that_comes_goes_or_is_renamed_is_another_source(copy):
    crate = copy / "rust" / "es_core"
    seen = {source_id.fingerprint(crate)}
    (crate / "src" / "extra.rs").write_bytes(b"")
    seen.add(source_id.fingerprint(crate))
    (crate / "src" / "extra.rs").rename(crate / "src" / "other.rs")
    seen.add(source_id.fingerprint(crate))
    assert len(seen) == 3


def test_line_endings_and_the_files_beside_it_are_not_the_source(copy):
    """git gives Windows and Linux the same file with different ends."""
    crate = copy / "rust" / "es_core"
    before = source_id.fingerprint(crate)
    for name in READ:
        text = (crate / name).read_bytes().replace(b"\r\n", b"\n")
        (crate / name).write_bytes(text.replace(b"\n", b"\r\n"))
    (crate / "README.md").write_text("other words\n")
    assert source_id.fingerprint(crate) == before


@pytest.mark.parametrize("stray", ["src/part/deep.rs", "src/notes.txt"])
def test_what_would_go_unread_is_refused(copy, stray):
    """Rust would compile a module in a folder of its own, and nothing here read it."""
    path = copy / "rust" / "es_core" / stray
    path.parent.mkdir(exist_ok=True)
    path.write_text("")
    with pytest.raises(ValueError, match=stray.split("/")[1]):
        source_id.fingerprint(copy / "rust" / "es_core")


def test_write_brings_the_version_and_both_constants_up_to_date(copy):
    crate, init = copy / "rust" / "es_core", copy / "spacemission" / "__init__.py"
    toml = (crate / "Cargo.toml").read_text(encoding="utf-8")
    now = 'version = "%s"' % source_id.version(crate)
    assert toml.count("\n" + now + "\n") == 1
    (crate / "Cargo.toml").write_text(toml.replace(now, 'version = "7.8.9"'), encoding="utf-8")
    code, said = run(copy, "--write")
    assert code == 0, said
    assert re.search(r'^name = "es_core"\nversion = "7\.8\.9"$',
                     (crate / "Cargo.lock").read_text(encoding="utf-8"), re.M)
    text = init.read_text(encoding="utf-8")
    assert '\nES_CORE_VERSION = "7.8.9"\n' in text
    assert '\nES_CORE_SOURCE = "%s"\n' % source_id.fingerprint(crate) in text
    assert '__version__ = "%s"' % spacemission.__version__ in text
    assert run(copy, "--version") == (0, "7.8.9\n")
    once = init.read_bytes()
    assert run(copy, "--write")[0] == 0 and init.read_bytes() == once


@pytest.mark.parametrize("module, code, says", [
    ("SOURCE = '%s'", 0, "built from this Rust"),
    ("SOURCE = '0123456789abcdef'", 1, "--write"),
    ("", 1, "--write")])
def test_the_installed_build_is_held_to_these_files(copy, tmp_path, module, code, says):
    (tmp_path / "stub").mkdir()
    source = source_id.fingerprint(copy / "rust" / "es_core")
    (tmp_path / "stub" / "es_core.py").write_text(
        "__version__ = '1.0.0'\n" + (module % source if "%s" in module else module) + "\n")
    got, said = run(copy, "--installed", PYTHONPATH=str(tmp_path / "stub"))
    assert got == code and says in said
