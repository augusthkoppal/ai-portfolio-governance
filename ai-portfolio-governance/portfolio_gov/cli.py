"""Command-line interface for the AI portfolio governance tracker.

Usage:
    python -m portfolio_gov.cli --portfolio data/sample_portfolio/portfolio.json
    python -m portfolio_gov.cli --portfolio <file> --provider anthropic --out brief.md
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date

from .models import Portfolio
from .generator import generate_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate an AI portfolio governance briefing."
    )
    parser.add_argument("--portfolio", required=True,
                        help="Path to the portfolio JSON array.")
    parser.add_argument("--provider", default="mock",
                        choices=["mock", "anthropic", "openai"])
    parser.add_argument("--reference-folder", default=_default_reference_folder())
    parser.add_argument("--model", default=None)
    parser.add_argument("--as-of", default=None,
                        help="Evaluate schedule as of this ISO date (default: today).")
    parser.add_argument("--out", default=None, help="Write briefing Markdown here.")
    parser.add_argument("--json-out", default=None,
                        help="Write full structured report as JSON.")
    args = parser.parse_args(argv)

    if not os.path.isfile(args.portfolio):
        print(f"Portfolio file not found: {args.portfolio}", file=sys.stderr)
        return 2

    today = date.fromisoformat(args.as_of) if args.as_of else None
    portfolio = Portfolio.from_json(args.portfolio)
    report = generate_report(
        portfolio,
        provider_name=args.provider,
        reference_folder=args.reference_folder,
        model=args.model,
        today=today,
    )

    s = report.summary
    print(report.executive_briefing)
    print("\n" + "=" * 60)
    print(f"Provider: {report.provider_used} | Model: {report.model_used}")
    print(f"Initiatives: {s.total_initiatives} | Net annual benefit: "
          f"${s.net_annual_benefit:,.0f} | Blended ROI: {s.portfolio_roi:.2f}x")
    print(f"Overdue: {s.overdue_count} | High-risk: {s.high_risk_count} | "
          f"Flags: {len(report.risk_flags)}")

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(report.executive_briefing)
        print(f"\nBriefing written to {args.out}")

    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as fh:
            json.dump(report.to_dict(), fh, indent=2)
        print(f"Structured report written to {args.json_out}")

    return 0


def _default_reference_folder() -> str:
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(here, "data", "reference_docs")


if __name__ == "__main__":
    raise SystemExit(main())
