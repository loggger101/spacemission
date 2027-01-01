#!/bin/bash
# The whole Rust gate, sequential.  Every step prints a STEP line and a
# RESULT line; the SUMMARY lists each step's exit code against what it must
# be (want 1 = the step must FAIL: a plant or a guard that must refuse).
#
#   bash rust/es_core/gate/make_workdir.sh WORKDIR      # once
#   bash rust/es_core/gate/gate_all.sh WORKDIR > WORKDIR/gate_all.log 2>&1
#
# WORKDIR is outside OneDrive.  Env: DEST (default cislunar; the work dir's
# Stage 2 table must be priced for it).  About 75 minutes on the reference
# host.  Run nothing else that reads the catalog meanwhile.
#
# It REINSTALLS es_core (good, planted, good again) into the current
# interpreter, and leaves the good build installed.
set -u
W="${1:?usage: gate_all.sh WORKDIR}"
W="$(cd "$W" && pwd)"
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
DEST="${DEST:-cislunar}"
OUT="$W/out"
# check 8 reads the work folder, not whichever checkout is beside this one
export ASTEROID_PIPELINE_OUTPUT_DIR="$OUT"
B="$W/wheels"
export PATH="$HOME/.cargo/bin:$PATH"
PY="python -X utf8"
declare -a RES

rec() {  # name want got
  RES+=("$1|$2|$3")
  echo "RESULT $1 want=$2 got=$3"
}

inst_es() { python -m pip install -q --force-reinstall --no-deps "$B/$1"/es_core-*.whl < /dev/null; }
SH="rust/es_core/shadow_rust.py"
BEN="--destination $DEST --beneficiated --search"
RAW="--destination $DEST --raw --search"
# The searches of calc 1.52.0 over sizes, off elsewhere: they fly the same frames
# again for each size, 17 times the work, and most steps price every one in Python.
SIZES="--rig-search --burn-search --load-search"
# the cislunar beneficiated winners a repair marks volume_fits = False (calc
# 1.49.16), which a stride almost never meets; the planted link needs them.  With
# ships of several launches (calc 1.52.0) none does without the programme search
# and 15 of the 20 do with it
UNFIT="2016 HQ19,2014 GF1,2013 UJ9,162695,280244,523667,2005 DD,279744,2021 UG3,25330,2025 NK497,2025 MU396,2025 MC403,2015 FQ561,2025 NG550,2016 GH370,2025 MD399,2012 DR32,7753,162913"
# cislunar bodies whose flown mission a repair it can do without would change,
# were that repair given the last one too (calc 1.50.0, `_may_finish`).  They
# depend on the search: calc 1.51.0's moved all eight of the first list off such
# a mission.  These eight, on three launchers, change with its two searches on
# and with them off; about 3% of a cislunar sample does.
OPTIONAL="109548,148964,209287,456267,877853,335690,38668,2025 PK3"
# three whose best mission, once its sizes are searched, has more pieces of hold than
# its weight has launches (calc 1.52.0); 9 of 300 cislunar leaders do, and no other
# frame prices a launch by its piece
LIGHT="2005 RK3,778852,225312"
# With the stage sized on the fuel flown (calc 1.52.0) the last repair almost
# never decides a mission: its planted aim moved 1 of 6,787 cislunar bodies and
# the optional one none.  Both are tested on the stage before that.
OLD_EP="--set size_ep_on_flown_load=False"

# The hold is refilled under a ceiling at one flat price past it, which is all that
# refill knows: the falling price of calc 1.52.0 refuses to run with it.
FLAT_HOLD="--set price_engineered_hold=False --set surplus_price_curve=False"

date; hostname
for f in "$OUT/asteroid_catalog.csv" "$W/cap_ben.pkl" "$W/cap_raw.pkl" "$W/cap_pro_cis.pkl" "$W/cap_pro_dials.pkl" "$W/cap_pro_mars.pkl"; do
  [ -f "$f" ] || { echo "missing $f: run make_workdir.sh first"; exit 2; }
done
cd "$REPO"; python tree_check.py < /dev/null 2>&1 | tail -1
git log -1 --oneline; git status --short

echo "== STEP build"
rm -rf "$B"; mkdir -p "$B"
cd "$REPO/rust/es_core"
export CARGO_TARGET_DIR="$HOME/.cargo-target/es_core"
python -m maturin build --release -o "$B/good" < /dev/null 2>&1 | tail -1
ES_PLANTS="planted_defect planted_loop_defect planted_ladder_defect planted_memo_defect planted_knapsack_defect planted_cargo_defect planted_hook_defect planted_capped_defect planted_prologue_defect planted_sec_m3a planted_sec_m3b planted_sec_m3c1 planted_sec_m3c2a planted_sec_m3c2b planted_sec_m3d planted_helper_defect planted_sec_m3e planted_sec_m3f planted_search_defect planted_narrow_defect planted_fleet_defect planted_prefilter_defect planted_bound_defect planted_loop_skip planted_csv_defect planted_records_defect planted_prep_defect planted_link_defect planted_layout_defect planted_aim_defect planted_optional_defect planted_body_defect planted_dv_defect planted_start_defect planted_hold_defect planted_reach_defect planted_range_defect audit_reach"
for f in $ES_PLANTS; do
  python -m maturin build --release --features $f -o "$B/$f" < /dev/null 2>&1 | tail -1
