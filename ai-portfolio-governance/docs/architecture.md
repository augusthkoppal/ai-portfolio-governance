# Architecture & Design Decisions

## Core principle: metrics in code, narrative in the LLM

Every quantitative metric — net annual benefit, ROI ratio, payback period,
schedule slip, and the portfolio-level rollup — is computed in `models.py` as
plain, unit-tested Python. The deterministic governance flags in `risk_rules.py`
are derived purely from those numbers against documented thresholds. The LLM
receives all of this as **authoritative input** and is asked only to synthesize an
executive briefing and surface emerging risks from the unstructured status notes.

Why: this output is meant to inform real investment and prioritization decisions.
If the LLM computed the ROI figures, you could not trust or audit them. By fixing
the math in code, the numbers are reproducible and every flag's trigger is
inspectable, while the model does what it is genuinely good at — turning a dense
table of metrics plus freeform PM notes into something an executive can act on.

## Deterministic schedule math + fixed `as-of` date

Schedule slip and "overdue" status depend on the current date, which would make
tests non-deterministic. Two design choices address this:

- `schedule_slip_days(today=None)` and `is_overdue(today=None)` accept an explicit
  evaluation date.
- The CLI exposes `--as-of`, and the sample data uses fixed dates, so runs and
  tests are fully reproducible.

This is a small but important detail for a portfolio piece: it shows awareness
that time-dependent logic needs to be made testable.

## Separation of structured vs unstructured inputs

Each initiative carries both hard fields (costs, dates, stage) and a freeform
`status_notes` string. The deterministic layer consumes only the structured
fields; the `status_notes` are routed to the LLM, which is explicitly asked to
synthesize them and surface risks the numeric flags might miss (e.g. "scaling
blocked on legal sign-off," "vendor token costs trending higher than budgeted").
This mirrors how a real governance function blends quantitative tracking with
qualitative PM commentary.

## Retrieval grounding

`retrieval.py` pulls the most relevant governance-policy excerpts and injects them
into the briefing prompt, so the model can reference actual policy (stage-gate
rules, ROI thresholds, MRM requirements) rather than inventing governance norms.
The retriever is a simple stdlib TF-IDF implementation whose interface mirrors a
production vector store, so it can be swapped for embeddings later without
touching the generator.

## Structured grounding block

The prompt embeds a machine-readable `<context>` block (the portfolio summary and
flags). Live providers use it as grounding; the mock provider uses it to produce a
realistic briefing reflecting the true computed numbers, which is what lets the
end-to-end tests run offline.

## Provider abstraction

As in the companion projects, no module imports a vendor SDK directly. Providers
implement a one-method interface, SDKs are imported lazily, and the mock provider
makes the whole pipeline testable in CI without credentials. Switching providers
is a single `--provider` change.

## Testing strategy

- **`test_models.py`** — the highest-value tests: ROI, payback (including the
  infinite-payback edge case), schedule slip (early delivery, in-flight overdue,
  production exemption), and the portfolio rollup, each checked against
  hand-computed values.
- **`test_generation.py`** — verifies each governance flag fires on the right
  input and runs the full report generation end-to-end through the mock provider
  on the sample portfolio with a fixed `as-of` date.
