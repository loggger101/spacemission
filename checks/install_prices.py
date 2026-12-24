# -*- coding: utf-8 -*-
"""Make a folder of inputs price another destination, without a stage.

    py checks/install_prices.py FOLDER DESTINATION

economicspace's Stage 2 keeps the whole price release it installed from under
`FOLDER/mineral_value/<release>/`.  This copies DESTINATION's table out of it,
as Stage 2 would, and its line of the manifest with it.  For the scratch
copies the gate works in: a checkout's own `asteroid_pipeline` is refused.
"""
import argparse
import hashlib
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

import stage4  # noqa: E402

TABLE = "mineral_value_catalog.csv"
MANIFEST = "mineral_value_manifest.json"


def install(folder: str, dest: str) -> str:
    """Put `dest`'s table and manifest into `folder`; returns why not, or ''."""
    folder = os.path.abspath(folder)
    if stage4.live_folder(folder):
        return "%s is an economicspace checkout's own; work in a copy" % folder
    with open(os.path.join(folder, MANIFEST), encoding="utf-8") as fh:
        installed = json.load(fh)
    release = os.path.join(folder, "mineral_value", installed["release_tag"])
    with open(os.path.join(release, "manifest.json"), encoding="utf-8") as fh:
        files = json.load(fh)["files"]
    name = "mineral_value_catalog.%s.csv" % dest
    if name not in files:
        return "%s prices no %s" % (installed["release_tag"], dest)
    with open(os.path.join(release, name), "rb") as fh:
        table = fh.read()
    if hashlib.sha256(table).hexdigest() != files[name]["sha256"]:
        return "%s does not have the sha256 its manifest gives" % name
    installed.update(files[name])
    for path, data in ((TABLE, table),
                       (MANIFEST, json.dumps(installed, indent=2).encode())):
        with open(os.path.join(folder, path), "wb") as fh:
            fh.write(data)
    return ""


def main(argv=None) -> int:
    """0 with the table installed, 2 refused."""
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("folder")
    p.add_argument("destination")
    a = p.parse_args(argv)
    why = install(a.folder, a.destination)
    print(why or "%s now prices %s" % (a.folder, a.destination))
    return 2 if why else 0


if __name__ == "__main__":
    raise SystemExit(main())
