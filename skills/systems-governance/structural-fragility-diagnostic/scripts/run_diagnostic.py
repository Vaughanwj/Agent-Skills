"""
Structural fragility diagnostic runner.

Usage:
  python run_diagnostic.py --input case.json

Input: JSON file matching the diagnostic input schema (see SKILL.md).
Output: Diagnostic report printed to stdout.

This script handles the mechanical parts — data validation, divergence
calculation, and precondition checking — so the agent can focus on
interpretation and report writing.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


TREND_SCORE = {"up": 1, "flat": 0, "down": -1}

DIVERGENCE_THRESHOLDS = {
    "CRITICAL": 1.5,
    "HIGH": 0.8,
    "MODERATE": 0.3,
    "LOW": -0.3,
    # anything below LOW threshold is NEGATIVE
}


@dataclass
class FoundationResult:
    name: str
    surface_trend: str
    structural_trend: str
    divergence_score: float
    divergence_rating: str


@dataclass
class DiagnosticResult:
    system_name: str
    foundation_results: list[FoundationResult]
    overall_divergence: str
    p1_met: bool
    p2_met: bool
    p3_met: bool
    g1_status: str
    g2_status: str
    g3_status: str
    g4_status: str


def avg_trend(indicators: list[dict]) -> float:
    """Convert a list of {period, value, trend} to an average trend score."""
    scores = [TREND_SCORE.get(str(ind.get("trend", "flat")).lower(), 0) for ind in indicators]
    return sum(scores) / len(scores) if scores else 0.0


def rate_divergence(score: float) -> str:
    if score >= DIVERGENCE_THRESHOLDS["CRITICAL"]:
        return "CRITICAL"
    if score >= DIVERGENCE_THRESHOLDS["HIGH"]:
        return "HIGH"
    if score >= DIVERGENCE_THRESHOLDS["MODERATE"]:
        return "MODERATE"
    if score >= DIVERGENCE_THRESHOLDS["LOW"]:
        return "LOW"
    return "NEGATIVE"


def severity_rank(rating: str) -> int:
    return {"CRITICAL": 4, "HIGH": 3, "MODERATE": 2, "LOW": 1, "NEGATIVE": 0}.get(rating, 0)


def run_diagnostic(data: dict[str, Any]) -> DiagnosticResult:
    context = data.get("context", {})
    surface_indicators = data.get("surface_indicators", [])
    structural_foundations = data.get("structural_foundations", [])

    # Build surface trend map (by name)
    surface_map: dict[str, float] = {}
    for si in surface_indicators:
        surface_map[si["name"]] = avg_trend(si.get("indicators", []))

    # Step 1: divergence per foundation
    foundation_results: list[FoundationResult] = []
    for foundation in structural_foundations:
        name = foundation["name"]
        struct_score = avg_trend(foundation.get("indicators", []))
        # Use matched surface indicator if available, else average of all surfaces
        surf_score = surface_map.get(name, sum(surface_map.values()) / len(surface_map) if surface_map else 0.0)
        div_score = surf_score - struct_score
        rating = rate_divergence(div_score)

        struct_trend = "up" if struct_score > 0.2 else ("down" if struct_score < -0.2 else "flat")
        surf_trend = "up" if surf_score > 0.2 else ("down" if surf_score < -0.2 else "flat")

        foundation_results.append(FoundationResult(
            name=name,
            surface_trend=surf_trend,
            structural_trend=struct_trend,
            divergence_score=round(div_score, 3),
            divergence_rating=rating,
        ))

    # Overall divergence: worst foundation
    overall = max(foundation_results, key=lambda r: severity_rank(r.divergence_rating)).divergence_rating \
        if foundation_results else "LOW"

    # Step 2: trap preconditions
    p1 = not bool(context.get("known_resilience_target", False))
    p2 = bool(context.get("path_dependency", False))
    lag_str = str(context.get("knowledge_generation_lag", "")).lower()
    crisis_str = str(context.get("crisis_window", "")).lower()
    # Heuristic: if lag is "years" or "decades" and crisis is "months", P3 is met
    p3 = ("year" in lag_str or "decade" in lag_str) and ("month" in crisis_str or "quarter" in crisis_str)

    # Step 3: governance — look for explicit governance field or infer from foundations
    gov_map: dict[str, str] = context.get("governance", {})
    g1 = gov_map.get("shared_reality", "Unknown")
    g2 = gov_map.get("rule_of_law", "Unknown")
    g3 = gov_map.get("redundancy_and_slack", "Unknown")
    g4 = gov_map.get("recovery_capacity", "Unknown")

    return DiagnosticResult(
        system_name=context.get("system_name", "Unnamed system"),
        foundation_results=foundation_results,
        overall_divergence=overall,
        p1_met=p1, p2_met=p2, p3_met=p3,
        g1_status=g1, g2_status=g2, g3_status=g3, g4_status=g4,
    )


def format_report(result: DiagnosticResult) -> str:
    trap_count = sum([result.p1_met, result.p2_met, result.p3_met])
    trap_label = {3: "FULL TRAP (all 3 met)", 2: "PARTIAL TRAP (2/3)", 1: "PARTIAL (1/3)", 0: "NOT A TRAP"}.get(trap_count, "UNKNOWN")

    flagged = [r for r in result.foundation_results if r.divergence_rating in ("HIGH", "CRITICAL")]

    lines = [
        "# Structural Fragility Diagnostic Report",
        f"System: {result.system_name}",
        "",
        "## Divergence Signal",
        f"Overall: {result.overall_divergence}",
        "",
        "| Foundation | Surface Trend | Structural Trend | Divergence |",
        "|------------|--------------|------------------|------------|",
    ]
    for r in result.foundation_results:
        lines.append(f"| {r.name} | {r.surface_trend} | {r.structural_trend} | {r.divergence_rating} |")

    lines += [
        "",
        "## Flagged Degrading Foundations",
    ]
    if flagged:
        for r in flagged:
            lines.append(f"- **{r.name}** (divergence: {r.divergence_rating})")
    else:
        lines.append("No foundations show critical divergence.")

    lines += [
        "",
        "## Coupled-Trap Precondition Check",
        "| Precondition | Status |",
        "|---|---|",
        f"| P1 — Unknown resilience target | {'MET' if result.p1_met else 'NOT MET'} |",
        f"| P2 — Path dependency | {'MET' if result.p2_met else 'NOT MET'} |",
        f"| P3 — Knowledge generation lag | {'MET' if result.p3_met else 'NOT MET'} |",
        "",
        f"Trap condition: {trap_label}",
        "",
        "## Four-Precondition Governance Check",
        "| Condition | Status |",
        "|---|---|",
        f"| G1 — Shared reality | {result.g1_status} |",
        f"| G2 — Rule of law | {result.g2_status} |",
        f"| G3 — Redundancy and slack | {result.g3_status} |",
        f"| G4 — Recovery capacity | {result.g4_status} |",
        "",
        "## Interpretation",
        "[Agent: write 2–4 sentences synthesising the above. State overall fragility level,",
        "whether a coupled trap is present, and what type of intervention the diagnostic suggests.]",
        "",
        "## Limitations",
        "[Agent: note data quality issues, missing fields, or assumptions made.]",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the structural fragility diagnostic.")
    parser.add_argument("--input", required=True, type=Path, help="JSON input file")
    args = parser.parse_args()

    if not args.input.exists():
        print(f"ERROR: {args.input} not found", file=sys.stderr)
        sys.exit(1)

    with args.input.open(encoding="utf-8") as f:
        data = json.load(f)

    result = run_diagnostic(data)
    print(format_report(result))


if __name__ == "__main__":
    main()
