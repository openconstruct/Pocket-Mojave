#!/usr/bin/env bash
# Re-run only the C emitter on the saved Ghidra P-code (out/generated-startup.jsonl) -> NEW_DIR.
# usage: reemit.sh NEW_DIR   (then swap it in as out/generated and run build-linux.sh)
set -euo pipefail
N="${NVAND:-$(cd "$(dirname "$0")/.." && pwd)}"; R=$N/Impulse-FONV; new="$(realpath -m "$1")"   # absolute: the redirect step runs from android/
[ ! -e "$new" ] || { echo "$new exists" >&2; exit 1; }
python3 -B "$R/recomp/emit.py" ${EMIT_ARGS:-} "$N/out/generated-startup.jsonl" "$new"
( cd "$R/android" && python3 -B -c "
import sys,pathlib
from nvse_translation import redirect_commands
for u in pathlib.Path(sys.argv[1]).glob('tu_*.c'):
    o=u.read_text(encoding='utf-8'); t=redirect_commands(o)
    if t!=o: u.write_text(t,encoding='utf-8')
" "$new" )
cp "$N/out/generated/probe_cases.h" "$N/out/generated/startup_image.h" "$new/"
echo "re-emitted into $new"
