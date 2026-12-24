"""What the engine asks of the process it is imported into."""
import json
import os
import subprocess
import sys
import types

import pytest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def child(code, cwd=HERE, **env):
    """`code` in a fresh interpreter that can import this checkout; (exit code, output)."""
    full = dict(os.environ, PYTHONPATH=HERE, PYTHONIOENCODING="utf-8")
    for name in ("ASTEROID_PIPELINE_OUTPUT_DIR", "ASTEROID_PIPELINE_WORKER"):
        full.pop(name, None)
    full.update(env)
    done = subprocess.run([sys.executable, "-c", code], cwd=cwd, env=full,
                          capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout, done.stderr


@pytest.fixture
def runtime(monkeypatch):
    """The module, with nothing registered, put back as it was afterwards."""
    from spacemission import _runtime
    monkeypatch.setattr(_runtime, "_owner", None)
    monkeypatch.setattr(_runtime, "_commit", None)
    return _runtime


def test_default_folder_follows_the_variable_then_the_current_folder(tmp_path):
    """The rule economicspace's own `_runtime` has."""
    ask = "from spacemission import _runtime; print(_runtime.DEFAULT_OUTPUT_DIR)"
    _, said, _ = child(ask, cwd=str(tmp_path))
    assert os.path.samefile(os.path.dirname(said.strip()), tmp_path)
    assert os.path.basename(said.strip()) == "asteroid_pipeline"
    _, said, _ = child(ask, ASTEROID_PIPELINE_OUTPUT_DIR="elsewhere")
    assert said.strip() == "elsewhere"


def test_nothing_is_registered_until_an_application_does(runtime):
    """An engine on its own has no Stages 1 to 3 and no application's commit."""
    assert runtime.owner("catalog") is None
    assert runtime.application_commit() is None


def test_register_answers_by_name(runtime):
    """A stage module by its name, asked for each time, and the commit."""
    loaded = {}
    runtime.register(loaded.get, lambda: {"commit": "abc", "dirty": False})
    assert runtime.owner("catalog") is None
    loaded["catalog"] = types.SimpleNamespace(CONFIG="its config")
    assert runtime.owner("catalog").CONFIG == "its config"
    assert runtime.application_commit() == {"commit": "abc", "dirty": False}


def test_another_spacevalue_is_refused_with_both_versions(runtime, monkeypatch):
    """The cargo valuation is spacevalue's, so another release is another model."""
    import spacevalue
    runtime.require()
    monkeypatch.setattr(spacevalue, "__version__", "0.0.7")
    with pytest.raises(RuntimeError) as refused:
        runtime.require()
    assert "0.0.7" in str(refused.value) and runtime.SPACEVALUE_TAG in str(refused.value)


def test_a_spacevalue_from_another_revision_is_refused(runtime, monkeypatch):
    """`__version__` moves only on a release; pip's record says what was asked for."""
    class Installed:
        """pip's record of an install from a branch."""

        def read_text(self, name):
            """The one file that is read."""
            assert name == "direct_url.json"
            return json.dumps({"vcs_info": {"requested_revision": "main"}})

    monkeypatch.setattr(runtime.metadata, "distribution", lambda name: Installed())
    with pytest.raises(RuntimeError) as refused:
        runtime.require()
    assert "main" in str(refused.value) and runtime.SPACEVALUE_TAG in str(refused.value)


def test_a_worker_prints_nothing():
    """A pool would otherwise replay the banners into the run's log once each."""
    code, said, err = child("import spacemission.calc; print('here')",
                            ASTEROID_PIPELINE_WORKER="1", ECONOMICSPACE_RUST="0")
    assert (code, said) == (0, ""), err


def test_importing_the_package_imports_no_model():
    """`import spacemission` is how an application reads the version."""
    code, said, err = child("import sys, spacemission; print(spacemission.__version__,"
                            " 'spacemission.calc' in sys.modules, 'pandas' in sys.modules)")
    assert code == 0, err
    assert said.split()[1:] == ["False", "False"]
