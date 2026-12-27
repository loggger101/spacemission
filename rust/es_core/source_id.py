# -*- coding: utf-8 -*-
"""Which Rust is this?  The version and the fingerprint of es_core's source.

    python rust/es_core/source_id.py               both, of this checkout
    python rust/es_core/source_id.py --version     the version alone
    python rust/es_core/source_id.py --write       after an edit to the Rust: put
                                                   both where the model reads them
    python rust/es_core/source_id.py --installed   exit 1 unless the es_core that
                                                   imports was built from these files

es_core has a version and releases of its own, so that a release of the model alone
needs no new one.  A version says which file to download; it does not say what is in
one built by hand, so each build also has the fingerprint of its source compiled in
(build.rs, `es_core.SOURCE`), and the model uses the one it names in
`spacemission.ES_CORE_SOURCE` and no other.

It is FNV-1a, 64 bits, over `BESIDE` and every `src/*.rs` in the order of their
names: the name, a zero byte, the content without its carriage returns, a zero byte.
It is there to tell sources apart, not to stop anybody forging one; a download is
held to its sha256.  Standard library only.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BESIDE = ("Cargo.lock", "Cargo.toml", "build.rs", "pyproject.toml")


def _files(folder):
    """The names the fingerprint covers, in order; a ValueError for a stray one."""
    src = os.path.join(folder, "src")
    for name in os.listdir(src):
        if not (name.endswith(".rs") and os.path.isfile(os.path.join(src, name))):
            raise ValueError("src/%s: only .rs files, and no folder, are part of the "
                             "fingerprint" % name)
    return sorted([*BESIDE, *("src/" + name for name in os.listdir(src))])


def fingerprint(folder=HERE):
    """What `es_core.SOURCE` is in a build of the crate in `folder`."""
    total = 0xCBF29CE484222325
    for name in _files(folder):
        with open(os.path.join(folder, name), "rb") as fh:
            text = fh.read().replace(b"\r", b"")
        for byte in name.encode() + b"\0" + text + b"\0":
            total = (total ^ byte) * 0x100000001B3 & 0xFFFFFFFFFFFFFFFF
    return "%016x" % total


def version(folder=HERE):
    """The version in the crate's Cargo.toml."""
    with open(os.path.join(folder, "Cargo.toml"), encoding="utf-8") as fh:
        return re.search(r'^version = "([^"]+)"$', fh.read(), re.M).group(1)


def _put(path, pattern, value):
    """Set the one quoted value that `pattern` finds in a file, and nothing else."""
    with open(path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    new, n = re.subn(pattern, lambda found: found.group(1) + value + '"', text, flags=re.M)
    if n != 1:
        raise ValueError("%s: %d places match %s" % (path, n, pattern))
    if new != text:
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(new)


def write(folder=HERE):
    """Cargo.toml's version into Cargo.lock, then both constants into the package."""
    _put(os.path.join(folder, "Cargo.lock"), r'^(name = "es_core"\r?\nversion = ")[^"]*"',
         version(folder))
    init = os.path.join(folder, "..", "..", "spacemission", "__init__.py")
    _put(init, r'^(ES_CORE_VERSION = ")[^"]*"', version(folder))
    _put(init, r'^(ES_CORE_SOURCE = ")[^"]*"', fingerprint(folder))


def installed_problem():
    """Why the es_core that imports was not built from these files, or None."""
    import es_core
    have, want = getattr(es_core, "SOURCE", "none"), fingerprint()
    if have == want:
        return None
    return ("es_core %s was built from other Rust than this checkout's (%s, and these files "
            "are %s).  If the Rust changed, it needs a version that is not published yet: "
            "raise it in rust/es_core/Cargo.toml, then run  python rust/es_core/source_id.py "
            "--write" % (getattr(es_core, "__version__", "of before 0.2.0"), have, want))


def main(argv):
    """The command line above."""
    if argv == ["--version"]:
        print(version())
    elif argv == ["--installed"]:
        problem = installed_problem()
        if problem:
            return problem
        print("the installed es_core was built from this Rust, %s" % fingerprint())
    elif argv in ([], ["--write"]):
        if argv:
            write()
        print("es_core %s, source %s" % (version(), fingerprint()))
    else:
        return __doc__
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
