"""Tests for governance rules and end-to-end report generation."""

import os
from datetime import date

from portfolio_gov.models import Portfolio
from portfolio_gov.risk_rules import evaluate_flags
from portfolio_gov.generator import generate_report
from tests.test_models import make_initiative

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTFOLIO = os.path.join(REPO_ROOT, "data", "sample_portfolio", "portfolio.json")
REFERENCE = os.path.join(REPO_ROOT, "data", "reference_docs")

# Fixed evaluation date so schedule-based assertions are deterministic.
AS_OF = date(2024, 4, 1)


def test_below_breakeven_flagged():
    p = Portfolio(initiatives=[
        make_initiative(name="WeakROI", annual_value_estimate=300000,
                        annual_cost=400000, one_time_investment=500000),
    ])
    flags = evaluate_flags(p, AS_OF)
    assert any("break-even" in f for f in flags)


def test_schedule_slip_flagged():
    p = Portfolio(initiatives=[
        make_initiative(name="LateOne", stage="pilot",
                        target_production_date="2024-01-01"),
    ])
    flags = evaluate_flags(p, AS_OF)
    assert any("Schedule slip" in f for f in flags)


def test_high_risk_in_production_flagged():
    p = Portfolio(initiatives=[
        make_initiative(name="RiskyProd", stage="production", risk_level="high",
                        target_production_date="2023-01-01",
                        actual_production_date="2023-01-01"),
    ])
    flags = evaluate_flags(p, AS_OF)
    assert any("high-risk" in f and "production" in f for f in flags)


def test_healthy_initiative_no_flags():
    p = Portfolio(initiatives=[
        make_initiative(name="Healthy", stage="production",
                        annual_value_estimate=5000000, annual_cost=1000000,
                        one_time_investment=1500000, risk_level="low",
                        target_production_date="2023-06-01",
                        actual_production_date="2023-05-15"),
    ])
    flags = evaluate_flags(p, AS_OF)
    assert flags == []


def test_end_to_end_sample_portfolio_mock():
    p = Portfolio.from_json(PORTFOLIO)
    report = generate_report(p, provider_name="mock",
                             reference_folder=REFERENCE, today=AS_OF)
    assert report.provider_used == "mock"
    assert report.summary.total_initiatives == 5
    assert "Executive Briefing" in report.executive_briefing
    # The sample portfolio is intentionally mixed -> should produce some flags.
    assert len(report.risk_flags) >= 1
    # Aggregate net benefit is strongly positive in the sample.
    assert report.summary.net_annual_benefit > 0


def test_report_to_dict_roundtrips():
    p = Portfolio.from_json(PORTFOLIO)
    report = generate_report(p, provider_name="mock",
                             reference_folder=REFERENCE, today=AS_OF)
    d = report.to_dict()
    assert "summary" in d and "metrics" in d
    assert len(d["metrics"]) == 5
    assert d["model_used"]
