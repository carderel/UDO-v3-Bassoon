---
name: udo-migrate
description: Non-destructive copy-forward (blue-green) migration from any legacy UDO version (v4.x, v2.0-v2.5.0) to UDO v3 "Bassoon". Never modifies the original project folder; builds a clean sibling <project>-v3/ copy, distills only high-value project memory/rules/checks, verifies health, and guides safe archival of the untouched original. Use when the user wants to migrate or upgrade an existing UDO project to UDO v3.
---

# UDO v3 Non-Destructive Copy-Forward Migration (`udo-migrate`)

**Golden Rule:** **NEVER modify, delete, or clean files inside the original project folder.** The original folder stays 100% intact and immediately runnable until the user explicitly approves archiving it.

## Step 1 — Pre-Flight Inspection (Read-Only on Original)
Inspect the source project `<src>/` without changing anything:
1. Identify the legacy UDO layout (`v4.x` flat, `v4.x UDO/`, `v2.x UDO-v2.0/`, `v2.x UDO/`, or `v2.x` root split).
2. Check `.git/config`:
   - If `origin` points to a real app repo (e.g., `steelboxdirect-v2.git`), preserve `.git` cleanly in the copy.
   - If `origin` points to an upstream UDO repo (`carderel/UDO`, `carderel/UDO-v2.0`, `carderel/UDO-No-Script-Complete`), do **NOT** copy that `.git` folder into the new project.
3. Check for path-sensitive automation (e.g., `~/Library/LaunchAgents/*.plist`, `.claude/settings.json` project-specific hooks like `pre-push-gate.sh`, `.env` files) and note them for Step 5.

## Step 2 — Create Clean Sibling Copy (`<src>-v3/`)
Create `<src>-v3/` alongside `<src>/`:
- Copy app source code, configs, `.env*`, and real project `.git/` (if not an upstream UDO clone).
- **Exclude legacy UDO scaffolding and bloat** during copy:
  - `UDO Framework/`, `UDO Project/`, `UDO-v2.0/`, `UDO V2/`, `UDO-v4*-LEGACY*/`, `Old Udo/`
  - `.udo-backup-*`, `*-backup-*.tar.gz`, `.checkpoints/`, `.worktrees/`
  - UDO root distribution files: `DOCUMENTATION/` (only if UDO-authored), `TOOLS/` (VoltAgent catalog), `upgrade.py`, `upgrade.sh`, `upgrade.ps1`, `validate.py`, `cleanup-misinstall.py`, `START_HERE.md`, `ORCHESTRATOR.md`, `HARD_STOPS.md`, `REASONING_CONTRACT.md`, `COMMANDS.md`
  - Rebuildable deps (`node_modules/`, `.next/`, `dist/`, `.venv/`) if the user prefers a clean reinstall (or copy if offline).
- If the original had a real project `README.md` or `LICENSE` (not UDO's distribution README), copy it cleanly.

## Step 3 — Initialize UDO v3 & Distill the 4 Keepers
Inside `<src>-v3/`:
1. Run `udo init .` (creates `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `project-data/`, `User-files/`, and `.gitignore` entry for `project-data/sessions/*.md`).
2. **Keeper 1 — Active State (`project-data/STATE.md`, strictly `<8 KB`):**
   - Read original `PROJECT_STATE.json` and extract **only** the active goal, current phase, open blockers, and currently open/in-progress todos. Drop completed historical todos (the original folder keeps them untouched).
   - Add any recurring KPIs (`gsc_verified`, `ga4_verified`, etc.) with `date` and `max_age_days` into the YAML frontmatter.
3. **Keeper 2 — Institutional Memory (`project-data/LESSONS.md`):**
   - Distill durable scars, past outages, verified environment facts, and key architectural decisions from `LESSONS_LEARNED.md`, `.memory/canonical/`, and `.project-catalog/decisions/`.
4. **Keeper 3 — Hard Rules & Executable Checks (`AGENTS.md` + `project-data/checks/`):**
   - Fold real project-specific rules from `UDO Project/HARD_STOPS.md`, `NON_GOALS.md`, and custom `CLAUDE.md` into `<src>-v3/AGENTS.md` (~50–80 lines max). Keep `CLAUDE.md` and `GEMINI.md` as 3-line pointers to `AGENTS.md`.
   - Copy executable project checks (e.g. `pre-push-gate.sh`, secret scans, copy linters) into `project-data/checks/` (or keep existing `scripts/` wired via `.claude/settings.json`).
   - In `<src>-v3/.claude/settings.json`: **remove** legacy `udo_hook.py` entries (global UDO v3 hooks now handle `SessionStart` and transcript export), while **preserving** real project hooks (e.g. `PreToolUse` `pre-push-gate.sh`).
5. **Keeper 4 — User Drops (`User-files/`):**
   - Copy contents of `User Provided Files/` (if any) into `<src>-v3/User-files/`.

## Step 4 — Verify `<src>-v3/` Before Any Cutover
1. Run `udo check <src>-v3` — must report **0 errors**.
2. Run the project's own build/test/lint command (if applicable) to confirm the app runs identically.
3. Show the user a concise diff/summary of what was carried over vs. left behind in the untouched original.

## Step 5 — User-Confirmed Blue-Green Cutover (Optional, Only When Ready)
**Never perform this step without explicit user confirmation:**
Once the user has used `<src>-v3/` and is 100% confident:
1. Move the untouched original `<src>/` to `../Projects-Archive/<project>-pre-v3-YYYYMMDD/` (or your preferred archive directory)
2. Rename `<src>-v3/` -> `<src>/` (so any `LaunchAgents`, bookmarks, scripts, and git workflows keep using the original canonical path seamlessly).
