# Changelog

Two numbers, and they mean different things:

    pipeline_version            the MODEL, stamped into every row it writes
    spacemission.__version__    the PACKAGE release, what an application pins

A change that moves any number a run produces moves the model's stamp. A new
stamp is not evidence that a number moved. A package release that moves neither
the stamp nor a number says so.

calc 1.50.0 and everything before it is in economicspace's
[versions.md](https://github.com/loggger101/economicspace/blob/notes-v1.105.0/versions.md):
the releases with the measurement behind each, and the config fields and output
columns every stamp added, which is what says whether an archived CSV can
answer a question.

## 0.1.1 - 2026-12-25

**A new install reads its tables the way the recorded numbers were measured.**
calc stays `1.50.0`: the package's Python is 0.1.0's but for two comments and
the version, and the Rust is 0.1.0's, so no number, column or default moves.


- `stage4.py` refuses an economicspace checkout's live folder in whatever case
  it is typed; on Windows another case opens the same folder. The package's
  code is as it was at 0.1.0.
- Links to economicspace's older release notes and its LESSONS.md open them at
  its tag `notes-v1.105.0`, where they stay whole.
- MODEL.md no longer says the downleg from Mars exceeds every price on Earth:
  it exceeds platinum's, not gold's, rhodium's or iridium's. No number moves.
- MODEL.md's table of what a kilogram sells for is at the pinned prices; it had
  mixed three dates. Platinum is now worth nothing on the Moon as well as at
  Mars. `check_docs.py` has a new check, `prices`, that derives every cell.
- The log of the run behind calc.py's measured wall clocks came from
  economicspace, into `runtimes/`, and `check_docs.py` has a new check,
  `runtimes`, that holds every one of them to it. economicspace's checker read
  four of them, and only after a repin.
- README has the guide to `profitability_catalog.csv` that was in
  economicspace's, and says which cost columns are already sums of others:
  adding up every one counted the hardware twice. `check_docs.py` has a new
  check, `columns`, that holds every column it names to calc.py. A test holds
  the progress line to what economicspace's dashboard reads.
- The package asks for pandas below 3.1, whose CSV reader moves the last digits
  of a run. 0.1.0 names no limit, so installed on its own it takes the newest.
- samebytes v0.6.0, whose host check asks how pandas reads a decimal: v0.5.0
  said a pandas 3.1 host matched. `platform_reference.json` is recorded again
  with the new answer, on one host and the lock file's packages; every earlier
  one is as it was. An arm64 Mac differs on it whatever the pandas, so runs
  there are compared with a tolerance.

## 0.1.0 - 2026-12-24

**The model leaves economicspace**, with the Rust engine, the harnesses that
check them and the documents that describe them. calc stays `1.50.0`: no
number, column or default changed.

- `modules/calc.py` is `spacemission/calc.py`. economicspace's `modules.calc`
  is this module, so every name read or set there still works.
- What it took from economicspace's `modules/_runtime.py` is
  `spacemission/_runtime.py`. It installs nothing: another spacevalue than the
  pinned one is refused, with the command that fixes it.
- An application names itself with `register()`. economicspace does, and the
  tables' stamps are compared with the modules that wrote them as before.
- New: `stage4.py`, which runs the model from here on tables economicspace's
  Stages 1 to 3 wrote, with the flags of its `run_pipeline.py`.
- New: `checks/install_prices.py`, which makes a folder price another
  destination without running a stage.
- `verify.py` keeps its check numbers. Check 6 recomputes a Stage 2 table, so
  it stayed in economicspace as `verify_stage2.py`.
- A result's manifest names the engine's commit as well as the application's.
- An `es_core` that pip built from another commit than the model's is not used,
  and the message names both. Until now only its interface was compared, so a
  build left behind by an earlier release could have run without a word.
- `rust/es_core/bitsame.py`, the rule every comparison of Rust with Python
  uses, is stricter. It took `{1: x}` for `{1.0: x}`, `{0.0: x}` for
  `{-0.0: x}`, `{1}` for `{1.0}` and a date for another with the same count in
  another unit, and it raised on an array. Each is in its self-check now.
