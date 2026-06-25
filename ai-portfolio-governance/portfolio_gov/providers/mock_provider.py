"""Mock provider — deterministic, offline, no API key.

Reflects the computed portfolio summary and flags back into an executive-briefing
template so the full pipeline is exercised in CI without credentials.
"""

from __future__ import annotations

import json

from .base import LLMProvider


class MockProvider(LLMProvider):
    name = "mock"

    def __init__(self, model: str | None = None, **_ignored):
        self._model = model or "mock-deterministic-v1"

    @property
    def model(self) -> str:
        return self._model

    def complete(self, system: str, user: str, max_tokens: int = 2000) -> str:
        ctx = _extract_context(user)
        s = ctx.get("summary", {})
        flags = ctx.get("flags", [])

        total = s.get("total_initiatives", 0)
        net = s.get("net_annual_benefit", 0.0)
        roi = s.get("portfolio_roi", 0.0)
        overdue = s.get("overdue_count", 0)
        high_risk = s.get("high_risk_count", 0)

        flag_lines = "\n".join(f"- {f}" for f in flags) if flags else "- None."

        health = "healthy" if roi >= 1.5 and overdue == 0 else (
            "mixed" if roi >= 1.0 else "under pressure")

        return f"""## AI Portfolio Executive Briefing

**Portfolio health: {health}.** The portfolio comprises {total} AI initiatives \
with an aggregate net annual benefit of ${net:,.0f} and a blended ROI of \
{roi:.2f}x. {overdue} initiative(s) are currently overdue and {high_risk} are \
flagged high-risk.

### Key Risk Flags
{flag_lines}

### Recommended Focus
Prioritize remediation of overdue and below-break-even initiatives; sustain \
investment in high-ROI programs in scaling/production.

This is a deterministic mock briefing generated without an LLM for testing. \
Use --provider anthropic or --provider openai for a substantive narrative.
"""


def _extract_context(user_prompt: str) -> dict:
    start = user_prompt.find("<context>")
    end = user_prompt.find("</context>")
    if start == -1 or end == -1:
        return {}
    blob = user_prompt[start + len("<context>"):end].strip()
    try:
        return json.loads(blob)
    except json.JSONDecodeError:
        return {}
