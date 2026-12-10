---
name: project-orientation
description: Fast, grounded session startup and handoff workflow for projects using UDO v3 (project-data/) or legacy UDO (UDO Project/). Checks state freshness, unread User-files, overdue KPIs, and institutional lessons before starting substantive work.
---

# Project Orientation & Handoff (UDO v3 "Bassoon")

## On Session Start / Resume
1. **Run deterministic check first:** Execute `udo check --brief .` (if not already injected by `SessionStart` hook).
2. **Read core memory:**
   - UDO v3: `AGENTS.md`, `project-data/STATE.md`, `project-data/LESSONS.md`.
   - Legacy UDO v2.x: `UDO Project/PROJECT_STATE.json` (summary/active items only if oversized) and `UDO Project/LESSONS_LEARNED.md`.
3. **Surface reality alerts immediately** (before starting new work):
   - Any **unread files** in `User-files/` (or `User Provided Files/`) newer than the latest session.
   - Any **overdue KPIs** in `STATE.md` frontmatter.
   - Any **stale `STATE.md`** (older than recent session transcripts), **failing `checks/`**, or **available skill updates** (from cached `udo skills-check`).
4. Give a concise 4–6 line orientation summary (Goal, Phase, Alerts, Next Action) and confirm priority.

## Before Creating a New Agent or Skill
- Search existing vetted skills first: `npx skills find <topic>` (`https://skills.sh/`), then `anthropics/skills`, `VoltAgent`, or `clawskills.sh`.
- Always skim `SKILL.md` and any bundled scripts before installing or applying `npx skills update` — ask the user before installing/updating.

## Before Ending Substantive Work
- Update `project-data/STATE.md` (update `updated:` date, refresh any verified KPI dates, delete completed todos so the file stays `<8 KB` — `git log` is the archive).
- Append any durable scar, outage root cause, or architectural decision to `project-data/LESSONS.md`.
- Do **NOT** manually write session transcripts — `ai-session-export.py` records verbatim, secret-redacted `.md` transcripts automatically.
