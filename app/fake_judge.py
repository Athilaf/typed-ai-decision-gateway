"""A scripted, deterministic Judge for tests and local demos.

No real model behind this -- same spirit as llm-api-gateway's MockProvider: this project
demonstrates gateway/orchestration logic, not a specific vendor's judge model. Answers are
supplied up front per call site, so tests can exercise exact probability values, including the
uncertain middle band that the escalation logic has to handle correctly.
"""
from __future__ import annotations

from .primitives import ChoiceResult, NoulResult, ScoreResult


class FakeJudge:
    def __init__(
        self,
        noul_probability: float | None = None,
        choice_result: ChoiceResult | None = None,
        score_result: ScoreResult | None = None,
    ):
        self._noul_probability = noul_probability
        self._choice_result = choice_result
        self._score_result = score_result
        self.calls: list[str] = []

    def noul(self, state: str, statement: str) -> NoulResult:
        self.calls.append("noul")
        if self._noul_probability is None:
            raise ValueError("FakeJudge was not configured with a noul_probability")
        return NoulResult(probability=self._noul_probability)

    def choice(self, state: str, options: list[str]) -> ChoiceResult:
        self.calls.append("choice")
        if self._choice_result is None:
            raise ValueError("FakeJudge was not configured with a choice_result")
        return self._choice_result

    def score(self, state: str, scale: tuple[float, float]) -> ScoreResult:
        self.calls.append("score")
        if self._score_result is None:
            raise ValueError("FakeJudge was not configured with a score_result")
        return self._score_result
