"""Data models and deterministic metric math for AI initiatives.

All ROI / schedule / governance arithmetic lives here so it is reproducible and
unit-testable independent of any LLM. The LLM later narrates these numbers; it
does not compute them.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import date
from typing import Optional
import json


# Governance stage gates an initiative moves through.
STAGES = ["intake", "discovery", "pilot", "scaling", "production", "sunset"]


@dataclass
class Initiative:
    """A single AI/ML/LLM initiative in the portfolio."""

    initiative_id: str
    name: str
    sponsor: str
    stage: str
    annual_value_estimate: float        # projected annual $ benefit
    annual_cost: float                  # annual run + build cost ($)
    one_time_investment: float          # upfront build cost ($)
    start_date: str                     # ISO date
    target_production_date: str         # ISO date
    actual_production_date: Optional[str] = None
    risk_level: str = "medium"          # low | medium | high
    status_notes: str = ""              # unstructured PM update (LLM reads this)

    # --- Deterministic metrics ---

    @property
    def net_annual_benefit(self) -> float:
        return self.annual_value_estimate - self.annual_cost

    @property
    def roi_ratio(self) -> float:
        """Simple annual ROI = net annual benefit / total annual-equivalent cost.

        Total cost approximated as annual cost + one-time investment amortized
        over a 3-year horizon. A documented simplification.
        """
        amortized = self.annual_cost + (self.one_time_investment / 3.0)
        if amortized <= 0:
            return 0.0
        return self.net_annual_benefit / amortized

    @property
    def payback_years(self) -> float:
        """Years to recoup the one-time investment from net annual benefit."""
        if self.net_annual_benefit <= 0:
            return float("inf")
        return self.one_time_investment / self.net_annual_benefit

    def schedule_slip_days(self, today: Optional[date] = None) -> int:
        """Positive = late. Uses actual production date if present, else compares
        target to `today` for in-flight initiatives.
        """
        target = date.fromisoformat(self.target_production_date)
        if self.actual_production_date:
            actual = date.fromisoformat(self.actual_production_date)
            return (actual - target).days
        today = today or date.today()
        if self.stage == "production":
            return 0
        # In-flight and past target -> slipping
        return max((today - target).days, 0)

    def is_overdue(self, today: Optional[date] = None) -> bool:
        return (self.stage not in ("production", "sunset")
                and self.schedule_slip_days(today) > 0)


@dataclass
class InitiativeMetrics:
    """Computed metrics packaged for the prompt and the report."""

    initiative_id: str
    name: str
    stage: str
    net_annual_benefit: float
    roi_ratio: float
    payback_years: float
    schedule_slip_days: int
    is_overdue: bool
    risk_level: str

    @classmethod
    def from_initiative(cls, i: Initiative, today: Optional[date] = None) -> "InitiativeMetrics":
        return cls(
            initiative_id=i.initiative_id,
            name=i.name,
            stage=i.stage,
            net_annual_benefit=i.net_annual_benefit,
            roi_ratio=i.roi_ratio,
            payback_years=i.payback_years,
            schedule_slip_days=i.schedule_slip_days(today),
            is_overdue=i.is_overdue(today),
            risk_level=i.risk_level,
        )

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class PortfolioSummary:
    """Aggregate metrics across the whole portfolio."""

    total_initiatives: int
    total_annual_value: float
    total_annual_cost: float
    total_one_time_investment: float
    net_annual_benefit: float
    portfolio_roi: float
    overdue_count: int
    high_risk_count: int
    by_stage: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class GovernanceReport:
    """The generated output."""

    summary: PortfolioSummary
    metrics: list[InitiativeMetrics]
    provider_used: str
    model_used: str
    executive_briefing: str = ""
    risk_flags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "summary": self.summary.to_dict(),
            "metrics": [m.to_dict() for m in self.metrics],
            "provider_used": self.provider_used,
            "model_used": self.model_used,
            "executive_briefing": self.executive_briefing,
            "risk_flags": self.risk_flags,
        }


@dataclass
class Portfolio:
    initiatives: list[Initiative] = field(default_factory=list)

    @classmethod
    def from_json(cls, path: str) -> "Portfolio":
        with open(path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        inits = [Initiative(**i) for i in raw]
        return cls(initiatives=inits)

    def summarize(self, today: Optional[date] = None) -> PortfolioSummary:
        total_value = sum(i.annual_value_estimate for i in self.initiatives)
        total_cost = sum(i.annual_cost for i in self.initiatives)
        total_onetime = sum(i.one_time_investment for i in self.initiatives)
        net = total_value - total_cost

        amortized = total_cost + (total_onetime / 3.0)
        portfolio_roi = (net / amortized) if amortized > 0 else 0.0

        by_stage: dict[str, int] = {}
        for i in self.initiatives:
            by_stage[i.stage] = by_stage.get(i.stage, 0) + 1

        overdue = sum(1 for i in self.initiatives if i.is_overdue(today))
        high_risk = sum(1 for i in self.initiatives if i.risk_level == "high")

        return PortfolioSummary(
            total_initiatives=len(self.initiatives),
            total_annual_value=total_value,
            total_annual_cost=total_cost,
            total_one_time_investment=total_onetime,
            net_annual_benefit=net,
            portfolio_roi=portfolio_roi,
            overdue_count=overdue,
            high_risk_count=high_risk,
            by_stage=by_stage,
        )
