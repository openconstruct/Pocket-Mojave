#!/usr/bin/env bash
# Retranslate with extra roots, dropping any root the emitter rejects, then build the APK.
set -uo pipefail
source "$(dirname "$0")/toolchain/env.sh"
N=$NVAND; OUT=$N/out; EXTRA=$N/tools/roots/roots-extra.txt; mkdir -p "$OUT"
EXE="${FNV_EXE:-$N/work/FalloutNV.steam.exe.unpacked.exe}"   # your own Steamless-unpacked exe
for attempt in 1 2 3 4 5 6; do
    echo "=== attempt $attempt ($(grep -c '^0x' "$EXTRA") extra roots)"
    [ -f "$OUT/generated/startup_image.h" ] || rm -rf "$OUT/generated"
    cat "$N/Impulse-FONV/android/startup_roots.txt" "$EXTRA" > "$N/tools/roots/roots-combined.txt"
    log=$OUT/build-attempt$attempt.log
    "$N/Impulse-FONV/build-linux.sh" "$NV_GAME" "$OUT" --exe "$EXE" \
        --roots "$N/tools/roots/roots-combined.txt" --offline --skip-game-zip > "$log" 2>&1
    status=$?
    if [ $status = 0 ]; then
        echo "SUCCESS on attempt $attempt; APK at $OUT/New-Vegas-Playable.apk (private: never publish)"; exit 0
    fi
    bad=$(grep -o -E 'skipped the function at 0x[0-9a-fA-F]+' "$log" | grep -o -E '0x[0-9a-fA-F]+' | tr a-f A-F | sed 's/^0X/0x/')
    skipped=$(python3 -I -c "import json,sys; r=json.load(open(sys.argv[1])); print(' '.join('0x%X'%int(str(s['entry']),0) if isinstance(s['entry'],str) else '0x%X'%s['entry'] for s in r.get('skipped',[])))" "$OUT/generated/emit_report.json" 2>/dev/null)
    removed=0
    for a in $bad $skipped; do
        if grep -q -i -x "$a" "$EXTRA"; then grep -v -i -x "$a" "$EXTRA" > "$EXTRA.tmp" && mv "$EXTRA.tmp" "$EXTRA"; echo "dropped root $a"; removed=1; fi
    done
    if [ $removed = 0 ]; then echo "FAILED: not caused by an extra root; see $log"; grep -v -E '^INFO' "$log" | tail -15; exit 1; fi
done
echo "FAILED: gave up after 6 attempts"; exit 1
