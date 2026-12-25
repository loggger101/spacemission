"""tree_check and platform_check: samebytes' checks, bound to this repository."""
import importlib
import json
import os
import re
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
    with open(os.path.join(HERE, "requirements-verify.txt"), encoding="utf-8") as fh:
        pin = re.search(r"^samebytes @ \S+@(v[\d.]+)$", fh.read(), re.M).group(1)
    said = str(stop.value)
    assert "0.4.0" in said and pin in said and "requirements-verify.txt" in said


def test_the_platform_reference_is_the_models(capsys):
    """The recorded host is the one the published numbers were made on."""
    import platform_check
    from samebytes import parity
    with open(platform_check.REFERENCE, encoding="utf-8") as fh:
        reference = json.load(fh)
    assert reference["host"]["numpy"] == "2.5.2"
    # A probe the file has no answer for would never match, on any host.
    assert set(reference) == set(parity.collect())
    assert platform_check.main([]) in (0, 1)
    assert "libm" in capsys.readouterr().out
