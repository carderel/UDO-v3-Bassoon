#!/usr/bin/env bash
# UDO v3.0 "Bassoon" — Idempotent Global Installer (macOS & Linux)
# Installs TCC-safe runtime into ~/.local/share/udo-v3/, symlinks ~/.local/bin/,
# installs global skills, merges Claude Code hooks safely (with backup),
# and configures 60-second background multi-harness transcript sync (launchd / systemd).

set -euo pipefail

KIT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON3="$(command -v python3 || command -v python || echo /usr/bin/python3)"
VERSION="$(cat "$KIT_ROOT/VERSION")"
CODENAME="$(cat "$KIT_ROOT/CODENAME")"
OS_NAME="$(uname -s)"

echo "Installing UDO v${VERSION} \"${CODENAME}\" (${OS_NAME}) from ${KIT_ROOT}"

# 1. Copy runtime into ~/.local/share/udo-v3/ (outside ~/Documents/ so macOS launchd TCC never blocks it)
RUNTIME_ROOT="$HOME/.local/share/udo-v3"
mkdir -p "$RUNTIME_ROOT/bin" "$RUNTIME_ROOT/templates" "$HOME/.local/bin" "$HOME/AI-Sessions" "$HOME/.cache/udo-v3"
cp "$KIT_ROOT/VERSION" "$KIT_ROOT/CODENAME" "$RUNTIME_ROOT/"
printf '%s\n' "$KIT_ROOT" > "$RUNTIME_ROOT/REPO_PATH"
cp "$KIT_ROOT/bin/udo" "$KIT_ROOT/bin/ai-session-export.py" "$RUNTIME_ROOT/bin/"
cp "$KIT_ROOT/templates/"* "$RUNTIME_ROOT/templates/"
chmod +x "$KIT_ROOT/bin/udo" "$KIT_ROOT/bin/ai-session-export.py" "$RUNTIME_ROOT/bin/udo" "$RUNTIME_ROOT/bin/ai-session-export.py"
ln -sfn "$RUNTIME_ROOT/bin/udo" "$HOME/.local/bin/udo"
ln -sfn "$RUNTIME_ROOT/bin/ai-session-export.py" "$HOME/.local/bin/ai-session-export.py"
echo "  [ok] Installed runtime -> ~/.local/share/udo-v3/ & symlinked ~/.local/bin/"

# 2. Install global skills into ~/.agents/skills/ and ~/.claude/skills/
mkdir -p "$HOME/.agents/skills" "$HOME/.claude/skills"
for skill_dir in "$KIT_ROOT/skills/"*; do
  [ -d "$skill_dir" ] || continue
  skill_name="$(basename "$skill_dir")"
  rm -rf "$HOME/.agents/skills/$skill_name" "$HOME/.claude/skills/$skill_name"
  cp -R "$skill_dir" "$HOME/.agents/skills/$skill_name"
  cp -R "$skill_dir" "$HOME/.claude/skills/$skill_name"
  echo "  [ok] Installed skill: $skill_name -> ~/.agents/skills/ & ~/.claude/skills/"
done

# 3. Safely merge global hooks into ~/.claude/settings.json (with timestamped backup)
CLAUDE_SETTINGS="$HOME/.claude/settings.json"
mkdir -p "$HOME/.claude"
if [ -f "$CLAUDE_SETTINGS" ]; then
  BACKUP="${CLAUDE_SETTINGS}.bak-$(date +%Y%m%d-%H%M%S)"
  cp "$CLAUDE_SETTINGS" "$BACKUP"
  echo "  [ok] Backed up existing ~/.claude/settings.json -> $(basename "$BACKUP")"
fi

"$PYTHON3" - "$CLAUDE_SETTINGS" "$RUNTIME_ROOT" "$PYTHON3" <<'PYEOF'
import json, sys
from pathlib import Path

settings_path = Path(sys.argv[1])
runtime_root = sys.argv[2]
py = sys.argv[3]

data = json.loads(settings_path.read_text(encoding="utf-8")) if settings_path.is_file() else {}
hooks = data.setdefault("hooks", {})

