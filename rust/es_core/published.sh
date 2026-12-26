#!/bin/bash
# The files of a published engine, each held to its release's SHA256SUMS.
#
#   bash rust/es_core/published.sh TAG FOLDER [NAMES]
#
# NAMES is a pattern, every wheel when it is left out.  Exit 0: they are in
# FOLDER, with SHA256SUMS.  Exit 3: GitHub says there is no such release.  Exit
# 1: anything else, GitHub not answering included, which must never read as
# "not published, so build one".
set -uo pipefail
tag="$1" into="$2" names="${3:-es_core-*.whl}"
repo="${GITHUB_REPOSITORY:-loggger101/spacemission}"
die() { echo "published.sh: $*" >&2; exit 1; }

code=$(curl -sS -o /dev/null -w '%{http_code}' --retry 3 ${GH_TOKEN:+-H "Authorization: Bearer $GH_TOKEN"} \
       "https://api.github.com/repos/$repo/releases/tags/$tag") || die "GitHub did not answer about $tag"
case "$code" in
  200) ;;
  404) echo "$tag is not published"; exit 3 ;;
  *) die "GitHub answered $code about $tag" ;;
esac

mkdir -p "$into" && cd "$into" || die "no folder $into"
get() { curl -fsSL --retry 3 -o "$1" "https://github.com/$repo/releases/download/$tag/$1" || die "$tag has no $1"; }
get SHA256SUMS
got=0
while read -r _sum name; do
  # shellcheck disable=SC2053  (a pattern on purpose)
  [[ "$name" == $names ]] || continue
  get "$name"
  grep -F -- "$name" SHA256SUMS | sha256sum -c - || die "$name is not the file $tag was published with"
  got=$((got + 1))
done < SHA256SUMS
[ "$got" -gt 0 ] || die "$tag has nothing named $names"
echo "$tag: $got file(s)"
