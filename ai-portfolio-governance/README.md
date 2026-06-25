# AI Portfolio Governance & ROI Tracker

Tracks a portfolio of enterprise AI/ML/LLM initiatives, computes ROI, payback,
schedule, and governance metrics **deterministically**, and uses an LLM to
generate an **executive briefing** that synthesizes unstructured PM status notes
and surfaces emerging risks.

Provider-agnostic — runs on **Anthropic (Claude)** or **OpenAI (GPT)**, with an
offline **mock provider** so the full pipeline (and its 15 tests) runs with **no
API key**.

> **Design principle:** every financial and schedule metric is computed in
> auditable, unit-tested Python. The LLM is given those numbers as authoritative
> inputs and is responsible only for narrative synthesis — turning a wall of
> metrics and status notes into a briefing leadership can act on. This is exactly
> the split you want when the output drives real investment decisions.

---

## What it does

```
  Portfolio JSON (initiatives + unstructured status notes)
        │
        ▼
  ┌──────────────────────┐  deterministic metrics: ROI, payback,
  │  models.py           │  net benefit, schedule slip, portfolio rollup
  └──────────┬───────────┘
             │
  ┌──────────▼───────────┐  hard governance flags: below-breakeven ROI,
  │  risk_rules.py       │  schedule slips, risk concentration, MRM triggers
  └──────────┬───────────┘
             │
  ┌──────────▼───────────┐  RAG: pull relevant governance-policy excerpts
  │  retrieval.py        │
  └──────────┬───────────┘
             │
  ┌──────────▼───────────┐         ┌─────────────────────┐
  │  generator.py        │────────▶│  providers/          │
  │  (orchestration)     │         │  anthropic|openai|mock│
  └──────────┬───────────┘         └─────────────────────┘
             │
  ┌──────────▼───────────┐  Executive briefing (Markdown) +
  │  GovernanceReport    │  structured metrics + flags
  └──────────────────────┘
```

See [`docs/architecture.md`](docs/architecture.md).

---

## Quickstart

No API key needed (offline mock provider). The sample uses fixed dates, so pass
`--as-of` for reproducible schedule math:

```bash
git clone <your-repo-url> ai-portfolio-governance
cd ai-portfolio-governance

python -m portfolio_gov.cli \
  --portfolio data/sample_portfolio/portfolio.json \
  --provider mock \
  --as-of 2024-04-01
```

You'll get an executive briefing over a 5-initiative portfolio (net annual
benefit ~$21.6M, blended ROI ~1.99x) that automatically flags the below-breakeven
claims-triage pilot running 61 days late, the thin-value marketing initiative with
a 6-year payback, and the high-risk fraud system in production.

### Run against a real LLM

```bash
pip install anthropic                 # or: pip install openai
export ANTHROPIC_API_KEY=sk-ant-...   # or OPENAI_API_KEY=sk-...

python -m portfolio_gov.cli \
  --portfolio data/sample_portfolio/portfolio.json \
  --provider anthropic \
  --as-of 2024-04-01 \
  --out briefing.md
```

---

## Library usage

```python
from datetime import date
from portfolio_gov.models import Portfolio
from portfolio_gov.generator import generate_report

portfolio = Portfolio.from_json("data/sample_portfolio/portfolio.json")

report = generate_report(
    portfolio,
    provider_name="anthropic",          # "openai" | "mock"
    reference_folder="data/reference_docs",
    today=date(2024, 4, 1),
)

print(report.executive_briefing)
print(report.summary.portfolio_roi)     # blended ROI
print(report.risk_flags)                # deterministic governance flags
```

---

## What's in the box

| Path | Purpose |
|------|---------|
| `portfolio_gov/models.py` | Initiative dataclasses + all ROI/schedule/rollup math |
| `portfolio_gov/risk_rules.py` | Deterministic governance flags + thresholds |
| `portfolio_gov/retrieval.py` | Lightweight RAG over governance-policy docs |
| `portfolio_gov/prompts.py` | Versioned executive-briefing prompt templates |
| `portfolio_gov/generator.py` | Orchestration entry point (`generate_report`) |
| `portfolio_gov/providers/` | Switchable Anthropic / OpenAI / mock backends |
| `portfolio_gov/cli.py` | Command-line interface |
| `data/sample_portfolio/` | A realistic 5-initiative AI portfolio |
| `data/reference_docs/` | Illustrative governance-policy corpus |
| `examples/` | Pre-generated briefing + structured report |
| `tests/` | Unit + end-to-end tests (15 tests) |

---

## Testing

```bash
pip install pytest pytest-cov
pytest -v
```

The mock provider lets the full suite run in CI with no credentials. Schedule
tests use a fixed `as-of` date so they never go stale.

---

## Disclaimer

Demonstration project. The governance policy, thresholds, and sample portfolio are
**synthetic and illustrative**, not a real organization's framework, and the ROI
approximations (e.g. one-time investment amortized over a flat 3-year horizon) are
documented simplifications, not production financial modeling.

## License

MIT — see [LICENSE](LICENSE).
