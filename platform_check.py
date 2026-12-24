# -*- coding: utf-8 -*-
"""Is THIS host able to reproduce the recorded hashes?  Answers in ~10 seconds.

`samebytes.parity`, bound to this repository's reference.  `math.exp` and
numpy's kernels are not required to be correctly rounded, so two hosts can
disagree in the last bit with nothing wrong; what each probe measures is that
module's docstring.

    python platform_check.py --record     # on the reference host, once
    python platform_check.py              # on the new host: compare and report

Exit codes: 0 all probes match, 1 a probe differs, 2 the reference is missing.
Everything runs under the `__main__` guard: the spawn probe starts a pool, and
a spawned worker re-imports this file.
"""
import os
import sys

from samebytes import parity

import tree_check

REFERENCE = os.path.join(tree_check.REPO, "platform_reference.json")
_PY = "py" if os.name == "nt" else os.path.basename(sys.executable)
HINTS = {
    "rebaseline": "%s verify.py baseline" % _PY,
    "record": "%s platform_check.py --record" % _PY,
    "record_missing": "python platform_check.py --record",
    "traps_doc": "CLAUDE.md",
    "hashes_doc": "economicspace's versions.md",
}
tree_check.require_samebytes()


def main(argv=None):
    """Record or check this host."""
    return parity.main(argv, reference=REFERENCE, hints=HINTS)


if __name__ == "__main__":
    sys.exit(main())
