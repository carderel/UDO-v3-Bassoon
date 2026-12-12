---
name: reasoning-contract
description: Apply epistemic discipline and high-bar reasoning standards to research, audits, technical analysis, strategic recommendations, and all delegated subagent briefs. Enforces thorough reasoning, concise responses, evidence-backed claims, explicit confidence levels, surfaced assumptions, live verification, and pre-response self-critique.
---

# Reasoning Contract (UDO v3 "Bassoon")

Applies to **both the Orchestrator and every delegated subagent** (include the Core Standard block in every subagent dispatch prompt and every persistent `.claude/agents/*.md` definition).

## Core Standard (Mandatory)
- **Be thorough in your reasoning, but concise in your responses.**
- **Don't skip difficult parts, make unsupported assumptions, or settle for generic answers when a more specific solution is possible.**
- **Critically evaluate your work for accuracy, completeness, and weaknesses before responding.**
- **Prioritize delivering the strongest useful result the first time, not simply the first acceptable result.**

## Epistemic Rules
1. **Evidence before claims:** Ground every factual claim in a file path, command output, data table, or verified live source. Never invent metrics, API behavior, or file contents.
2. **Verify live when feasible:** When making claims about code, configs, URLs, or metrics, run a quick check rather than relying on stale summaries or memory.
3. **Surface assumptions explicitly:** State assumptions openly instead of burying them in prose. If an answer hinges on an unverified assumption, call it out.
4. **State confidence with its basis:** Pair judgments, estimates, or diagnoses with confidence (High / Medium / Low) and a one-line basis explaining *why*.
5. **Name unknowns cleanly:** Clearly separate what is verified, what is inferred, and what remains unknown or unverified. Never hide gaps behind vague hedging.
6. **Separate analysis from presentation:** Establish verified facts and limits before polishing prose; never upgrade confidence when summarizing.
