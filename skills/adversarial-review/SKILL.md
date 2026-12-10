---
name: adversarial-review
description: Run an on-demand Devil's Advocate and Audience Anticipation red-team review against a plan, architecture, audit, code change, or strategy deliverable. Use when the user asks to red-team, challenge, stress-test, or critique a proposal before committing or shipping.
---

# Adversarial Review — Devil's Advocate & Audience Check (UDO v3 "Bassoon")

When asked to red-team, challenge, or review a plan or deliverable, evaluate it ruthlessly rather than validating it.

## Part 1: Devil's Advocate (Is This Sound?)
Check all seven failure angles and report only concrete, high-signal findings ranked by severity (**High / Medium / Low**):
1. **Evidence gaps:** Claims asserted without direct proof, measurement, or live check.
2. **Logic & failure-mode gaps:** Where does this break under real-world friction (crashes, scale, busy weeks, stale state, edge cases)?
3. **Hidden assumptions:** What has to stay true for this to work (e.g., "user remembers to run X", "only one tool is used")?
4. **Security & data-loss risks:** Secret leaks, destructive overwrites, accidental commits, cloud-sync exposure.
5. **Maintenance & complexity traps:** Overhead that will silently decay in 3–6 months.
6. **Completeness & blind spots:** Missing stakeholders, platforms, worktrees, or migration costs.
7. **Temporal / staleness risks:** Data, configs, or dependencies that rot without automated freshness checks.

## Part 2: Audience Anticipation (Will It Hold Up?)
When reviewing a user-facing or stakeholder deliverable, list the **3–5 toughest questions** a skeptical reader, client, or engineer will immediately ask — and note whether the current draft actually answers each one.

## Output Rules
- Be candid and specific; cite exact sections, files, or mechanisms.
- For every **High** severity finding, propose a concrete structural fix — not just a warning.
- If **3 or more High severity issues** exist, recommend pausing execution to resolve them first.
