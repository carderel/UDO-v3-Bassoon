# UDO v3.0 "Bassoon"

Lean, cross-platform, cross-harness project organization and crash-proof session archiving for **Claude Code, Antigravity/Gemini, Codex CLI, and Cursor**.

> **Already installed on this computer? Just run this inside your project folder:**
> ```bash
> cd /path/to/your-project
> udo init .
> ```
> **Do NOT clone this repo inside your project folder.** Clone it **once per computer** (Step 1 below), then run `udo init .` inside each project (Step 2).

---

## Step 1 — Once Per Computer (Global Install)

Requires **Python 3.9+** and **Git** (no third-party Python packages required). Skip this step if `udo version` already works on this machine.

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

What this installs **once** on your machine:
- Installs the runtime into `~/.local/share/udo-v3/` and puts `udo` & `ai-session-export.py` on `~/.local/bin/` (`.cmd` shims on Windows).
- Installs 5 compact global skills (`orchestrator`, `project-orientation`, `reasoning-contract`, `adversarial-review`, `udo-migrate`) into `~/.agents/skills/` and `~/.claude/skills/`.
- Safely backs up and merges Claude Code hooks (`SessionStart`, `Stop`, `PreCompact`, `SessionEnd`) into `~/.claude/settings.json`.
- Enables 60-second background multi-harness transcript sync (`launchd` on macOS, `systemd --user` timer on Linux, Scheduled Task on Windows).

---

## Step 2 — For Every New Project

Navigate into your project folder (new or existing) and run:

```bash
cd /path/to/your-project
udo init .
```

Then open your AI CLI (`claude`, Antigravity, Codex, Cursor) in that project folder.

### What `udo init .` Creates (Never touches `README.md`, `LICENSE`, `.git`, or source files)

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

## Step 3 — Upgrading an Older UDO Project (v4.x or v2.x)

Open your existing project in Claude Code or Antigravity and say:
> *"Migrate this project to UDO v3 using `udo-migrate`."*

The `udo-migrate` skill uses a **non-destructive copy-forward** workflow: it builds a clean `<project>-v3/` sibling copy while leaving your original project folder **100% untouched**.

---

## Daily Commands

```bash
udo init .                    # Set up UDO v3 in the current project folder
udo check .                   # Run health check (also works on legacy UDO v2.x UDO Project/ repos!)
udo update                    # Pull latest UDO-v3-Bassoon from GitHub and refresh this computer
udo self-check --force        # Check GitHub remote for newer commits (auto-cached 24h)
udo skills-check --force      # Check installed skills via skills.sh (auto-cached 7 days)
udo export --sync             # Export recent sessions (last 7 days) to ~/AI-Sessions/
udo export --sync --all       # One-time backfill of all historical sessions to ~/AI-Sessions/
udo version                   # Print installed version & codename
```

---

## Key Features
- **Zero-latency `SessionStart` health banner:** Reads local state + caches (`<1ms`, offline-safe) to flag bloated/stale `STATE.md`, unread `User-files/`, overdue KPIs, failing `checks/`, available UDO v3 updates, and outdated `skills.sh` skills.
- **Crash-proof, secret-redacted transcripts:** Converts native JSONL logs (Claude Code, Antigravity, Codex CLI) to clean verbatim Markdown — redacting API keys, Bearer tokens, JWTs, private keys, and DB passwords **before** writing to `<project>/project-data/sessions/` and `~/AI-Sessions/<project>/`.
- **Multi-machine sync:** Push improvements to `carderel/UDO-v3-Bassoon` from one computer; your other machines detect it within 24h (via `git ls-remote`, zero CDN cache lag) and update with a single `udo update`.

## License
MIT
