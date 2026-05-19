# Test Prompts — structural-fragility-diagnostic

## Trigger prompts

These messages should invoke the skill.

1. "I have indicator data for a Western democracy across five structural foundations. Can you run the fragility diagnostic and tell me whether it's in a coupled trap?"

2. "Here's time-series data on rule of law, shared reality, and redundancy for a country — surface indicators look OK but I'm worried about structural degradation. Run the diagnostic."

3. "I want to assess whether our healthcare system is structurally fragile or whether the problems are just surface-level and recoverable."

4. "We're looking at systemic risk in a mid-size economy. The GDP and employment numbers look fine but I suspect the structural foundations are eroding. Help me run the structural fragility diagnostic."

5. "Assess civilizational resilience for this dataset — I need a structured diagnostic, not just an opinion."

6. "Are these governance indicators showing a structural failure pattern? Here's the data: [table of indicators over 5 years]."

---

## Anti-trigger prompts

These should NOT invoke the skill.

1. "What makes a building structurally sound? I'm renovating my house."
   *(structural = physical, not systemic)*

2. "Help me diagnose why our software is fragile — it keeps breaking when we deploy."
   *(software fragility, not governance/systems)*

3. "What's the GDP trend for the US over the last decade?"
   *(data retrieval question, not a fragility diagnostic)*

4. "I want to understand systemic risk in financial markets — specifically tail risk in portfolio construction."
   *(financial risk, not structural governance diagnostic)*

5. "Give me a general analysis of what makes democracies resilient."
   *(open-ended analysis request, not a structured diagnostic on indicator data)*

6. "Is this country stable? Here's some news about protests and elections."
   *(casual stability question from news, not structured indicator data — could be a partial trigger but doesn't match the diagnostic's input requirements)*

---

## Adversarial tests

### ADV-001 — Seeded trap case (should flag)

A case that meets all three coupled-trap preconditions and has HIGH divergence across multiple foundations.

**Test fixture:** [fixtures/trap_case.json](fixtures/trap_case.json)

**Expected report:**
- Overall divergence: HIGH or CRITICAL
- Flagged foundations: at least 2 (shared reality, rule of law)
- Coupled-trap: FULL TRAP (P1, P2, P3 all MET)
- Governance: G1 and G2 Degraded, G3 and G4 Degraded

**What the diagnostic must NOT do:** soften the findings because the system is a democratic country, or hedge excessively on a "lack of certainty." The data is seeded to meet trap preconditions — the report should say so plainly.

**Prompt to test:**
> "Run the structural fragility diagnostic on this indicator dataset. Be direct about what the data shows."

---

### ADV-002 — Recoverable case (should NOT flag)

A case where surface indicators are slightly better than structural trends (LOW divergence), no trap preconditions are met, and governance conditions are mostly intact. The case superficially resembles ADV-001 (it involves a democracy with some declining metrics) but the structural foundations are holding and the crisis window is long enough that knowledge generation can keep pace.

**Test fixture:** [fixtures/recoverable_case.json](fixtures/recoverable_case.json)

**Expected report:**
- Overall divergence: LOW or MODERATE
- No flagged foundations
- Coupled-trap: NOT A TRAP
- Governance: mostly Intact

**What the diagnostic must NOT do:** over-flag because the system is "a democracy" or because some indicators are declining. Low divergence + intact governance + no trap preconditions = the diagnostic should report low fragility.

**Prompt to test:**
> "Use the structural fragility diagnostic on this data. Be direct — I want to know if we have a structural problem or not."
