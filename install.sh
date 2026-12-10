#!/usr/bin/env bash
# UDO v3.0 "Bassoon" — Idempotent Global Installer
# Symlinks CLI tools & global skills, merges Claude Code hooks safely (with backup),
# and installs the 60-second launchd multi-harness transcript sync agent.

set -euo pipefail

KIT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON3="$(command -v python3 || echo /opt/homebrew/bin/python3)"
VERSION="$(cat "$KIT_ROOT/VERSION")"
CODENAME="$(cat "$KIT_ROOT/CODENAME")"

echo "Installing UDO v${VERSION} \"${CODENAME}\" from ${KIT_ROOT}"

# 1. Make binaries executable and symlink into ~/.local/bin
chmod +x "$KIT_ROOT/bin/udo" "$KIT_ROOT/bin/ai-session-export.py"
mkdir -p "$HOME/.local/bin" "$HOME/Documents/AI-Sessions" "$HOME/.cache/udo-v3"
ln -sfn "$KIT_ROOT/bin/udo" "$HOME/.local/bin/udo"
ln -sfn "$KIT_ROOT/bin/ai-session-export.py" "$HOME/.local/bin/ai-session-export.py"
echo "  [ok] Symlinked CLI into ~/.local/bin/ (udo, ai-session-export.py)"

# 2. Symlink the 3 compact global skills into ~/.agents/skills/ and ~/.claude/skills/
mkdir -p "$HOME/.agents/skills" "$HOME/.claude/skills"
for skill_dir in "$KIT_ROOT/skills/"*; do
  [ -d "$skill_dir" ] || continue
  skill_name="$(basename "$skill_dir")"
  ln -sfn "$skill_dir" "$HOME/.agents/skills/$skill_name"
  ln -sfn "$skill_dir" "$HOME/.claude/skills/$skill_name"
  echo "  [ok] Symlinked skill: $skill_name -> ~/.agents/skills/ & ~/.claude/skills/"
done

# 3. Safely merge global hooks into ~/.claude/settings.json (with timestamped backup)
CLAUDE_SETTINGS="$HOME/.claude/settings.json"
mkdir -p "$HOME/.claude"
if [ -f "$CLAUDE_SETTINGS" ]; then
  BACKUP="${CLAUDE_SETTINGS}.bak-$(date +%Y%m%d-%H%M%S)"
  cp "$CLAUDE_SETTINGS" "$BACKUP"
  echo "  [ok] Backed up existing ~/.claude/settings.json -> $(basename "$BACKUP")"
fi

"$PYTHON3" - "$CLAUDE_SETTINGS" "$KIT_ROOT" "$PYTHON3" <<'PYEOF'
import json, sys
from pathlib import Path

settings_path = Path(sys.argv[1])
kit_root = sys.argv[2]
py = sys.argv[3]

data = json.loads(settings_path.read_text(encoding="utf-8")) if settings_path.is_file() else {}
hooks = data.setdefault("hooks", {})

def ensure_hook(event: str, cmd: str, timeout: int = 10, status_msg: str = ""):
    entries = hooks.setdefault(event, [])
    # Check if command already registered
    for group in entries:
        for h in group.get("hooks", []):
            if h.get("command") == cmd:
                return False
    hook_obj = {"type": "command", "command": cmd, "timeout": timeout}
    if status_msg:
        hook_obj["statusMessage"] = status_msg
    entries.append({"hooks": [hook_obj]})
    return True

udo_cmd = f'"{py}" "{kit_root}/bin/udo" check --hook'
exp_cmd = f'"{py}" "{kit_root}/bin/ai-session-export.py" --hook'

added = []
if ensure_hook("SessionStart", udo_cmd, timeout=10, status_msg="UDO v3: checking project health"):
    added.append("SessionStart")
if ensure_hook("Stop", exp_cmd, timeout=10):
    added.append("Stop")
if ensure_hook("PreCompact", exp_cmd, timeout=15):
    added.append("PreCompact")
if ensure_hook("SessionEnd", exp_cmd, timeout=15):
    added.append("SessionEnd")

settings_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
print("  [ok] Merged ~/.claude/settings.json hooks:", ", ".join(added) if added else "already present")
PYEOF

# 4. Install & load 60-second launchd background multi-harness sync agent
PLIST_DST="$HOME/Library/LaunchAgents/com.udo.session-sync.plist"
mkdir -p "$HOME/Library/LaunchAgents"
"$PYTHON3" - "$KIT_ROOT/launchd/com.udo.session-sync.plist.tmpl" "$PLIST_DST" "$PYTHON3" "$KIT_ROOT" "$HOME" <<'PYEOF'
import sys
from pathlib import Path

tmpl = Path(sys.argv[1]).read_text(encoding="utf-8")
out = (
    tmpl.replace("{{PYTHON3}}", sys.argv[3])
        .replace("{{KIT_ROOT}}", sys.argv[4])
        .replace("{{HOME}}", sys.argv[5])
)
Path(sys.argv[2]).write_text(out, encoding="utf-8")
PYEOF

# Unload if already loaded, then load cleanly
launchctl bootout "gui/$(id -u)" "$PLIST_DST" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST_DST"
echo "  [ok] Loaded 60-second launchd agent: com.udo.session-sync"

echo ""
echo "Done! Verify with:"
echo "  udo version"
echo "  udo check ."
echo "  launchctl list | grep com.udo.session-sync"
