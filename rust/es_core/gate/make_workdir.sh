#!/bin/bash
# Build the gate's work directory OUTSIDE OneDrive: a copy of Stage 1-3's
# outputs (Stage 4 writes its catalog there, so never point the gate at the
# live asteroid_pipeline/ of the economicspace checkout) and the two solver captures verify_rust replays.
#
#   bash rust/es_core/gate/make_workdir.sh WORKDIR
#
# The outputs come from $ASTEROID_PIPELINE_OUTPUT_DIR, else from the checkout
# $ECONOMICSPACE_DIR names, else from the one beside this repository.
#
# Idempotent: an existing copy or capture is kept.  The captures take about
# 40 minutes together.  The first two run the Python solver; the prologue's
# import es_core, so install a build of it first.  Run nothing else that reads the catalog meanwhile: two
# Stage 4 processes over the full catalog ran a 32 GB host out of memory.
set -u
W="${1:?usage: make_workdir.sh WORKDIR (outside OneDrive)}"
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
case "$(cd "$(dirname "$W")" 2>/dev/null && pwd)/" in
  *OneDrive*) echo "refused: $W is inside OneDrive"; exit 2;;
esac
mkdir -p "$W/out"
SRC="${ASTEROID_PIPELINE_OUTPUT_DIR:-${ECONOMICSPACE_DIR:-$REPO/../economicspace}/asteroid_pipeline}"
if [ ! -f "$W/out/asteroid_catalog.csv" ]; then
  echo "copying Stage 1-3 outputs from $SRC"
  cp "$SRC"/asteroid_catalog.csv "$SRC"/catalog_manifest.json "$SRC"/catalog_taxonomy.json \
     "$SRC"/mineral_value_catalog.csv "$SRC"/mineral_value_manifest.json "$W/out/" || exit 1
  # beside a catalog that has its compositions in a table of their own
  if [ -f "$SRC/catalog_composition.csv" ]; then cp "$SRC/catalog_composition.csv" "$W/out/" || exit 1; fi
  cp -r "$SRC/mineral_value" "$SRC/transportation" "$W/out/" || exit 1
fi
DEST="${DEST:-cislunar}"
cd "$REPO"
python checks/install_prices.py "$W/out" "$DEST" < /dev/null || exit 3
CAP="rust/es_core/capture.py"
# capture DIR ROWS PKL FLAGS...: record, then refuse an empty capture.
# capture.py swallows a refused run (a destination the prices are not for),
# which used to write a capture of 0 calls and carry on.
capture() {
  local dir="$1" rows="$2" pkl="$3"; shift 3
  [ -f "$pkl" ] && return 0
  local line
  line=$(python -X utf8 "$CAP" "$REPO" "$dir" "$rows" "$pkl" "$@" < /dev/null 2>&1 | grep -E "^CAPTURED")
  echo "$line ($pkl)"
  case "$line" in
    "CAPTURED 0"|"") rm -f "$pkl"; echo "refused: empty capture $pkl"; exit 4;;
  esac
}
capture "$W/out" 150 "$W/cap_raw.pkl" --destination cislunar --raw --no-search
# mars_surface on purpose: the solver capture records solver inputs only, and
# this destination reaches the solver's surface legs.  Its prices are
# irrelevant to the capture, but stage4.py refuses a destination the Stage 2
# table was not priced for, so the capture reads its own copy of the inputs
# with mars_surface's table installed from the same price release.
MARS="$W/out_mars"
if [ ! -f "$W/cap_ben.pkl" ]; then
  if [ ! -f "$MARS/asteroid_catalog.csv" ]; then
    mkdir -p "$MARS"
    cp "$W/out"/asteroid_catalog.csv "$W/out"/catalog_manifest.json \
       "$W/out"/catalog_taxonomy.json "$MARS/" || exit 1
    if [ -f "$W/out/catalog_composition.csv" ]; then cp "$W/out/catalog_composition.csv" "$MARS/" || exit 1; fi
    cp "$W/out/mineral_value_manifest.json" "$MARS/" || exit 1
    cp -r "$W/out/mineral_value" "$W/out/transportation" "$MARS/" || exit 1
  fi
  python checks/install_prices.py "$MARS" mars_surface < /dev/null || exit 3
  capture "$MARS" 60 "$W/cap_ben.pkl" --destination mars_surface --beneficiated --search
fi
# M2 (master v1.92.0): real `_mission_cost_prologue` calls for the Rust
# prologue's replay, at cislunar (defaults, and every dial the prologue
# branches on) and at mars_surface (the lander's rate).  A few minutes in all.
VP="rust/es_core/verify_prologue.py"
pcap() {
  local pkl="$1"; shift
  [ -f "$pkl" ] && return 0
  python -X utf8 "$VP" --capture "$pkl" "$@" < /dev/null 2>&1 | grep -E "^CAPTURED" || { echo "refused: prologue capture $pkl"; exit 4; }
}
pcap "$W/cap_pro_cis.pkl" "$W/out" 25 --destination cislunar --beneficiated --search
pcap "$W/cap_pro_dials.pkl" "$W/out" 8 --set model_reliability=True --set apply_wacc_compounding=True --set model_learning_curve=True --set charge_insurance=True --destination cislunar --beneficiated --search
pcap "$W/cap_pro_mars.pkl" "$MARS" 15 --destination mars_surface --beneficiated --search
ls -la "$W" "$W/out"
