#!/bin/bash
set -euo pipefail

VOCAB_HOME="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VOCAB_PYTHON="$VOCAB_HOME/.venv/bin/python"
LAUNCH_AGENTS="$HOME/Library/LaunchAgents"

if [ ! -x "$VOCAB_PYTHON" ]; then
  echo "No venv found at $VOCAB_PYTHON -- run: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"
  exit 1
fi

PORT=$("$VOCAB_PYTHON" -c "from server.config import CONFIG; print(CONFIG['port'])")

mkdir -p "$LAUNCH_AGENTS" "$VOCAB_HOME/data"

for name in server menubar; do
  template="$VOCAB_HOME/scripts/com.vocabagent.$name.plist.template"
  target="$LAUNCH_AGENTS/com.vocabagent.$name.plist"
  sed -e "s#__VOCAB_HOME__#$VOCAB_HOME#g" \
      -e "s#__VOCAB_PYTHON__#$VOCAB_PYTHON#g" \
      -e "s#__VOCAB_PORT__#$PORT#g" \
      "$template" > "$target"
  launchctl unload "$target" 2>/dev/null || true
  launchctl load -w "$target"
  echo "Installed + loaded com.vocabagent.$name"
done

echo ""
echo "Server:  http://127.0.0.1:$PORT"
echo "Both the server and the menu bar app will now also start automatically at login."
echo ""
echo "IMPORTANT: macOS will need to grant Accessibility (and possibly Input Monitoring)"
echo "permission to:"
echo "  $VOCAB_PYTHON"
echo "for the global hotkey + highlighted-text capture to work. Go to System Settings >"
echo "Privacy & Security > Accessibility, click +, and add that exact python binary."
echo "You'll likely be prompted automatically the first time you press the hotkey."
