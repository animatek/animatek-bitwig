#!/bin/sh
# Analisis semantico de Bitwig 6.1.7 sobre fuentes .nitro, sin abrir Bitwig.
# El probe del blueprint solo esta montado para Windows, pero los nombres ofuscados del
# bitwig.jar de Linux 6.1.7 son los mismos: el frontend windows-6.1.7 funciona aqui.
#   tools/nitro-check.sh devices-src/atek303/atek303.nitro
set -e
HERE=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
B="$HOME/Bitwig-Studio-6.1.7/opt/bitwig-studio"
PROBE="$HERE/build/nitro-probe"
if [ ! -f "$PROBE/NitroSemanticProbe.class" ]; then
  mkdir -p "$PROBE"
  "$HERE/tools/javac25" -cp "$B/bin/bitwig.jar:$B/bin/libs.jar" -d "$PROBE" \
    "$HERE/terceros/bitwig-devices-blueprint/tools/host_compiler/NitroSemanticProbe.java"
fi
# The probe reports a failed analysis as text (ERROR ...), not by its exit status: both count.
OUT=$(mktemp)
trap 'rm -f "$OUT"' EXIT
status=0
"$B/lib/jre/bin/java" -DinstallationRoot="$B" -Dnitro.frontend=windows-6.1.7 \
  -cp "$PROBE:$B/bin/bitwig.jar:$B/bin/libs.jar" NitroSemanticProbe "$@" >"$OUT" 2>&1 || status=$?
grep -v "nitro warning" "$OUT" || true
if [ "$status" -ne 0 ] || grep -q "ERROR" "$OUT"; then exit 1; fi
# Bitwig's LLVM backend has no overloading: two methods with the same name pass the semantic
# analysis but the device fails to compile in Bitwig ("invalid redefinition of function").
for f in "$@"; do
  dups=$(grep -oE '^\s+(void|f64|f32|i32|bool|[A-Z][A-Za-z0-9_]*)(<[0-9]+>)? [a-z_][A-Za-z0-9_]* *\(' "$f" | sed -E 's/.* ([A-Za-z0-9_]+) *\($/\1/' | sort | uniq -d)
  if [ -n "$dups" ]; then echo "ERROR	$f: method names defined twice (Bitwig cannot compile overloads): $dups"; exit 1; fi
done
