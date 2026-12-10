# UDO v3.0 "Bassoon"

Lean, cross-harness project organization and crash-proof session archiving — installed **once** globally instead of copied into every repository.

## What Lives Here (Global — Installed Once via `./install.sh`)
- **`bin/udo`** — Lightweight stdlib CLI (`udo init`, `udo check [--brief]`, `udo export`, `udo version`).
- **`bin/ai-session-export.py`** — Crash-proof, secret-redacted JSONL -> Markdown transcript exporter for Claude Code, Antigravity, Codex CLI, and Gemini CLI. Dual-writes to `<project>/project-data/sessions/` (when present) and `~/AI-Sessions/<project>/`.
- **`skills/`** — Four compact global skills (`reasoning-contract`, `adversarial-review`, `project-orientation`, `udo-migrate`) symlinked/installed to `~/.agents/skills/` and `~/.claude/skills/`.
- **`templates/`** — Clean per-project scaffolding (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `project-data/STATE.md`, `project-data/LESSONS.md`, `User-files/`).
- **`launchd/`** — 60-second background multi-harness transcript sync agent (`com.udo.session-sync`).

## Per-Project Layout (Created by `udo init`)
```text
your-project/
├── AGENTS.md                 # Canonical human + AI "Start Here" (~50 lines)
├── CLAUDE.md                 # 3-line pointer -> AGENTS.md
├── GEMINI.md                 # 3-line pointer -> AGENTS.md
├── project-data/             # Project memory, state, sessions & checks
│   ├── STATE.md              # YAML frontmatter (goal/phase/KPIs) + active next actions (<8 KB)
│   ├── LESSONS.md            # Institutional scars & key architectural decisions
│   ├── sessions/             # Auto-exported, secret-redacted verbatim .md (.gitignored + mirrored)
│   └── checks/               # Optional executable verification scripts
└── User-files/               # Top-level Finder drop zone (auto-flagged on boot when new)
```

## Quick Commands
```bash
# Install or refresh global symlinks, hooks, and 60s launchd sync
./install.sh

# Initialize a new project in the current directory (never touches README.md, LICENSE, or .git)
udo init .

# Run fast health check (works on both UDO v3 project-data/ and legacy UDO Project/ repos)
udo check .

# Check installed skills for updates via skills.sh (auto-cached weekly in background)
udo skills-check --force

# Export/sync recent AI sessions into portable redacted Markdown
udo export --sync              # last 7 days (default)
udo export --sync --all        # full historical backfill to ~/AI-Sessions/
```
