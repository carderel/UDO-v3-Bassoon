# UDO v3.0 "Bassoon"

Lean, cross-platform, cross-harness project organization and crash-proof session archiving for **Claude Code, Antigravity/Gemini, Codex CLI, and Cursor** — installed **once** globally per machine instead of copied into every repository.

---

## Install (macOS, Linux, Windows)

Requires **Python 3.9+** and **Git** (no third-party Python packages required).

### macOS & Linux
```bash
git clone https://github.com/carderel/UDO-v3-Bassoon.git ~/UDO-v3-Bassoon
cd ~/UDO-v3-Bassoon
./install.sh
```

### Windows (PowerShell)
```powershell
git clone https://github.com/carderel/UDO-v3-Bassoon.git $HOME\UDO-v3-Bassoon
cd $HOME\UDO-v3-Bassoon
.\install.ps1
```

What the installer sets up once on your machine:
- Installs the runtime into `~/.local/share/udo-v3/` and exposes `udo` & `ai-session-export.py` on `~/.local/bin/` (`.cmd` shims on Windows).
- Installs 4 compact global skills (`project-orientation`, `reasoning-contract`, `adversarial-review`, `udo-migrate`) into `~/.agents/skills/` and `~/.claude/skills/`.
- Safely backs up and merges Claude Code hooks (`SessionStart`, `Stop`, `PreCompact`, `SessionEnd`) into `~/.claude/settings.json`.
- Enables 60-second background multi-harness transcript sync (`launchd` on macOS, `systemd --user` timer on Linux, Scheduled Task on Windows).

---

## Per-Project Layout (Created by `udo init`)

Never touches your repository's `README.md`, `LICENSE`, `.git`, or source files:

```text
your-project/
├── AGENTS.md                 # Canonical human + AI "Start Here" (~50 lines)
├── CLAUDE.md                 # 3-line pointer -> AGENTS.md
├── GEMINI.md                 # 3-line pointer -> AGENTS.md
├── project-data/             # Project memory, state, sessions & checks
│   ├── STATE.md              # YAML frontmatter (goal/phase/KPIs) + active next actions (<8 KB)
│   ├── LESSONS.md            # Institutional scars & key architectural decisions
│   ├── sessions/             # Auto-exported, secret-redacted verbatim .md (.gitignored + mirrored)
│   └── checks/               # Optional executable verification scripts (.py / .sh / .ps1)
└── User-files/               # Top-level drop zone (auto-flagged on boot when new files arrive)
```

---

## Daily Commands

```bash
udo version                   # Print installed version & codename
udo init .                    # Initialize UDO v3 in the current project directory
udo check .                   # Run health check (also supports legacy UDO v2.x UDO Project/ repos!)
udo update                    # Pull latest UDO-v3-Bassoon from GitHub and re-run installer
udo self-check --force        # Check GitHub remote for newer commits (auto-cached 24h)
udo skills-check --force      # Check installed skills via skills.sh (auto-cached 7 days)
udo export --sync             # Export recent sessions (last 7 days) to ~/AI-Sessions/
udo export --sync --all       # One-time backfill of all historical sessions to ~/AI-Sessions/
```

---

## Key Features
- **Zero-latency `SessionStart` health banner:** Reads local state + caches (`<1ms`, offline-safe) to flag bloated/stale `STATE.md`, unread `User-files/`, overdue KPIs, failing `checks/`, available UDO v3 updates, and outdated `skills.sh` skills.
- **Crash-proof, secret-redacted transcripts:** Converts native JSONL logs (Claude Code, Antigravity, Codex CLI) to clean verbatim Markdown — redacting API keys, Bearer tokens, JWTs, private keys, and DB passwords **before** writing to `<project>/project-data/sessions/` and `~/AI-Sessions/<project>/`.
- **Non-destructive migration (`udo-migrate` skill):** Migrate any legacy UDO v4.x or v2.x project by building a clean `<project>-v3/` sibling copy while leaving the original folder 100% untouched.
- **Multi-machine sync:** Push improvements to `carderel/UDO-v3-Bassoon` from one machine; your other machines detect it within 24h (via `git ls-remote`, zero CDN cache lag) and update with a single `udo update`.

## License
MIT
