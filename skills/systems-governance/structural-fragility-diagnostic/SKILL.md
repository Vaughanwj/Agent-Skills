---
name: structural-fragility-diagnostic
description: >
  Runs the structural fragility diagnostic on indicator data: surface-vs-structural
  divergence, coupled-trap precondition checklist, four-precondition governance check.
  Produces a fixed-schema fragility report. Use whenever assessing systemic resilience,
  societal stability, civilizational risk, or whether a system is approaching a
  structural failure mode — even if the user doesn't use those exact words.
---

# Structural Fragility Diagnostic

This skill runs a structured diagnostic over time-series indicator data and produces a fixed-schema fragility report. It is a **diagnostic form, not a freeform analysis lens** — inputs, procedures, and outputs all follow a fixed schema defined in [references/diagnostic-procedure.md](references/diagnostic-procedure.md).

The diagnostic detects a specific failure pattern: surface indicators (metrics that are visible, frequently measured, and acted upon) diverging from structural foundations (the underlying capacities that make recovery possible). When this divergence is large and several preconditions are met, the system is in a *coupled trap* — a state where interventions targeted at surface indicators actively consume structural capacity, making eventual collapse faster and more severe.

Read [references/diagnostic-procedure.md](references/diagnostic-procedure.md) before running the diagnostic. The procedure there is the authoritative source; these instructions are orientation.

## When to apply

Apply this skill when the user provides or describes:
- Time-series indicator data for a social, political, economic, or institutional system
- A request to assess whether a system is "fragile", "at risk", "near collapse", or "in decline"
- A question about whether current interventions are sustainable or counterproductive
- Scenario data where some metrics look stable while others are deteriorating
- Governance failure analysis or resilience assessment

## Inputs (fixed schema)

You need the user to provide or describe:

```
Inputs:
  structural_foundations:          # list of 2–6 foundations being assessed
    - name: <string>               # e.g. "shared reality", "rule of law"
      indicators:                  # time series, at least 3 points
        - {period: <label>, value: <0.0–1.0 or descriptive>, trend: up|flat|down}
  
  surface_indicators:              # what's being managed / publicly measured
    - name: <string>
      indicators:
        - {period: <label>, value: <0.0–1.0 or descriptive>, trend: up|flat|down}
  
  context:
    system_name: <string>          # what system is being assessed
    crisis_window: <string>        # how long before crisis point? (e.g. "12–18 months")
    known_resilience_target: <bool>  # does the system have a defined recovery target?
    path_dependency: <bool>          # is it locked in to existing systems?
    knowledge_generation_lag: <string>  # how long to generate new knowledge/institutions?
```

If the user provides data in any other format (prose, table, bullet list), extract these fields from it before running the diagnostic. Ask for clarification only if a required field is completely absent.

## Procedure

Run all three analytical steps. Do not skip any.

### Step 1 — Surface-vs-structural divergence

For each structural foundation, compute or estimate a divergence signal:
- Compare the trend of surface indicators (improving, stable, or deteriorating) against the trend of the corresponding structural foundation
- A **positive divergence** means surface looks better than the structural basis warrants — a warning signal
- A **negative divergence** means surface looks worse but structure is intact — may be recoverable
- A **neutral** reading means surface and structural trends are aligned (either both improving or both declining consistently)

Assign each foundation a divergence rating: `HIGH`, `MODERATE`, `LOW`, `NEGATIVE`.

### Step 2 — Coupled-trap precondition checklist

Check all three preconditions. Each is either **MET** or **NOT MET**:

| Precondition | Met if... |
|---|---|
| **P1 — Unknown resilience target** | The system lacks a defined, agreed-upon recovery target or goal state |
| **P2 — Path dependency on existing systems** | The system cannot adopt alternative approaches without dismantling current infrastructure or institutions |
| **P3 — Knowledge generation lag** | The time required to build new institutional knowledge or capacity exceeds the crisis window |

A coupled trap is indicated when **all three** are MET. Two-of-three is a partial trap. One or zero is not a trap condition.

### Step 3 — Four-precondition governance check

Check the four structural governance conditions (see [references/diagnostic-procedure.md](references/diagnostic-procedure.md) §3 for definitions):

| Condition | Status |
|---|---|
| **G1 — Shared reality** | Degraded / Intact / Unknown |
| **G2 — Rule of law and accountability** | Degraded / Intact / Unknown |
| **G3 — Redundancy and slack** | Degraded / Intact / Unknown |
| **G4 — Recovery capacity** | Degraded / Intact / Unknown |

Any condition rated Degraded reduces the system's ability to escape the trap even if surface interventions succeed.

## Output format

Produce **exactly this report structure**. Do not add sections or change field names:

```
# Structural Fragility Diagnostic Report
System: [system_name]
Date: [today's date]

## Divergence Signal
Overall: [CRITICAL | HIGH | MODERATE | LOW | NEGATIVE]
[One sentence: what the divergence pattern means for this system]

| Foundation | Surface Trend | Structural Trend | Divergence |
|------------|--------------|------------------|------------|
| [name]     | [trend]      | [trend]          | [HIGH/MODERATE/LOW/NEGATIVE] |

## Flagged Degrading Foundations
[List only foundations rated HIGH or CRITICAL divergence. For each:]
- **[Foundation name]** (divergence: [rating])
  Observation: [what the indicator data shows]
  Implication: [what this means for system resilience]

If none: "No foundations show critical divergence."

## Coupled-Trap Precondition Check
| Precondition | Status | Evidence |
|---|---|---|
| P1 — Unknown resilience target | MET / NOT MET | [brief evidence from inputs] |
| P2 — Path dependency | MET / NOT MET | [brief evidence] |
| P3 — Knowledge generation lag | MET / NOT MET | [brief evidence] |

Trap condition: [FULL TRAP (all 3 met) | PARTIAL TRAP (2/3) | NOT A TRAP (0–1)]

## Four-Precondition Governance Check
| Condition | Status | Evidence |
|---|---|---|
| G1 — Shared reality | Degraded / Intact / Unknown | [evidence] |
| G2 — Rule of law | Degraded / Intact / Unknown | [evidence] |
| G3 — Redundancy and slack | Degraded / Intact / Unknown | [evidence] |
| G4 — Recovery capacity | Degraded / Intact / Unknown | [evidence] |

## Interpretation
[2–4 sentences synthesising the three steps. State clearly whether a structural fragility
pattern is present, at what severity, and what type of intervention the diagnostic
suggests is warranted — structural (addressing foundations) vs. surface (managing symptoms).]

## Limitations
[1–2 sentences on data quality, missing information, or assumptions made during the diagnostic.]
```

Do not editorialize beyond this structure. The report is a diagnostic instrument, not an opinion piece.
