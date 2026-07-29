#!/bin/bash
set -euo pipefail

LAUNCH_AGENTS="$HOME/Library/LaunchAgents"

for name in server menubar; do
  target="$LAUNCH_AGENTS/com.vocabagent.$name.plist"
  if [ -f "$target" ]; then
    launchctl unload "$target" 2>/dev/null || true
    rm "$target"
    echo "Removed com.vocabagent.$name"
  fi
done

echo "Auto-start at login removed. (Any currently running server/menu bar process"
echo "stops too, since it was launched by launchd.)"
