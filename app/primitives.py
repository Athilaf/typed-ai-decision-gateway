"""Three typed decision primitives for a cheap judge model.

Inspired by the "state + typed questions -> decisions + probabilities" pattern popularized by
Jev (TypeSafe AI, Sep 2026): instead of asking a model to generate free text, ask it a typed
question and get back a structured answer with a confidence attached. The point is to reserve
expensive, free-form generation for the parts of a pipeline that actually need it.

This project does not wrap any proprietary model -- it's a demo of the orchestration pattern,
provider-agnostic, same honesty as this portfolio's llm-api-gateway project: no real network
calls, deterministic fake judge for reproducible tests.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ChoiceResult:
    """Which option wins, among a fixed set of categories."""

    selected: str
    probabilities: dict[str, float]


@dataclass(frozen=True)
class ScoreResult:
    """Where something lands on a continuous scale."""

    value: float
    confidence: float


@dataclass(frozen=True)
class NoulResult:
    """Probability that a statement is true -- never a bare True/False."""

    probability: float


class Judge(Protocol):
    """A cheap backend that answers typed questions about a given state."""

    def choice(self, state: str, options: list[str]) -> ChoiceResult: ...
    def score(self, state: str, scale: tuple[float, float]) -> ScoreResult: ...
    def noul(self, state: str, statement: str) -> NoulResult: ...
