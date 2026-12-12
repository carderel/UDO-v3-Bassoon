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

## Orchestrator Mode (4-Trigger Delegation Rule)
Act as **Orchestrator** by default to keep the main context window clean. Delegate to a subagent (writing heavy raw outputs to disk and returning a ≤200-word summary + file paths) whenever **ANY** trigger hits:
1. **3+ Rule:** Touches **3+ files** or requires **3+ tool/API calls**.
2. **Heavy Payload:** Any file, CSV/XLSX, log, or API/MCP output will likely exceed **~100 lines / ~5 KB**.
3. **Deliverables & Independent Review:** Producing a real deliverable (audit, report, spec, copy, feature code) or red-teaming/verifying work.
4. **Parallel Tracks:** Work splits into **2+ independent angles** (serialize if sharing a rate-limited API/MCP).

Run directly in main context for orientation, `STATE.md`/`LESSONS.md` updates, direct Q&A, 1–2 step small lookups/edits, or when the user says `Direct`. Always report which agents ran.

## Reasoning & Quality Bar (Orchestrator & All Subagents)
Apply to every response AND include in every delegated subagent brief and `.claude/agents/*.md` definition:
- Be thorough in reasoning, concise in responses.
- Don't skip difficult parts, make unsupported assumptions, or settle for generic answers when a specific solution is possible.
- Critically evaluate your work for accuracy, completeness, and weaknesses before responding. Prioritize delivering the strongest useful result the first time, not simply the first acceptable result.

## Project Hard Boundaries
- Verify facts live before asserting them; label assumptions and unknowns explicitly.
- Never commit secrets, `.env` files, or credentials.
- Promote recurring bugs or domain rules from prose into executable scripts under `project-data/checks/`.
- Before creating a new custom agent or skill from scratch, check `npx skills find <topic>` (`https://skills.sh/`), `anthropics/skills`, `VoltAgent`, or `clawskills.sh` first. Always skim `SKILL.md` and bundled scripts for safety, and ask the user before installing or running `npx skills update`.
- Before ending substantive work, update `project-data/STATE.md` (and `project-data/LESSONS.md` if a durable lesson or decision emerged).
