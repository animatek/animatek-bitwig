#!/bin/sh
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH= cd -- "$here/../.." && pwd)
bitwig="${BITWIG_ROOT:-$HOME/Bitwig-Studio-6.1.7/opt/bitwig-studio}"
launcher_data="${XDG_DATA_HOME:-$HOME/.local/share}/PatchbayLauncher"
patchbay_version=$(cat "$launcher_data/current.txt")
kit="$launcher_data/installs/BML-$patchbay_version-linux/modkit"
java="$bitwig/lib/jre/bin/java"
stock="$bitwig/bin/bitwig.jar"
libs="$bitwig/bin/libs.jar"
out="$repo/build/mods/panel-modulation-colors"
classes="$repo/build/mods/panel-modulation-colors-classes"
compile_jar="$repo/build/mods/bitwig-6.1.7-compile.jar"
mkdir -p "$out" "$classes"
if [ ! -f "$compile_jar" ]; then
    "$java" -jar "$kit/bml-modkit.jar" compile-jar "$stock" "$compile_jar"
fi
javac --release 21 -proc:none -encoding UTF-8 -cp "$compile_jar:$libs:$kit/bml-api.jar" \
    -d "$classes" "$here/PanelModulationColors.java"
"$java" -jar "$kit/bml-modkit.jar" finish "$classes" "$classes.json" "$stock" "$libs"
jar --create --file "$out/helper.jar" -C "$classes" .
cp "$here/mod.json" "$out/mod.json"
printf '%s\n' "$out"
