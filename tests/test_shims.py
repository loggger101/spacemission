"""tree_check and platform_check: samebytes' checks, bound to this repository."""
import importlib
import json
import os
import sys

import pytest
import samebytes

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_the_tree_check_reads_this_repository(monkeypatch):
    """Bound to the folder the file is in, wherever it is run from."""
    monkeypatch.chdir(os.path.dirname(HERE))
    import tree_check
    findings, files, skipped = tree_check.verify_tree()
    assert not skipped and files > 60


@pytest.mark.parametrize("name", ["tree_check", "platform_check"])
def test_another_samebytes_is_refused(name, monkeypatch):
    """A check that compared runs another way would still print a verdict."""
    monkeypatch.setattr(samebytes, "__version__", "0.4.0")
    monkeypatch.delitem(sys.modules, name, raising=False)
    with pytest.raises(SystemExit) as stop:
        importlib.import_module(name)
    said = str(stop.value)
    assert "0.4.0" in said and "v0.5.0" in said and "requirements-verify.txt" in said


def test_the_platform_reference_is_the_models(capsys):
    """The recorded host is the one the published numbers were made on."""
    import platform_check
    with open(platform_check.REFERENCE, encoding="utf-8") as fh:
        assert json.load(fh)["host"]["numpy"] == "2.5.2"
    assert platform_check.main([]) in (0, 1)
    assert "libm" in capsys.readouterr().out
