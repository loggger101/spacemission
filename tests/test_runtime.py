"""What the engine asks of the process it is imported into."""
import os
import subprocess
import sys
import types

import pytest

import spacemission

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


def test_the_model_needs_no_other_package_of_the_family():
    """numpy and pandas are all a run imports: a repin elsewhere cannot stop it."""
    code, said, err = child("import sys, spacemission.calc; print(sorted({m.split('.')[0] for m in"
                            " sys.modules} & {'spacevalue', 'spacecost', 'samebytes'}))",
                            ECONOMICSPACE_RUST="0")
    assert code == 0, err
    assert said.strip().endswith("[]"), said


def _crate(**changed):
    """An es_core as the model wants it, but for what is `changed`; None leaves it out."""
    says = {"planted_defect": lambda: False, "built_from": lambda: "a" * 40,
            "__version__": spacemission.ES_CORE_VERSION,
            "SOURCE": spacemission.ES_CORE_SOURCE, **changed}
    return types.SimpleNamespace(**{name: is_ for name, is_ in says.items() if is_ is not None})


@pytest.mark.parametrize("at", [None, HERE], ids=["installed", "checkout"])
@pytest.mark.parametrize("commit", ["a" * 40, "b" * 40, None])
def test_a_build_of_this_rust_is_used_whatever_commit_it_is_from(
        runtime, monkeypatch, at, commit):
    """One engine serves every release of the model that did not change the Rust."""
    monkeypatch.setattr(runtime, "_checkout", lambda: at)
    assert runtime.another_build(_crate(built_from=lambda: commit)) is None


@pytest.mark.parametrize("changed, named", [
    ({"SOURCE": "0123456789abcdef"}, "0123456789abcdef"),   # its version is right
    ({"SOURCE": "0123456789abcdef", "__version__": "1.0.7"}, "1.0.7"),
    ({"SOURCE": None, "__version__": "0.4.1"}, "0.4.1"),    # the last with no fingerprint
    ({"SOURCE": None, "__version__": None, "built_from": None}, "before 0.2.0")])
@pytest.mark.parametrize("at", [None, HERE], ids=["installed", "checkout"])
def test_a_build_of_other_rust_is_named_with_the_one_wanted(
        runtime, monkeypatch, at, changed, named):
    monkeypatch.setattr(runtime, "_checkout", lambda: at)
    said = runtime.another_build(_crate(**changed))
    assert named in said and spacemission.ES_CORE_VERSION in said
    assert spacemission.ES_CORE_SOURCE in said
    # Only somebody with the checkout can have changed the Rust.
    assert ("source_id.py --write" in said) == (at is not None)


def test_a_stale_es_core_is_not_used(runtime, monkeypatch):
    """Its interface can still match: only its source says it is another model's."""
    import spacemission.calc as calc
    monkeypatch.setitem(sys.modules, "es_core", _crate(SOURCE="0123456789abcdef"))
    monkeypatch.setenv("ECONOMICSPACE_RUST", "auto")
    crate, status = calc._load_rust()
    assert crate is None
    assert "0123456789abcdef" in status and "--force-reinstall" in status
    monkeypatch.setenv("ECONOMICSPACE_RUST", "1")
    with pytest.raises(RuntimeError, match="0123456789abcdef"):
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
