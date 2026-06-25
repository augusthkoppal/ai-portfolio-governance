"""Deterministic governance risk rules.

Produces hard, explainable portfolio risk flags from the computed metrics, before
any LLM involvement. A steering committee can read this file and know exactly what
triggers each flag.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from .models import Portfolio, Initiative


THRESHOLDS = {
    "min_roi_ratio": 1.0,          # below 1.0x => costs exceed benefits
    "max_payback_years": 3.0,      # payback beyond 3 years is a concern
    "max_slip_days": 60,           # >60 days late is a material slip
}


def evaluate_flags(portfolio: Portfolio, today: Optional[date] = None) -> list[str]:
    """Return human-readable governance risk flags across the portfolio."""
    flags: list[str] = []
    t = THRESHOLDS

    for i in portfolio.initiatives:
        # Negative / weak ROI
        if i.roi_ratio < t["min_roi_ratio"]:
            flags.append(
                f"[{i.name}] ROI of {i.roi_ratio:.2f}x is below break-even "
                f"({t['min_roi_ratio']:.1f}x) — projected costs outweigh benefits."
            )

        # Long payback
        if i.payback_years > t["max_payback_years"]:
            payback = ("never" if i.payback_years == float("inf")
                       else f"{i.payback_years:.1f} yrs")
            flags.append(
                f"[{i.name}] Payback period ({payback}) exceeds the "
                f"{t['max_payback_years']:.0f}-year guideline."
            )

        # Schedule slip
        slip = i.schedule_slip_days(today)
        if slip > t["max_slip_days"]:
            flags.append(
                f"[{i.name}] Schedule slip of {slip} days exceeds the "
                f"{t['max_slip_days']}-day threshold."
            )

        # High risk in advanced stage
        if i.risk_level == "high" and i.stage in ("scaling", "production"):
            flags.append(
                f"[{i.name}] Marked high-risk while already in '{i.stage}' — "
                f"warrants enhanced monitoring."
            )

    # Portfolio-level concentration check
    summary = portfolio.summarize(today)
    if summary.total_initiatives and summary.high_risk_count / summary.total_initiatives > 0.4:
        flags.append(
            f"Portfolio concentration: {summary.high_risk_count} of "
            f"{summary.total_initiatives} initiatives are high-risk (>40%)."
        )

    return flags
