# -*- coding: utf-8 -*-
"""checks/install_prices.py: one destination's table out of the cached release."""
import hashlib
import json

import pytest

from checks import install_prices

TAG = "prices-2026-01-01"


@pytest.fixture
def folder(tmp_path):
    """An inputs folder holding a release of two destinations, leo installed."""
    release = tmp_path / "mineral_value" / TAG
    release.mkdir(parents=True)
    files = {}
    for dest in ("leo", "mars_surface"):
        text = ("name,delivery_destination\r\nIron,%s\r\n" % dest).encode()
        name = "mineral_value_catalog.%s.csv" % dest
        (release / name).write_bytes(text)
        files[name] = {"destination": dest, "rows": 1, "bytes": len(text),
                       "sha256": hashlib.sha256(text).hexdigest()}
    (release / "manifest.json").write_text(json.dumps(
        {"release_tag": TAG, "files": files}), encoding="utf-8")
    (tmp_path / "mineral_value_catalog.csv").write_bytes(
        (release / "mineral_value_catalog.leo.csv").read_bytes())
    (tmp_path / "mineral_value_manifest.json").write_text(json.dumps(
        {"release_tag": TAG, "catalog_date": "2026-01-01",
         **files["mineral_value_catalog.leo.csv"]}), encoding="utf-8")
    return tmp_path


def test_the_table_and_its_manifest_change_together(folder):
    assert install_prices.main([str(folder), "mars_surface"]) == 0
    assert b"mars_surface" in (folder / "mineral_value_catalog.csv").read_bytes()
    said = json.loads((folder / "mineral_value_manifest.json").read_text())
    assert said["destination"] == "mars_surface"
    assert said["catalog_date"] == "2026-01-01"
    assert said["sha256"] == hashlib.sha256(
        (folder / "mineral_value_catalog.csv").read_bytes()).hexdigest()


def test_a_table_that_is_not_the_releases_is_refused(folder, capsys):
    path = folder / "mineral_value" / TAG / "mineral_value_catalog.mars_surface.csv"
    path.write_bytes(path.read_bytes() + b"x")
    before = (folder / "mineral_value_catalog.csv").read_bytes()
    assert install_prices.main([str(folder), "mars_surface"]) == 2
    assert "sha256" in capsys.readouterr().out
    assert (folder / "mineral_value_catalog.csv").read_bytes() == before


def test_a_destination_the_release_lacks_is_refused(folder, capsys):
    assert install_prices.main([str(folder), "pluto"]) == 2
    assert "pluto" in capsys.readouterr().out


def test_a_checkouts_own_folder_is_refused(folder, capsys):
    live = folder / "economicspace" / "asteroid_pipeline"
    live.mkdir(parents=True)
    (live.parent / "master.py").write_text("")
    assert install_prices.main([str(live), "leo"]) == 2
    assert "economicspace" in capsys.readouterr().out