def upsert_udo_hook(event: str, cmd: str, match_substr: str, timeout: int = 10, status_msg: str = ""):
    entries = hooks.setdefault(event, [])
    for group in entries:
        for h in group.get("hooks", []):
            if match_substr in h.get("command", ""):
                changed = (h.get("command") != cmd)
                h["command"] = cmd
                h["timeout"] = timeout
                if status_msg:
                    h["statusMessage"] = status_msg
                return "updated" if changed else "unchanged"
    hook_obj = {"type": "command", "command": cmd, "timeout": timeout}
    if status_msg:
        hook_obj["statusMessage"] = status_msg
    entries.append({"hooks": [hook_obj]})
    return "added"

udo_cmd = f'"{py}" "{runtime_root}/bin/udo" check --hook'
exp_cmd = f'"{py}" "{runtime_root}/bin/ai-session-export.py" --hook'

changes = []
for ev, cmd, sub, to, msg in [
    ("SessionStart", udo_cmd, "/bin/udo\" check --hook", 10, "UDO v3: checking project health"),
    ("Stop", exp_cmd, "/bin/ai-session-export.py\" --hook", 10, ""),
    ("PreCompact", exp_cmd, "/bin/ai-session-export.py\" --hook", 15, ""),
    ("SessionEnd", exp_cmd, "/bin/ai-session-export.py\" --hook", 15, ""),
]:
    st = upsert_udo_hook(ev, cmd, sub, to, msg)
    if st != "unchanged":
        changes.append(f"{ev}({st})")

settings_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
print("  [ok] Synced ~/.claude/settings.json hooks:", ", ".join(changes) if changes else "up to date")
PYEOF

# 4. Install 60-second background multi-harness sync (macOS launchd or Linux systemd --user)
if [ "$OS_NAME" = "Darwin" ]; then
  PLIST_DST="$HOME/Library/LaunchAgents/com.udo.session-sync.plist"
  mkdir -p "$HOME/Library/LaunchAgents"
  "$PYTHON3" - "$KIT_ROOT/launchd/com.udo.session-sync.plist.tmpl" "$PLIST_DST" "$PYTHON3" "$RUNTIME_ROOT" "$HOME" <<'PYEOF'
import sys
from pathlib import Path

tmpl = Path(sys.argv[1]).read_text(encoding="utf-8")
out = (
    tmpl.replace("{{PYTHON3}}", sys.argv[3])
        .replace("{{RUNTIME_ROOT}}", sys.argv[4])
        .replace("{{HOME}}", sys.argv[5])
)
Path(sys.argv[2]).write_text(out, encoding="utf-8")
PYEOF
  launchctl bootout "gui/$(id -u)" "$PLIST_DST" 2>/dev/null || true
  launchctl bootstrap "gui/$(id -u)" "$PLIST_DST"
  echo "  [ok] Loaded macOS 60-second launchd agent: com.udo.session-sync"

elif [ "$OS_NAME" = "Linux" ]; then
  if command -v systemctl >/dev/null 2>&1 && systemctl --user status >/dev/null 2>&1; then
    UNIT_DIR="$HOME/.config/systemd/user"
    mkdir -p "$UNIT_DIR"
    cat > "$UNIT_DIR/udo-session-sync.service" <<EOF
[Unit]
Description=UDO v3 Multi-Harness Session Transcript Sync

[Service]
Type=oneshot
ExecStart=${PYTHON3} ${RUNTIME_ROOT}/bin/ai-session-export.py --sync --days 7 --quiet
EOF
    cat > "$UNIT_DIR/udo-session-sync.timer" <<EOF
[Unit]
Description=Run UDO v3 Session Sync every 60 seconds

[Timer]
OnBootSec=30s
OnUnitActiveSec=60s
Unit=udo-session-sync.service

[Install]
WantedBy=timers.target
EOF
    systemctl --user daemon-reload
    systemctl --user enable --now udo-session-sync.timer
    echo "  [ok] Enabled Linux 60-second systemd user timer: udo-session-sync.timer"
  else
    echo "  [note] systemd --user not active (e.g. headless/WSL). To enable 1-min background sync, add to crontab -e:"
    echo "         * * * * * ${PYTHON3} ${RUNTIME_ROOT}/bin/ai-session-export.py --sync --days 7 --quiet"
  fi
fi

# 5. PATH check
case ":${PATH}:" in
  *":$HOME/.local/bin:"*) ;;
  *)
    echo ""
    echo "  [note] Add ~/.local/bin to your PATH:"
    echo "         export PATH=\"\$HOME/.local/bin:\$PATH\""
    ;;
esac

echo ""
echo "Done! Verify with:"
echo "  udo version"
echo "  udo check ."
echo "  udo self-check"
