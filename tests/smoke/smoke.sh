#!/usr/bin/env bash
# End-to-end smoke test: builds the image, converts fixtures, checks the MP3s.
# Usage: tests/smoke/smoke.sh   (needs only Docker; works from any directory)
set -euo pipefail
cd "$(dirname "$0")/../.."
export MSYS_NO_PATHCONV=1   # Git Bash on Windows would otherwise rewrite /data/... paths

WORK=".output/smoke"
rm -rf "$WORK" && mkdir -p "$WORK/in/sub" "$WORK/out"
cp tests/smoke/in/ola.md "$WORK/in/"
cp tests/smoke/in/ola.md "$WORK/in/sub/nested.MD"          # case-insensitive extension + subfolder
printf '\xff\xfe\x00broken' > "$WORK/in/broken.md"          # invalid UTF-8: must fail alone

export INPUT_DIR="./$WORK/in" OUTPUT_DIR="./$WORK/out" RECURSIVE=true
run() { docker compose run --rm text2mp3 "$@"; }
fail() { echo "SMOKE FAILED: $*" >&2; exit 1; }
# ffprobe is not shipped (image size); `ffmpeg -i` prints the same facts on stderr.
info() { docker compose run --rm --entrypoint ffmpeg text2mp3 -hide_banner -i "/data/out/$1" 2>&1 || true; }

docker compose build

echo "--- run 1: broken file fails, the others succeed (exit 1)"
set +e; run; code=$?; set -e
[ "$code" -eq 1 ] || fail "expected exit code 1, got $code"
for f in ola.mp3 sub/nested.mp3; do
  [ -s "$WORK/out/$f" ] || fail "missing $f"
  meta=$(info "$f")
  echo "$meta" | grep -q "Audio: mp3" || fail "$f is not an mp3"
  echo "$meta" | grep -q "title *: Olá, mundo" || fail "$f has no title tag"
  secs=$(echo "$meta" | grep -o "Duration: [0-9:.]*" | head -1 | awk -F'[: ]' '{print int($3*3600+$4*60+$5)}')
  [ "${secs:-0}" -ge 1 ] || fail "$f is shorter than 1 s"
done
[ ! -e "$WORK/out/broken.mp3" ] || fail "broken.mp3 must not exist"
find "$WORK/out" -name '*.part' | grep -q . && fail "leftover .part file"

echo "--- run 2: up-to-date files are skipped"
set +e; out=$(run 2>&1); set -e
echo "$out" | grep -q "skipped (up to date)" || fail "second run did not skip"

echo "--- run 3: plain text extension"
rm -rf "$WORK/txt" && mkdir -p "$WORK/txt"
cp tests/smoke/in/notes.txt "$WORK/txt/"
INPUT_DIR="./$WORK/txt" INPUT_EXTENSION=.txt run >/dev/null || fail "txt run failed"
[ -s "$WORK/out/notes.mp3" ] || fail "missing notes.mp3"

echo "SMOKE OK"