done
# one wheel per plant, and the good build
want=$(( $(echo $ES_PLANTS | wc -w) + 1 ))
n=$(ls "$B"/*/*.whl | wc -l); [ "$n" = "$want" ]; rec build_wheels 0 $?
cd "$REPO"
inst_es good
python -c "import es_core; print('installed good:', es_core.planted_defect())" < /dev/null

echo "== STEP the knapsack against cargo.py (pytest)"
# cargo.rs has no Rust tests: it is held to the Python through es_core's own
# three functions, recorded calls and a fuzz.
ECONOMICSPACE_RUST=1 python -m pytest -q -p no:cacheprovider tests/test_cargo_rust.py < /dev/null 2>&1 | tail -3; rec cargo_pytest 0 ${PIPESTATUS[0]}
python "$HERE/plants/cargo_share.py" < /dev/null 2>&1 | tail -1; rec plant_cargo_test_share 0 ${PIPESTATUS[0]}
python "$HERE/plants/e2e_stale.py" < /dev/null 2>&1 | tail -1; rec plant_e2e_stale 0 ${PIPESTATUS[0]}

echo "== STEP es_core unit tests (keyword tables)"
(cd "$REPO/rust/es_core"; export CARGO_TARGET_DIR="$HOME/.cargo-target/es_core_test"; PATH="$PATH:$(python -c 'import sys,os;print(os.path.dirname(sys.executable))' < /dev/null)" cargo test --release -q --lib < /dev/null 2>&1 | tail -2; exit ${PIPESTATUS[0]}); rec es_core_tests 0 $?

echo "== STEP bitsame self-check"
python rust/es_core/bitsame.py < /dev/null 2>&1 | tail -1; rec bitsame_selfcheck 0 ${PIPESTATUS[0]}

echo "== STEP verify.py check 8 under the Rust ladder: counts equal to Python mode's"
C8="$HERE/plants/check8_guard.py"; C8REF="$W/check8_py.json"; rm -f "$C8REF"
$PY "$C8" parity "$C8REF" < /dev/null 2>&1 | grep -E "^PARITY|^CHECK8"; rec check8_parity 0 ${PIPESTATUS[0]}
echo "== STEP plant: check 8 hook dropped, then thinned"
$PY "$C8" parity "$C8REF" --plant nohook < /dev/null 2>&1 | grep -E "^PARITY|^CHECK8"; rec plant_check8_nohook 1 ${PIPESTATUS[0]}
$PY "$C8" parity "$C8REF" --plant half < /dev/null 2>&1 | grep -E "^PARITY|^CHECK8"; rec plant_check8_half 1 ${PIPESTATUS[0]}
echo "== STEP plant: check 8 sale hook thinned (calc 1.49.2: capped sales made in Rust)"
$PY "$C8" parity "$C8REF" --plant halfsales < /dev/null 2>&1 | grep -E "^PARITY|^CHECK8"; rec plant_check8_halfsales 1 ${PIPESTATUS[0]}
echo "== STEP plant: check 8 sees every other frame answer of a candidate Rust evaluated whole (calc 1.49.4)"
$PY "$C8" parity "$C8REF" --plant halfsolves < /dev/null 2>&1 | grep -E "^PARITY|^CHECK8"; rec plant_check8_halfsolves 1 ${PIPESTATUS[0]}
echo "== STEP control: the good build passes with only the ladder swapped (the planted build's leg)"
$PY "$C8" parity "$C8REF" --ladder-only < /dev/null 2>&1 | grep -E "^PARITY|^CHECK8"; rec check8_parity_ladder_only 0 ${PIPESTATUS[0]}

echo "== STEP verify_rust replay"
$PY rust/es_core/verify_rust.py --capture "$W/cap_ben.pkl" "$W/cap_raw.pkl" < /dev/null 2>&1 | tail -8; rec verify_rust 0 ${PIPESTATUS[0]}

echo "== STEP Rust cost prologue (M2): every captured call replayed, then hostile fuzz"
PRO="$W/cap_pro_cis.pkl $W/cap_pro_dials.pkl $W/cap_pro_mars.pkl"
$PY rust/es_core/verify_prologue.py --replay $PRO < /dev/null 2>&1 | grep -E "^REPLAY|^PATHS|^VERDICT"; rec prologue_replay 0 ${PIPESTATUS[0]}
$PY rust/es_core/verify_prologue.py --fuzz $PRO --n 100000 < /dev/null 2>&1 | grep -E "^FUZZ|^VERDICT"; rec prologue_fuzz 0 ${PIPESTATUS[0]}

echo "== STEP M3's section capture: 3 rows, then its self-check (with its own plant)"
$PY rust/es_core/capture_sections.py --capture "$W/cap_sections.pkl.gz" "$OUT" 3 $BEN < /dev/null 2>&1 | grep -E "^CAPTURED"; rec sections_capture 0 ${PIPESTATUS[0]}
$PY rust/es_core/capture_sections.py --check "$W/cap_sections.pkl.gz" < /dev/null 2>&1 | grep -E "^CHECK|^PLANT|^VERDICT"; rec sections_check 0 ${PIPESTATUS[0]}

echo "== STEP M3a: the evaluator to the loop's call, against live frames, then fuzzed"
VS="rust/es_core/verify_sections.py"
$PY $VS --m3a "$OUT" 12 $BEN < /dev/null 2>&1 | grep -E "^M3A|^REFUSE|^SPLIT|^BACK|^VERDICT"; rec m3a_live 0 ${PIPESTATUS[0]}
$PY $VS --m3a "$OUT" 3 --set prune_infeasible_combos=False --set prune_dominated_combos=False $BEN < /dev/null 2>&1 | grep -E "^M3A|^PATHS|^VERDICT"; rec m3a_live_coast 0 ${PIPESTATUS[0]}
$PY $VS --m3a-fuzz "$OUT" 4 20000 $BEN < /dev/null 2>&1 | grep -E "^M3AFUZZ|^VERDICT"; rec m3a_fuzz 0 ${PIPESTATUS[0]}
echo "== STEP M3b: the loop called natively and the exits after it, against live frames"
$PY $VS --m3b "$OUT" 8 $BEN < /dev/null 2>&1 | grep -E "^M3B|^KINDS|^VERDICT"; rec m3b_live 0 ${PIPESTATUS[0]}
$PY $VS --m3b "$OUT" 300 $RAW < /dev/null 2>&1 | grep -E "^M3B|^KINDS|^VERDICT"; rec m3b_live_raw 0 ${PIPESTATUS[0]}
echo "== STEP M3c1: the settle-up to the mass balance, against live frames"
$PY $VS --m3c1 "$OUT" 8 $BEN < /dev/null 2>&1 | grep -E "^M3C1|^VERDICT"; rec m3c1_live 0 ${PIPESTATUS[0]}
$PY $VS --m3c1 "$OUT" 300 $RAW < /dev/null 2>&1 | grep -E "^M3C1|^VERDICT"; rec m3c1_live_raw 0 ${PIPESTATUS[0]}
echo "== STEP M3c2a: the containment settle, against live frames"
$PY $VS --m3c2a "$OUT" 8 $BEN < /dev/null 2>&1 | grep -E "^M3C2A|^VERDICT"; rec m3c2a_live 0 ${PIPESTATUS[0]}
$PY $VS --m3c2a "$OUT" 4 --set prune_infeasible_combos=False --set prune_dominated_combos=False $BEN < /dev/null 2>&1 | grep -E "^M3C2A|^VERDICT"; rec m3c2a_live_isru 0 ${PIPESTATUS[0]}
echo "== STEP M3c2b: the plant settle, against live frames"
$PY $VS --m3c2b "$OUT" 8 $BEN < /dev/null 2>&1 | grep -E "^M3C2B|^VERDICT"; rec m3c2b_live 0 ${PIPESTATUS[0]}
$PY $VS --m3c2b "$OUT" 6 --set size_ep_on_flown_load=True $BEN < /dev/null 2>&1 | grep -E "^M3C2B|^VERDICT"; rec m3c2b_live_flown 0 ${PIPESTATUS[0]}
echo "== STEP M3d: the delivered value and the mission shape, against live frames"
$PY $VS --m3d "$OUT" 8 $BEN < /dev/null 2>&1 | grep -E "^M3D|^VERDICT"; rec m3d_live 0 ${PIPESTATUS[0]}
$PY $VS --m3d "$OUT" 300 $RAW < /dev/null 2>&1 | grep -E "^M3D|^VERDICT"; rec m3d_live_raw 0 ${PIPESTATUS[0]}
echo "== STEP M3e: the programme helpers held to calc's, on a grid and on every call of a live run"
VH="rust/es_core/verify_helpers.py"
$PY $VH --grid < /dev/null 2>&1 | grep -E "^GRID|^FIRST|^VERDICT"; rec helpers_grid 0 ${PIPESTATUS[0]}
$PY $VH --live "$OUT" 8 --set model_reliability=True --set apply_wacc_compounding=True --set model_learning_curve=True $BEN < /dev/null 2>&1 | grep -E "^LIVE|^FIRST|^VERDICT"; rec helpers_live_dials 0 ${PIPESTATUS[0]}
echo "== STEP M3e: the cost prologue, programme choice and key, against live frames"
$PY $VS --m3e "$OUT" 12 $BEN < /dev/null 2>&1 | grep -E "^M3E|^BACK|^VERDICT"; rec m3e_live 0 ${PIPESTATUS[0]}
$PY $VS --m3e "$OUT" 300 $RAW < /dev/null 2>&1 | grep -E "^M3E|^BACK|^VERDICT"; rec m3e_live_raw 0 ${PIPESTATUS[0]}
$PY $VS --m3e "$OUT" 8 --set model_reliability=True --set apply_wacc_compounding=True --set model_learning_curve=True $BEN < /dev/null 2>&1 | grep -E "^M3E|^BACK|^VERDICT"; rec m3e_live_dials 0 ${PIPESTATUS[0]}
$PY $VS --m3e "$OUT" 6 $FLAT_HOLD $BEN < /dev/null 2>&1 | grep -E "^M3E|^BACK|^VERDICT"; rec m3e_live_engineered 0 ${PIPESTATUS[0]}
echo "== STEP M3f: every candidate frame evaluated whole from calc's handles, against live frames"
$PY $VS --m3f "$OUT" 12 $BEN < /dev/null 2>&1 | grep -E "^M3F|^BACK|^VERDICT"; rec m3f_live 0 ${PIPESTATUS[0]}
$PY $VS --m3f "$OUT" 300 $RAW < /dev/null 2>&1 | grep -E "^M3F|^BACK|^VERDICT"; rec m3f_live_raw 0 ${PIPESTATUS[0]}
$PY $VS --m3f "$OUT" 8 --set model_reliability=True --set apply_wacc_compounding=True --set model_learning_curve=True $BEN < /dev/null 2>&1 | grep -E "^M3F|^BACK|^VERDICT"; rec m3f_live_dials 0 ${PIPESTATUS[0]}
$PY $VS --m3f "$OUT" 6 $FLAT_HOLD $BEN < /dev/null 2>&1 | grep -E "^M3F|^BACK|^VERDICT"; rec m3f_live_engineered 0 ${PIPESTATUS[0]}
echo "== STEP M4: every combo's native ratio search against the Python loop over native candidates (the audited shadow)"
$PY rust/es_core/frame_ab.py --m4 "$OUT" 60 $BEN < /dev/null 2>&1 | grep -A3 "^M4_AB"; rec m4_shadow_benef 0 ${PIPESTATUS[0]}
$PY rust/es_core/frame_ab.py --m4 "$OUT" 300 $RAW < /dev/null 2>&1 | grep -A3 "^M4_AB"; rec m4_shadow_raw 0 ${PIPESTATUS[0]}
echo "== STEP M5: the pre-filter's second stage and the combo bound in Rust, every call against calc's"
$PY rust/es_core/prefilter_ab.py "$OUT" 40 $BEN < /dev/null 2>&1 | grep -A1 "^PREFILTER_AB"; rec prefilter_shadow_benef 0 ${PIPESTATUS[0]}
$PY rust/es_core/prefilter_ab.py "$OUT" 300 $RAW < /dev/null 2>&1 | grep -A1 "^PREFILTER_AB"; rec prefilter_shadow_raw 0 ${PIPESTATUS[0]}
$PY rust/es_core/bound_ab.py "$OUT" 40 $BEN < /dev/null 2>&1 | grep -A1 "^BOUND_AB"; rec bound_shadow_benef 0 ${PIPESTATUS[0]}
$PY rust/es_core/bound_ab.py "$OUT" 300 $RAW < /dev/null 2>&1 | grep -A1 "^BOUND_AB"; rec bound_shadow_raw 0 ${PIPESTATUS[0]}
echo "== STEP the combo loop in Rust (calc 1.49.8): native and Python loops, every body"
$PY rust/es_core/loop_ab.py "$OUT" 150 $BEN < /dev/null 2>&1 | grep -A1 "^LOOP_AB"; rec loop_shadow_benef 0 ${PIPESTATUS[0]}
$PY rust/es_core/loop_ab.py "$OUT" 15 $BEN $SIZES < /dev/null 2>&1 | grep -A1 "^LOOP_AB"; rec loop_shadow_sizes 0 ${PIPESTATUS[0]}
$PY rust/es_core/loop_ab.py "$OUT" 60 $BEN --rig-search < /dev/null 2>&1 | grep -A1 "^LOOP_AB"; rec loop_shadow_rigs 0 ${PIPESTATUS[0]}
$PY rust/es_core/loop_ab.py "$OUT" 200 $RAW --rig-search < /dev/null 2>&1 | grep -A1 "^LOOP_AB"; rec loop_shadow_rigs_raw 0 ${PIPESTATUS[0]}
$PY rust/es_core/loop_ab.py "$OUT" 400 $RAW < /dev/null 2>&1 | grep -A1 "^LOOP_AB"; rec loop_shadow_raw 0 ${PIPESTATUS[0]}
$PY rust/es_core/loop_ab.py --bodies "$UNFIT" "$OUT" 1000 --destination cislunar --beneficiated --no-search < /dev/null 2>&1 | grep -A1 "^LOOP_AB"; rec loop_unfit 0 ${PIPESTATUS[0]}
$PY rust/es_core/loop_ab.py --bodies "$UNFIT" "$OUT" 1000 --destination cislunar --beneficiated --search < /dev/null 2>&1 | grep -A1 "^LOOP_AB"; rec loop_unfit_search 0 ${PIPESTATUS[0]}
$PY rust/es_core/loop_ab.py --bodies "$LIGHT" "$OUT" 1000 $BEN $SIZES < /dev/null 2>&1 | grep -A1 "^LOOP_AB"; rec loop_light 0 ${PIPESTATUS[0]}

echo "== STEP a body's handle derived from the run's (calc 1.49.17): every field against one built from its dicts"
$PY rust/es_core/body_ab.py "$OUT" 3000 $BEN < /dev/null 2>&1 | grep -A3 "^BODY_AB"; rec body_benef 0 ${PIPESTATUS[0]}
$PY rust/es_core/body_ab.py "$OUT" 3000 $RAW < /dev/null 2>&1 | grep -A3 "^BODY_AB"; rec body_raw 0 ${PIPESTATUS[0]}

echo "== STEP a body's Delta-v options (calc 1.49.17): every destination, every setting that changes them"
$PY rust/es_core/dv_ab.py "$OUT" 20000 < /dev/null 2>&1 | grep -A1 "^DV_AB"; rec dv_options 0 ${PIPESTATUS[0]}

echo "== STEP Stage 4's CSV written by es_core (master v1.99.8): pandas' bytes on every frame"
$PY rust/es_core/csv_ab.py synth < /dev/null 2>&1 | grep -E "^CSV_AB|^DIFFER|^  "; rec csv_synth 0 ${PIPESTATUS[0]}
$PY rust/es_core/csv_ab.py pipeline "$OUT" 2000 $BEN < /dev/null 2>&1 | grep -E "^CSV_AB|^DIFFER|^  "; rec csv_pipeline_benef 0 ${PIPESTATUS[0]}
$PY rust/es_core/csv_ab.py pipeline "$OUT" 2000 $RAW < /dev/null 2>&1 | grep -E "^CSV_AB|^DIFFER|^  "; rec csv_pipeline_raw 0 ${PIPESTATUS[0]}

echo "== STEP Stage 4's row dicts (calc 1.49.16): pandas' to_dict, every cell and its type"
$PY rust/es_core/rowdict_ab.py "$OUT" 20000 $RAW < /dev/null 2>&1 | grep -A1 "^ROWDICT_AB"; rec rowdict 0 ${PIPESTATUS[0]}
$PY rust/es_core/rowdict_ab.py --expect-defect "$OUT" 2000 $RAW < /dev/null 2>&1 | grep "^ROWDICT_AB"; rec plant_rowdict 0 ${PIPESTATUS[0]}

echo "== STEP Stage 4's result frame built by es_core (calc 1.49.11): pandas' frame, bit for bit"
$PY rust/es_core/records_ab.py synth < /dev/null 2>&1 | grep -E "^RECORDS_AB|^DIFFER|^  "; rec records_synth 0 ${PIPESTATUS[0]}
$PY rust/es_core/records_ab.py pipeline "$OUT" 2000 $BEN < /dev/null 2>&1 | grep -E "^RECORDS_AB|^DIFFER|^  "; rec records_pipeline_benef 0 ${PIPESTATUS[0]}
$PY rust/es_core/records_ab.py pipeline "$OUT" 2000 $RAW < /dev/null 2>&1 | grep -E "^RECORDS_AB|^DIFFER|^  "; rec records_pipeline_raw 0 ${PIPESTATUS[0]}

echo "== STEP shadow benef/search 40"
$PY $SH "$OUT" 40 $BEN < /dev/null 2>&1 | tail -14; rec shadow_benef 0 ${PIPESTATUS[0]}
echo "== STEP shadow benef/search, every size of rig, burn and load 3"
$PY $SH "$OUT" 3 $BEN $SIZES < /dev/null 2>&1 | tail -14; rec shadow_sizes 0 ${PIPESTATUS[0]}
echo "== STEP shadow raw/search 60"
$PY $SH "$OUT" 60 $RAW < /dev/null 2>&1 | tail -14; rec shadow_raw 0 ${PIPESTATUS[0]}
echo "== STEP shadow rel+wacc+learning 12"
$PY $SH --set model_reliability=True --set apply_wacc_compounding=True --set model_learning_curve=True "$OUT" 12 $BEN < /dev/null 2>&1 | tail -14; rec shadow_dials 0 ${PIPESTATUS[0]}
echo "== STEP shadow engineered hold 12 (calc 1.49.2: its capped rungs still call back)"
$PY $SH $FLAT_HOLD "$OUT" 12 $BEN < /dev/null 2>&1 | tail -14; rec shadow_engineered 0 ${PIPESTATUS[0]}
echo "== STEP shadow refuses --set on a CLI-owned field"
$PY $SH --set use_beneficiation=False "$OUT" 5 $BEN < /dev/null 2>&1 | tail -1; rec shadow_set_refused 1 ${PIPESTATUS[0]}

echo "== STEP plant: calc's cargo calls bypassing Rust"
$PY "$HERE/plants/cargo_bypass.py" "$OUT" 20 $BEN < /dev/null 2>&1 | grep -E "^CARGO|^VERDICT"; rec plant_cargo_bypass 1 ${PIPESTATUS[0]}

echo "== STEP plant: planted_defect (solver)"
inst_es planted_defect
ECONOMICSPACE_RUST=1 python -c "import sys; sys.path.insert(0,'.'); import spacemission.calc" < /dev/null 2>&1 | tail -1; rec guard_planted_es 1 ${PIPESTATUS[0]}
$PY rust/es_core/verify_rust.py --expect-defect --capture "$W/cap_ben.pkl" "$W/cap_raw.pkl" < /dev/null 2>&1 | tail -3; rec plant_solver_replay 0 ${PIPESTATUS[0]}
$PY $SH --expect-defect "$OUT" 40 $BEN < /dev/null 2>&1 | grep -E "^SHADOW|^OUTSIDE|^PLANT"; rec plant_solver_shadow 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_knapsack_defect fails every test of the knapsack"
inst_es planted_knapsack_defect
ECONOMICSPACE_RUST=1 python -m pytest -q -p no:cacheprovider tests/test_cargo_rust.py < /dev/null 2>&1 | tail -1 | tee "$W/knap_plant.txt"; grep -Eq "^6 failed in" "$W/knap_plant.txt"; rec plant_knapsack_tests 0 $?
for f in planted_loop_defect planted_ladder_defect planted_memo_defect planted_knapsack_defect planted_cargo_defect planted_capped_defect; do
  echo "== STEP plant: $f"
  inst_es $f
  $PY $SH --expect-defect "$OUT" 40 $BEN < /dev/null 2>&1 | grep -E "^SHADOW|^OUTSIDE|^PLANT"; rec "plant_$f" 0 ${PIPESTATUS[0]}
done
echo "== STEP plant: planted_prologue_defect (one ulp of one prologue slot)"
inst_es planted_prologue_defect
$PY rust/es_core/verify_prologue.py --replay $PRO --expect-defect < /dev/null 2>&1 | grep -E "^REPLAY|^PLANT"; rec plant_prologue_replay 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_sec_m3a (one ulp of one loop keyword)"
inst_es planted_sec_m3a
$PY $VS --m3a "$OUT" 3 --expect-defect $BEN < /dev/null 2>&1 | grep -E "^M3A|^PLANT"; rec plant_m3a 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_sec_m3b (one ulp of the hardware total after the loop)"
inst_es planted_sec_m3b
$PY $VS --m3b "$OUT" 3 --expect-defect $BEN < /dev/null 2>&1 | grep -E "^M3B|^PLANT"; rec plant_m3b 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_sec_m3c1 (one ulp of the settled feed)"
inst_es planted_sec_m3c1
$PY $VS --m3c1 "$OUT" 3 --expect-defect $BEN < /dev/null 2>&1 | grep -E "^M3C1|^PLANT"; rec plant_m3c1 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_sec_m3c2a (one ulp of the heat shield's mass)"
inst_es planted_sec_m3c2a
$PY $VS --m3c2a "$OUT" 3 --expect-defect $BEN < /dev/null 2>&1 | grep -E "^M3C2A|^PLANT"; rec plant_m3c2a 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_sec_m3c2b (one ulp of the settled launch mass)"
inst_es planted_sec_m3c2b
$PY $VS --m3c2b "$OUT" 3 --expect-defect $BEN < /dev/null 2>&1 | grep -E "^M3C2B|^PLANT"; rec plant_m3c2b 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_sec_m3d (one ulp of the mission duration)"
inst_es planted_sec_m3d
$PY $VS --m3d "$OUT" 3 --expect-defect $BEN < /dev/null 2>&1 | grep -E "^M3D|^PLANT"; rec plant_m3d 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_helper_defect (one ulp of every learning-curve factor)"
inst_es planted_helper_defect
$PY rust/es_core/verify_helpers.py --grid --expect-defect < /dev/null 2>&1 | grep -E "^PLANT"; rec plant_helper_grid 0 ${PIPESTATUS[0]}
$PY $SH --expect-defect --set model_reliability=True --set apply_wacc_compounding=True --set model_learning_curve=True "$OUT" 12 $BEN < /dev/null 2>&1 | grep -E "^SHADOW|^HELPERS|^PLANT"; rec plant_helper_shadow 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_sec_m3e (one ulp of the key's total cost)"
inst_es planted_sec_m3e
$PY $VS --m3e "$OUT" 3 --expect-defect $BEN < /dev/null 2>&1 | grep -E "^M3E|^PLANT"; rec plant_m3e 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_sec_m3f (one ulp of the native key's payload)"
inst_es planted_sec_m3f
$PY $VS --m3f "$OUT" 3 --expect-defect $BEN < /dev/null 2>&1 | grep -E "^M3F|^PLANT"; rec plant_m3f 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_hold_defect (a piece of the hold comes up on no launch, calc 1.52.0)"
inst_es planted_hold_defect
$PY rust/es_core/loop_ab.py --expect-defect --bodies "$LIGHT" "$OUT" 1000 $BEN $SIZES < /dev/null 2>&1 | grep -E "^LOOP_AB|^PLANT"; rec plant_hold 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_search_defect (one bit of the ratio refinement's half step)"
inst_es planted_search_defect
$PY rust/es_core/frame_ab.py --m4 --expect-defect "$OUT" 12 $BEN < /dev/null 2>&1 | grep -E "^M4_AB|^PLANT"; rec plant_m4 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_narrow_defect (one bit of each narrowing ratio, calc 1.51.0)"
inst_es planted_narrow_defect
$PY rust/es_core/frame_ab.py --m4 --expect-defect "$OUT" 12 $BEN < /dev/null 2>&1 | grep -E "^M4_AB|^PLANT"; rec plant_narrow 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_fleet_defect (the top fleet size of each bracket never priced, calc 1.51.0)"
inst_es planted_fleet_defect
$PY rust/es_core/verify_helpers.py --grid --expect-defect=refine < /dev/null 2>&1 | grep -E "^PLANT"; rec plant_fleet_grid 0 ${PIPESTATUS[0]}
$PY $SH --expect-defect "$OUT" 40 $BEN < /dev/null 2>&1 | grep -E "^SHADOW|^OUTSIDE|^PLANT"; rec plant_fleet_shadow 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_prefilter_defect (the stage the pre-filter sizes halved)"
inst_es planted_prefilter_defect
$PY rust/es_core/prefilter_ab.py --expect-defect "$OUT" 12 $BEN < /dev/null 2>&1 | grep -E "^PREFILTER_AB|^PLANT"; rec plant_prefilter 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_bound_defect (the combo bound's cost floor 1.6x)"
inst_es planted_bound_defect
$PY rust/es_core/bound_ab.py --expect-defect "$OUT" 12 $BEN < /dev/null 2>&1 | grep -E "^BOUND_AB|^PLANT"; rec plant_bound 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_loop_skip (the native loop never flies a body's first Delta-v option)"
inst_es planted_loop_skip
$PY rust/es_core/loop_ab.py --expect-defect "$OUT" 40 $BEN < /dev/null 2>&1 | grep -E "^LOOP_AB|^PLANT"; rec plant_loop 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_start_defect (a rig size starts from a key 2% better than the one in hand, calc 1.52.0)"
inst_es planted_start_defect
$PY rust/es_core/loop_ab.py --expect-defect "$OUT" 40 $BEN --rig-search < /dev/null 2>&1 | grep -E "^LOOP_AB|^PLANT"; rec plant_start 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_reach_defect (the closer test a quarter too strict, engine 1.1.0)"
inst_es planted_reach_defect
$PY rust/es_core/loop_ab.py --expect-defect "$OUT" 40 $BEN < /dev/null 2>&1 | grep -E "^LOOP_AB|^PLANT"; rec plant_reach 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_range_defect (a range of rigs asked about as its lightest, engine 1.1.0)"
inst_es planted_range_defect
$PY rust/es_core/loop_ab.py --expect-defect "$OUT" 40 $BEN --rig-search < /dev/null 2>&1 | grep -E "^LOOP_AB|^PLANT"; rec plant_range 0 ${PIPESTATUS[0]}
echo "== STEP audit_reach: what the closer test rules out is searched as well, and none of it wins"
inst_es audit_reach
$PY rust/es_core/loop_ab.py "$OUT" 150 $BEN --rig-search < /dev/null 2>&1 | grep -E "^LOOP_AB"; rec audit_reach 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_prep_defect (a combo parsed once a run launches at a price one ulp off)"
inst_es planted_prep_defect
$PY rust/es_core/loop_ab.py --expect-defect "$OUT" 40 $BEN < /dev/null 2>&1 | grep -E "^LOOP_AB|^PLANT"; rec plant_prep 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_link_defect (the winner's last frame evaluated without its volume_fits mark)"
inst_es planted_link_defect
$PY rust/es_core/loop_ab.py --expect-defect --bodies "$UNFIT" "$OUT" 1000 --destination cislunar --beneficiated --search < /dev/null 2>&1 | grep -E "^LOOP_AB|^PLANT"; rec plant_link 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_layout_defect (the native split never tries a unit per leg, calc 1.50.0)"
inst_es planted_layout_defect
$PY $VS --m3f "$OUT" 6 --expect-defect $BEN < /dev/null 2>&1 | grep -E "^M3F|^PLANT"; rec plant_layout 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_aim_defect (the native last repair aims half a percent off)"
inst_es planted_aim_defect
$PY $VS --m3f "$OUT" 6 --expect-defect $OLD_EP $BEN < /dev/null 2>&1 | grep -E "^M3F|^PLANT"; rec plant_aim 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_optional_defect (an optional repair is given the last one too)"
inst_es good
$PY rust/es_core/loop_ab.py --bodies "$OPTIONAL" $OLD_EP "$OUT" 1000 --destination cislunar --beneficiated --search < /dev/null 2>&1 | grep -E "^LOOP_AB"; rec optional_bodies 0 ${PIPESTATUS[0]}
inst_es planted_optional_defect
$PY rust/es_core/loop_ab.py --expect-defect --bodies "$OPTIONAL" $OLD_EP "$OUT" 1000 --destination cislunar --beneficiated --search < /dev/null 2>&1 | grep -E "^LOOP_AB|^PLANT"; rec plant_optional 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_body_defect (every body keeps the first one's synodic period)"
inst_es planted_body_defect
$PY rust/es_core/body_ab.py --expect-defect "$OUT" 40 $BEN < /dev/null 2>&1 | grep -E "^BODY_AB|^PLANT"; rec plant_body 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_dv_defect (dv_out one ulp off)"
inst_es planted_dv_defect
$PY rust/es_core/dv_ab.py --expect-defect "$OUT" 40 $DEST < /dev/null 2>&1 | grep -E "^PLANT"; rec plant_dv 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_csv_defect (an integral float written without its .0)"
inst_es planted_csv_defect
$PY rust/es_core/csv_ab.py --expect-defect synth < /dev/null 2>&1 | grep -E "^CSV_AB|^PLANT"; rec plant_csv 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_records_defect (one ulp off the result frame's first float)"
inst_es planted_records_defect
$PY rust/es_core/records_ab.py --expect-defect synth < /dev/null 2>&1 | grep -E "^RECORDS_AB|^PLANT"; rec plant_records 0 ${PIPESTATUS[0]}
echo "== STEP plant: planted_hook_defect (check 8 hook, ladder only)"
inst_es planted_hook_defect
$PY "$C8" parity "$C8REF" --ladder-only < /dev/null 2>&1 | grep -E "^PARITY|^CHECK8"; rec plant_planted_hook_defect 1 ${PIPESTATUS[0]}
inst_es good

echo "== STEP bench benef/search 20 (results compared)"
$PY rust/es_core/bench_rust.py "$OUT" 20 $BEN < /dev/null 2>&1 | tail -4; rec bench_benef 0 ${PIPESTATUS[0]}

echo "== STEP e2e 150 1 benef/search"
$PY rust/es_core/e2e_rust.py "$OUT" 150 1 $BEN < /dev/null 2>&1 | tail -6; rec e2e_150_1 0 ${PIPESTATUS[0]}
echo "== STEP e2e 150 4 benef/search (pool)"
$PY rust/es_core/e2e_rust.py "$OUT" 150 4 $BEN < /dev/null 2>&1 | tail -6; rec e2e_150_4 0 ${PIPESTATUS[0]}
echo "== STEP e2e 2000 1 raw/search"
$PY rust/es_core/e2e_rust.py "$OUT" 2000 1 $RAW < /dev/null 2>&1 | tail -6; rec e2e_2000_1 0 ${PIPESTATUS[0]}
rm -f "$OUT"/e2e_py_*.csv "$OUT"/e2e_rust_*.csv

# calc 1.49.1, M0 of RATIO_SEARCH.md: the search ranks candidates by key and
# evaluates the winner in full once.  Each step runs one worker in-process so
# the switch and the plants reach the search.
KP="$HERE/plants/keyonly_plant.py"
echo "== STEP key-only search e2e: full, key-only, full (Rust mode)"
$PY rust/es_core/keyonly_e2e.py "$OUT" 150 $BEN < /dev/null 2>&1 | grep "^KEYONLY_E2E"; rec keyonly_e2e_benef 0 ${PIPESTATUS[0]}
$PY rust/es_core/keyonly_e2e.py "$OUT" 400 $RAW < /dev/null 2>&1 | grep "^KEYONLY_E2E"; rec keyonly_e2e_raw 0 ${PIPESTATUS[0]}
echo "== STEP key-only search e2e (Python mode)"
ECONOMICSPACE_RUST=0 $PY rust/es_core/keyonly_e2e.py "$OUT" 40 $BEN < /dev/null 2>&1 | grep "^KEYONLY_E2E"; rec keyonly_e2e_python 0 ${PIPESTATUS[0]}
rm -f "$OUT"/keyonly_e2e_*.csv
echo "== STEP key-only totals audit: every key's total and gross against its full price"
$PY "$KP" --audit "$OUT" 40 $BEN < /dev/null 2>&1 | grep -A1 "^KEYONLY_PLANT"; rec keyonly_audit 0 ${PIPESTATUS[0]}
ECONOMICSPACE_RUST=0 $PY "$KP" --audit "$OUT" 20 $BEN < /dev/null 2>&1 | grep -A1 "^KEYONLY_PLANT"; rec keyonly_audit_python 0 ${PIPESTATUS[0]}
echo "== STEP plant: totals-only tail one ulp high (the audit must catch it)"
# Python mode: in Rust mode the ladder's own self-check catches this plant
# first and fails the run at its end, before the audit's count is printed
ECONOMICSPACE_RUST=0 $PY "$KP" --audit-plant "$OUT" 20 $BEN < /dev/null 2>&1 | grep -A1 "^KEYONLY_PLANT"; rec plant_keyonly_audit 0 ${PIPESTATUS[0]}
echo "== STEP plant: winner key one ulp off (the self-check must raise)"
$PY "$KP" --winner "$OUT" 5 $BEN < /dev/null 2>&1 | grep -A1 "^KEYONLY_PLANT"; rec plant_keyonly_winner 0 ${PIPESTATUS[0]}
echo "== STEP plant: concentrating keys far worse (a wrong-low key the self-check cannot see)"
$PY "$KP" --loser "$OUT" 40 $BEN < /dev/null 2>&1 | grep -A1 "^KEYONLY_PLANT"; rec plant_keyonly_loser 0 ${PIPESTATUS[0]}

echo "== SUMMARY"
bad=0
for r in "${RES[@]}"; do
  IFS='|' read -r n want got <<< "$r"
  if [ "$want" = 0 ] && [ "$got" = 0 ]; then v=OK
  elif [ "$want" = 1 ] && [ "$got" != 0 ]; then v=OK
  else v=BAD; bad=$((bad+1)); fi
  printf "%-36s want %s got %s  %s\n" "$n" "$want" "$got" "$v"
done
echo "steps ${#RES[@]}, bad $bad"
date
[ $bad = 0 ]
