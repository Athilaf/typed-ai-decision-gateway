# Typed AI Decision Gateway

A pattern popularized by Jev (TypeSafe AI, September 2026): instead of asking a model to generate
free text, ask it a typed question and get back a structured decision with a probability
attached. "State + typed questions -> decisions + probabilities" -- and the expensive, free-form
generation gets reserved for the parts of a pipeline that actually need it. This project is a
provider-agnostic demo of the orchestration pattern, built around a real bug in the part that
matters most: what the code does with an *uncertain* answer.

Built as a portfolio demonstration (no proprietary code, employer data, or third-party model
involved -- same honesty as this portfolio's `llm-api-gateway` project: no real network calls,
deterministic fake backends, reproducible tests).

## The three primitives

- **Choice** -- which option wins, among a fixed set of categories.
- **Score** -- where something lands on a continuous scale.
- **Noul** -- the probability that a statement is true. Never a bare `True`/`False`.

The principle behind all three: *the model judges, the code controls*. A probability is not a
decision -- the code has to decide what counts as confident enough to act on.

## The real bug this project's test suite was built to catch

The first version of the scope check collapsed a probability into a boolean with one threshold:

```python
def naive_is_in_scope(probability: float) -> bool:
    return probability > 0.5
```

`0.51` and `0.49` are barely different from each other -- a real coin flip -- but this check
treats one as "confidently in scope" and the other as "confidently out," with no middle ground.
A message the judge was genuinely unsure about would get silently resolved by the cheap path,
never reaching the expensive generator that could actually make the call.

The fix replaces the single threshold with two, and an explicit uncertain band between them:

```python
if p <= self.confident_out_of_scope:      # e.g. <= 0.2: confidently out, reject for free
    ...
elif p < self.confident_in_scope:          # e.g. 0.2-0.8: uncertain, escalate
    result = self.generator.generate(message, "Decide if this message is in scope...")
    ...
else:                                       # e.g. >= 0.8: confidently in, route cheaply
    category = self.judge.choice(...)
    ...
```

`test_uncertain_scope_probability_escalates_to_generator` and
`test_uncertain_band_is_symmetric_around_both_thresholds` assert this directly: a probability of
`0.51` must escalate, not resolve. `tests/test_naive_threshold_bug.py` keeps the original naive
function alive specifically to prove it behaves differently from the fixed gateway, not just
describe the difference in prose.

## Architecture

```mermaid
flowchart TD
    Msg[Incoming message] --> Noul[Noul: is this in scope?]
    Noul --> Check{Probability band}
    Check -- confidently out, below 0.2 --> Reject[Reject, no generator call]
    Check -- uncertain, between 0.2 and 0.8 --> Escalate[Escalate to expensive generator]
    Check -- confidently in, above 0.8 --> Choice[Choice: which category?]
    Choice --> Score[Score: urgency 0 to 10]
    Score --> Generate[Generate the real response]
```

## Sequence: an uncertain message, then a confident one

```mermaid
sequenceDiagram
    participant C as Caller
    participant G as SupportTriageGateway
    participant J as Judge, cheap
    participant Gen as Generator, expensive

    C->>G: triage(message)
    G->>J: noul(message, in scope?)
    J-->>G: probability 0.51
    Note over G: Uncertain -- not confident enough to resolve cheaply
    G->>Gen: generate(decide and respond)
    Gen-->>G: response
    G-->>C: escalated reply

    C->>G: triage(another message)
    G->>J: noul(message, in scope?)
    J-->>G: probability 0.95
    G->>J: choice(message, categories)
    G->>J: score(message, urgency)
    G->>Gen: generate(real response)
    Gen-->>G: response
    G-->>C: routed reply, never escalated
```

## What's actually proven, not just claimed

6 tests, all against deterministic fake backends (`FakeJudge`, `FakeGenerator`) so results are
reproducible without mocking HTTP or depending on any real model's behaviour:

- A confidently out-of-scope message is rejected **without ever calling the expensive
  generator** -- the whole point of the cheap-first pattern.
- A confidently in-scope message routes through `Choice` and `Score` before the one generation
  call that actually produces a response.
- An uncertain probability escalates to the generator instead of being silently resolved --
  the bug above, now guarded by a test that fails loudly if it ever regresses.
- Threshold ordering is validated at construction time (`confident_out_of_scope` must be below
  `confident_in_scope`), so a gateway can't be built with an inverted, nonsensical band.

All run as a real CI step on every push.

## Stack

Python (dataclasses, `Protocol` for the backend interface), pytest, GitHub Actions.

## Running it locally

```bash
pip install -r requirements.txt
pytest tests -v
```

## Project layout

- `app/primitives.py` -- the three typed results (`ChoiceResult`, `ScoreResult`, `NoulResult`)
  and the `Judge` protocol.
- `app/gateway.py` -- `SupportTriageGateway`, the orchestration logic with the fixed
  confidence-band escalation.
- `app/fake_judge.py` / `app/generator.py` -- deterministic fake backends for tests.
- `tests/test_naive_threshold_bug.py` -- the original bug, kept alive to prove the fix differs
  from it.
