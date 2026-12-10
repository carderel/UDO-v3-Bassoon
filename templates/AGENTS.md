# {{PROJECT_NAME}} — Start Here (AGENTS.md)

This file is the single canonical boot and rules document for both humans and AI tools (Claude Code, Antigravity/Gemini, Codex, Cursor). `CLAUDE.md` and `GEMINI.md` point here — edit rules **only** in this file.

## Project Overview
- **Goal:** *(Fill in 1–2 sentences)*
- **Stack / Key Commands:** *(e.g. `npm run dev`, `npm test`, `pytest`)*

## Where Things Live
- `project-data/STATE.md` — Active goal, KPI freshness dates, open blockers, and next 5–10 actions (keep under 8 KB; delete completed items — `git log` is the archive).
- `project-data/LESSONS.md` — Institutional scars, outages, verified project facts, and key architectural decisions.
- `project-data/sessions/` — Auto-exported, secret-redacted session transcripts (written automatically by `ai-session-export.py`, never manually by the LLM).
- `project-data/checks/` — Executable project verification scripts (secret scans, lint/copy rules, deploy gates).
- `User-files/` — External files dropped here for review (exports, briefs, CSVs, screenshots).

## Session Start (Fast Orientation)
1. Run `udo check --brief .` (if available; Claude Code injects this automatically at `SessionStart`).
2. Read `project-data/STATE.md` and `project-data/LESSONS.md`.
3. If `udo check` flags **unread files in `User-files/`**, **overdue KPIs**, or a **stale `STATE.md`**, surface them immediately before starting new work.

## Project Hard Boundaries
- Verify facts live before asserting them; label assumptions and unknowns explicitly.
- Never commit secrets, `.env` files, or credentials.
- Promote recurring bugs or domain rules from prose into executable scripts under `project-data/checks/`.
- Before creating a new custom agent or skill from scratch, check `npx skills find <topic>` (`https://skills.sh/`), `anthropics/skills`, `VoltAgent`, or `clawskills.sh` first. Always skim `SKILL.md` and bundled scripts for safety, and ask the user before installing or running `npx skills update`.
- Before ending substantive work, update `project-data/STATE.md` (and `project-data/LESSONS.md` if a durable lesson or decision emerged).
