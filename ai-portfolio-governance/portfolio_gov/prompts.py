"""Prompt construction for the executive briefing."""

from __future__ import annotations

import json

from .models import Portfolio, PortfolioSummary, InitiativeMetrics
from .retrieval import Chunk


SYSTEM_PROMPT = """You are a chief-of-staff analyst preparing an executive \
briefing on an enterprise AI initiative portfolio for senior leadership.

Rules:
- Treat the provided computed metrics (ROI, net benefit, schedule slip, flags) as \
authoritative. Do not recompute or contradict them.
- Synthesize the unstructured PM status notes into concise insight; surface \
emerging risks that the deterministic flags may not capture.
- Where governance-policy excerpts are relevant, reference them.
- Be balanced and executive-ready: lead with portfolio health, then highlight \
the few things that need a decision.

Produce a Markdown briefing with:
1. Portfolio Health Summary
2. ROI & Value Highlights
3. Schedule & Delivery Risks
4. Risk Flags & Emerging Concerns (incorporate the status notes)
5. Recommended Leadership Actions
"""


def build_user_prompt(
    portfolio: Portfolio,
    summary: PortfolioSummary,
    metrics: list[InitiativeMetrics],
    flags: list[str],
    policy_chunks: list[Chunk],
) -> str:
    context = {
        "summary": summary.to_dict(),
        "flags": flags,
    }

    policy_text = "\n\n".join(f"[{c.source}] {c.text}" for c in policy_chunks) \
        or "No policy excerpts retrieved."

    return f"""Prepare an executive briefing for the AI portfolio below.

## Portfolio summary (computed)
- Initiatives: {summary.total_initiatives}
- Total annual value: ${summary.total_annual_value:,.0f}
- Total annual cost: ${summary.total_annual_cost:,.0f}
- One-time investment: ${summary.total_one_time_investment:,.0f}
- Net annual benefit: ${summary.net_annual_benefit:,.0f}
- Blended portfolio ROI: {summary.portfolio_roi:.2f}x
- Overdue initiatives: {summary.overdue_count}
- High-risk initiatives: {summary.high_risk_count}
- Stage distribution: {json.dumps(summary.by_stage)}

## Per-initiative metrics (computed)
{_format_metrics(metrics)}

## Deterministic risk flags (authoritative)
{_format_flags(flags)}

## Unstructured PM status notes (synthesize these)
{_format_notes(portfolio)}

## Relevant governance-policy excerpts (retrieved)
{policy_text}

## Machine-readable context (grounding — do not echo verbatim)
<context>
{json.dumps(context)}
</context>

Write the briefing now.
"""


def _format_metrics(metrics: list[InitiativeMetrics]) -> str:
    lines = []
    for m in metrics:
        payback = ("never" if m.payback_years == float("inf")
                   else f"{m.payback_years:.1f}y")
        lines.append(
            f"- {m.name} (stage={m.stage}, risk={m.risk_level}): "
            f"net ${m.net_annual_benefit:,.0f}, ROI {m.roi_ratio:.2f}x, "
            f"payback {payback}, slip {m.schedule_slip_days}d"
        )
    return "\n".join(lines)


def _format_flags(flags: list[str]) -> str:
    if not flags:
        return "- None triggered."
    return "\n".join(f"- {f}" for f in flags)


def _format_notes(portfolio: Portfolio) -> str:
    lines = []
    for i in portfolio.initiatives:
        if i.status_notes:
            lines.append(f"- {i.name}: {i.status_notes}")
    return "\n".join(lines) or "(no status notes provided)"
