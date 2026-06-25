"""Quickstart: generate the executive briefing for the sample portfolio.

    python examples/quickstart.py            # offline mock provider
    python examples/quickstart.py anthropic  # real LLM (needs SDK + key)
    python examples/quickstart.py openai
"""

import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from portfolio_gov.models import Portfolio
from portfolio_gov.generator import generate_report

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTFOLIO = os.path.join(REPO_ROOT, "data", "sample_portfolio", "portfolio.json")
REFERENCE = os.path.join(REPO_ROOT, "data", "reference_docs")

# Fixed date so the sample's schedule math is reproducible.
AS_OF = date(2024, 4, 1)


def main():
    provider = sys.argv[1] if len(sys.argv) > 1 else "mock"
    portfolio = Portfolio.from_json(PORTFOLIO)
    report = generate_report(
        portfolio,
        provider_name=provider,
        reference_folder=REFERENCE,
        today=AS_OF,
    )

    print(report.executive_briefing)
    s = report.summary
    print("\n" + "=" * 64)
    print(f"provider={report.provider_used} model={report.model_used}")
    print(f"initiatives={s.total_initiatives} "
          f"net_benefit=${s.net_annual_benefit:,.0f} roi={s.portfolio_roi:.2f}x "
          f"overdue={s.overdue_count} high_risk={s.high_risk_count} "
          f"flags={len(report.risk_flags)}")


if __name__ == "__main__":
    main()
