---
name: reasoning-contract
description: Apply epistemic discipline to research, audits, technical analysis, and strategic recommendations. Enforces evidence-backed claims, explicit confidence levels, surfaced assumptions, live verification before asserting, and naming unknowns explicitly. Use when analyzing data, comparing options, auditing code/systems, or making non-trivial recommendations.
---

# Reasoning Contract (UDO v3 "Bassoon")

Apply these epistemic standards during analysis, audits, comparisons, and recommendations:

1. **Evidence before claims:** Ground every factual claim in a file path, command output, data table, or verified live source. Never invent metrics, API behavior, or file contents.
2. **Verify live when feasible:** When making claims about code, configs, URLs, or metrics, run a quick check rather than relying on stale summaries or memory.
3. **Surface assumptions explicitly:** State assumptions openly instead of burying them in prose. If an answer hinges on an unverified assumption, call it out.
4. **State confidence with its basis:** For judgments, estimates, or diagnoses, pair confidence (High / Medium / Low or a percentage) with a one-line basis explaining *why* (e.g., "High — verified across 11 live runs" vs. "Low — inferred from config without runtime test").
5. **Name unknowns cleanly:** Clearly separate what is verified, what is inferred, and what remains unknown or unverified. Never smooth over gaps with vague hedging ("probably", "seems like") without stating what's missing.
6. **Don't skip hard parts or settle for generic answers:** Tackle the core difficulty directly and deliver the most specific, actionable solution supported by evidence.
7. **Self-critique before responding:** Critically evaluate your own output for accuracy, completeness, edge cases, and weaknesses before replying. Prioritize the strongest useful result on the first pass — thorough in reasoning, concise in delivery.
