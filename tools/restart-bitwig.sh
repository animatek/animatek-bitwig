#!/bin/sh
# Restart the Patchbay Bitwig with Patchbay's mods, so new devices in build/devices get loaded.
# Quits with Ctrl+Q (a normal quit: no "recover projects" tabs, unlike SIGTERM), waits, and starts
# it again through Patchbay's launch-bitwig.sh with the environment of a Patchbay launch.
#   tools/restart-bitwig.sh [env-file]
# Without env-file it takes the environment of the running BitwigStudio (started from Patchbay);
# env-file: one VAR=value per line, as `tr '\0' '\n' < /proc/<BitwigStudio pid>/environ` writes it.
# Save the open projects first: Ctrl+Q asks about unsaved changes and this script does not answer.
# Only the Bitwig that Patchbay runs (bitwig.executable in ~/.config/bml/bml.properties, 6.1.10
# since 2026-12-21) is touched: another Bitwig (a beta, an older one) may be open at the same time,
# and it is told apart by its executable, not by its name or its window title.
set -e
ENV_FILE=${1:-}
BML="$HOME/.local/share/PatchbayLauncher/installs/BML-$(cat "$HOME/.local/share/PatchbayLauncher/current.txt")-linux"
BW=$(sed -n 's/^bitwig\.executable=//p' "$HOME/.config/bml/bml.properties")
BW_DIR=$(dirname "$BW")
patchbay_pids() {
  for p in $(ps -eo pid=,comm= | awk '$2 == "BitwigStudio" {print $1}'); do
    case "$(readlink "/proc/$p/exe" 2>/dev/null)" in "$BW_DIR"/*) echo "$p" ;; esac
  done
}
PIDS=$(patchbay_pids)
if [ "$(printf '%s\n' "$PIDS" | grep -c .)" -gt 1 ]; then
  echo "More than one Patchbay Bitwig is running ($PIDS): quit the extra ones first"; exit 1
fi
PID=$PIDS
if [ -z "$ENV_FILE" ]; then
  [ -n "$PID" ] || { echo "The Patchbay Bitwig is not running: pass an env-file"; exit 1; }
  ENV_FILE=$(mktemp)
  tr '\0' '\n' < "/proc/$PID/environ" > "$ENV_FILE"
fi
if [ -n "$PID" ]; then
  # Its own window: by PID; by title only when no other Bitwig is running.
  W=$(DISPLAY=:0 xdotool search --pid "$PID" --name "Bitwig Studio" 2>/dev/null | head -1)
  if [ -z "$W" ]; then
    others=$(ps -eo pid=,comm= | awk -v p="$PID" '$2 == "BitwigStudio" && $1 != p' | grep -c . || true)
    [ "$others" -eq 0 ] || { echo "Cannot tell the Patchbay Bitwig's window from the other Bitwig's: quit it by hand"; exit 1; }
    W=$(DISPLAY=:0 xdotool search --name "Bitwig Studio" | head -1)
  fi
  DISPLAY=:0 xdotool windowactivate --sync "$W" key --window "$W" ctrl+q
  i=0
  while kill -0 "$PID" 2>/dev/null; do
    i=$((i + 1))
    [ $i -gt 60 ] && { echo "Bitwig did not quit (unsaved changes dialog?)"; exit 1; }
    sleep 1
  done
fi
cd "$BML"
# Drop what the launchers add themselves (the JVMTI agent, library paths, the session), or it piles up
# on every restart; pass each VAR=value whole, spaces and quotes included.
set --
while IFS= read -r line; do
  case "$line" in
    BML_SESSION*|JAVA_TOOL_OPTIONS=*|LD_LIBRARY_PATH=*|VAMP_PATH=*|BITWIG_*_LIBRARY_PATH=*|"") ;;
    *) set -- "$@" "$line" ;;
  esac
done < "$ENV_FILE"
env -i "$@" setsid sh ./launch-bitwig.sh "$BW" > /tmp/bitwig-restart.log 2>&1 &
i=0
until python3 "$BML/mods/agent-bridge/client/bitwig_agent.py" --endpoint "$HOME/.config/bml/mods/agent-bridge/endpoint.json" \
    call project_list_tabs --args '{}' 2>/dev/null | grep -q tab_id; do
  i=$((i + 1))
  [ $i -gt 90 ] && { echo "bridge not up"; tail -5 /tmp/bitwig-restart.log; exit 1; }
  sleep 2
done
echo "Bitwig is up with a project open"
