"""Tests for the deterministic ROI / schedule math — the key test surface."""

from datetime import date

from portfolio_gov.models import Initiative, InitiativeMetrics, Portfolio


def make_initiative(**overrides):
    base = dict(
        initiative_id="x1",
        name="Test Initiative",
        sponsor="Test Sponsor",
        stage="pilot",
        annual_value_estimate=1000000.0,
        annual_cost=400000.0,
        one_time_investment=600000.0,
        start_date="2024-01-01",
        target_production_date="2024-06-01",
        actual_production_date=None,
        risk_level="medium",
        status_notes="",
    )
    base.update(overrides)
    return Initiative(**base)


def test_net_annual_benefit():
    i = make_initiative(annual_value_estimate=1000000, annual_cost=400000)
    assert i.net_annual_benefit == 600000


def test_roi_ratio():
    # net = 600k; amortized = 400k + 600k/3 = 600k; ROI = 1.0x
    i = make_initiative(
        annual_value_estimate=1000000, annual_cost=400000, one_time_investment=600000
    )
    assert abs(i.roi_ratio - 1.0) < 1e-9


def test_payback_years():
    # one-time 600k / net 600k = 1.0 year
    i = make_initiative(
        annual_value_estimate=1000000, annual_cost=400000, one_time_investment=600000
    )
    assert abs(i.payback_years - 1.0) < 1e-9


def test_payback_infinite_when_no_net_benefit():
    i = make_initiative(annual_value_estimate=300000, annual_cost=400000)
    assert i.payback_years == float("inf")


def test_schedule_slip_with_actual_date_early():
    i = make_initiative(
        target_production_date="2024-06-01",
        actual_production_date="2024-05-20",
        stage="production",
    )
    # delivered 12 days early -> negative slip
    assert i.schedule_slip_days() == -12


def test_schedule_slip_in_flight_overdue():
    i = make_initiative(
        target_production_date="2024-01-01",
        actual_production_date=None,
        stage="pilot",
    )
    as_of = date(2024, 3, 1)
    slip = i.schedule_slip_days(as_of)
    assert slip == (date(2024, 3, 1) - date(2024, 1, 1)).days
    assert i.is_overdue(as_of) is True


def test_production_stage_not_overdue():
    i = make_initiative(stage="production", target_production_date="2020-01-01")
    assert i.is_overdue(date(2024, 1, 1)) is False


def test_metrics_from_initiative():
    i = make_initiative()
    m = InitiativeMetrics.from_initiative(i, date(2024, 7, 1))
    assert m.initiative_id == "x1"
    assert m.is_overdue is True  # target was 2024-06-01, as-of 2024-07-01, pilot


def test_portfolio_summary_aggregates():
    p = Portfolio(initiatives=[
        make_initiative(initiative_id="a", annual_value_estimate=1000000,
                        annual_cost=400000, one_time_investment=600000,
                        risk_level="high", stage="pilot",
                        target_production_date="2024-01-01"),
        make_initiative(initiative_id="b", annual_value_estimate=2000000,
                        annual_cost=500000, one_time_investment=900000,
                        risk_level="low", stage="production",
                        target_production_date="2023-01-01",
                        actual_production_date="2023-01-01"),
    ])
    s = p.summarize(date(2024, 6, 1))
    assert s.total_initiatives == 2
    assert s.total_annual_value == 3000000
    assert s.total_annual_cost == 900000
    assert s.net_annual_benefit == 2100000
    assert s.high_risk_count == 1
    assert s.overdue_count == 1   # only the in-flight pilot past target
    assert s.by_stage == {"pilot": 1, "production": 1}
