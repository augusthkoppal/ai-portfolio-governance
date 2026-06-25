"""Orchestration for the portfolio governance briefing.

    from portfolio_gov.generator import generate_report
    report = generate_report(portfolio, provider_name="mock")
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from .models import Portfolio, GovernanceReport, InitiativeMetrics
from .risk_rules import evaluate_flags
from .retrieval import ReferenceRetriever
from .prompts import SYSTEM_PROMPT, build_user_prompt
from .providers import get_provider


def generate_report(
    portfolio: Portfolio,
    provider_name: str = "mock",
    reference_folder: str | None = None,
    model: str | None = None,
    api_key: str | None = None,
    today: Optional[date] = None,
    max_tokens: int = 2500,
) -> GovernanceReport:
    """Generate a governance report + executive briefing for a portfolio.

    Steps: compute summary + per-initiative metrics, apply deterministic flags,
    retrieve relevant policy, then call the LLM for the narrative briefing.
    """
    summary = portfolio.summarize(today)
    metrics = [InitiativeMetrics.from_initiative(i, today) for i in portfolio.initiatives]
    flags = evaluate_flags(portfolio, today)

    policy_chunks = []
    if reference_folder:
        retriever = ReferenceRetriever.from_folder(reference_folder)
        query = "AI portfolio governance ROI stage gate risk " + " ".join(flags)
        policy_chunks = retriever.retrieve(query, k=3)

    provider = get_provider(provider_name, model=model, api_key=api_key)
    user_prompt = build_user_prompt(portfolio, summary, metrics, flags, policy_chunks)
    briefing = provider.complete(SYSTEM_PROMPT, user_prompt, max_tokens=max_tokens)

    return GovernanceReport(
        summary=summary,
        metrics=metrics,
        provider_used=provider.name,
        model_used=provider.model,
        executive_briefing=briefing,
        risk_flags=flags,
    )
