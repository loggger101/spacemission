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


def _installed(runtime, monkeypatch, **commits):
    """pip's records say each package was installed from this (tag, commit)."""
    monkeypatch.setattr(runtime, "_checkout", lambda: None)
    monkeypatch.setattr(runtime, "_pip_record", lambda name: (
        {"vcs_info": dict(zip(("requested_revision", "commit_id"), commits[name]))}
        if name in commits else {}))


@pytest.mark.parametrize("engine, crate, named", [
    (("v0.2.0", "b" * 40), ("v0.1.0", "a" * 40), ["v0.1.0", "v0.2.0"]),
    (("v0.1.0", "a" * 40), ("main", "b" * 40), ["main", "v0.1.0"]),
    (("v0.1.0", "b" * 40), ("v0.1.0", "a" * 40), ["aaaaaaa", "bbbbbbb"]),
    (("v0.2.0", "a" * 40), ("v0.1.0", "a" * 40), None),
])
def test_a_crate_from_another_commit_is_named(runtime, monkeypatch, engine, crate, named):
    _installed(runtime, monkeypatch, spacemission=engine, es_core=crate)
    said = runtime.another_commit("es_core")
    assert (said is None) if named is None else all(tag in said for tag in named)


def test_a_crate_nobody_can_compare_is_left_alone(runtime, monkeypatch):
    """A wheel built here, and a model run from its checkout."""
    _installed(runtime, monkeypatch, spacemission=("v0.2.0", "b" * 40))
    assert runtime.another_commit("es_core") is None
    _installed(runtime, monkeypatch, es_core=("v0.1.0", "a" * 40))
    assert runtime.another_commit("es_core") is None
    _installed(runtime, monkeypatch, spacemission=("v0.2.0", "b" * 40),
               es_core=("v0.1.0", "a" * 40))
    monkeypatch.setattr(runtime, "_checkout", lambda: HERE)
    assert runtime.another_commit("es_core") is None


def test_a_stale_es_core_is_not_used(runtime, monkeypatch):
    """Its interface can still match: only its commit says it is another model's."""
    import spacemission.calc as calc
    _installed(runtime, monkeypatch, spacemission=("v0.2.0", "b" * 40),
               es_core=("v0.1.0", "a" * 40))
    monkeypatch.setitem(sys.modules, "es_core",
                        types.SimpleNamespace(planted_defect=lambda: False))
    monkeypatch.setenv("ECONOMICSPACE_RUST", "auto")
    crate, _, status = calc._load_rust()
    assert crate is None
    assert "v0.1.0" in status and "v0.2.0" in status and "--force-reinstall" in status
    monkeypatch.setenv("ECONOMICSPACE_RUST", "1")
    with pytest.raises(RuntimeError, match="v0.1.0.*v0.2.0"):
        calc._load_rust()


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
