#!/bin/sh
# Restart Bitwig 6.1.7 with Patchbay's mods, so new devices in build/devices get loaded.
# Quits with Ctrl+Q (a normal quit: no "recover projects" tabs, unlike SIGTERM), waits, and starts
# it again through Patchbay's launch-bitwig.sh with the environment of a Patchbay launch.
#   tools/restart-bitwig.sh [env-file]
# Without env-file it takes the environment of the running BitwigStudio (started from Patchbay);
# env-file: one VAR=value per line, as `tr '\0' '\n' < /proc/<BitwigStudio pid>/environ` writes it.
# Save the open projects first: Ctrl+Q asks about unsaved changes and this script does not answer.
set -e
ENV_FILE=${1:-}
if [ -z "$ENV_FILE" ]; then
  PID=$(ps -eo pid,comm | awk '$2 == "BitwigStudio" {print $1; exit}')
  [ -n "$PID" ] || { echo "Bitwig is not running: pass an env-file"; exit 1; }
  ENV_FILE=$(mktemp)
  tr '\0' '\n' < "/proc/$PID/environ" > "$ENV_FILE"
fi
BML="$HOME/.local/share/PatchbayLauncher/installs/BML-0.36.0-dev.17-linux"
BW="$HOME/Bitwig-Studio-6.1.7/opt/bitwig-studio/bitwig-studio"
running() { ps -eo comm | grep -q '^BitwigStudio$'; }
if running; then
  W=$(DISPLAY=:0 xdotool search --name "Bitwig Studio" | head -1)
  DISPLAY=:0 xdotool windowactivate --sync "$W" key --window "$W" ctrl+q
  i=0
  while running; do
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
