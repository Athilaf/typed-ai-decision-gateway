"""The orchestration layer: "the model judges, the code controls."

A cheap Noul call screens whether a message is in scope. Confident answers (clearly in or
clearly out) are acted on directly -- no expensive generation needed to reject something that's
obviously out of scope. But a probability in the uncertain middle band is not a confident
answer, and treating it as one is exactly the bug this project's test suite was built to catch
(see README). An uncertain result is escalated to the expensive generator to make the real call,
instead of letting a coin-flip probability silently resolve into a boolean.
"""
from __future__ import annotations

from dataclasses import dataclass

from .generator import Generator
from .primitives import Judge

SUPPORT_CATEGORIES = ["billing", "technical", "account", "other"]


@dataclass(frozen=True)
class TriageResult:
    in_scope: bool
    response: str
    escalated: bool
    scope_probability: float
    category: str | None = None
    urgency: float | None = None


class SupportTriageGateway:
    def __init__(
        self,
        judge: Judge,
        generator: Generator,
        confident_in_scope: float = 0.8,
        confident_out_of_scope: float = 0.2,
    ):
        if not (0.0 <= confident_out_of_scope < confident_in_scope <= 1.0):
            raise ValueError("thresholds must satisfy 0 <= out_of_scope < in_scope <= 1")
        self.judge = judge
        self.generator = generator
        self.confident_in_scope = confident_in_scope
        self.confident_out_of_scope = confident_out_of_scope

    def triage(self, message: str) -> TriageResult:
        scope = self.judge.noul(message, "This message is within our support scope")
        p = scope.probability

        if p <= self.confident_out_of_scope:
            return TriageResult(
                in_scope=False,
                response="This looks outside our support scope.",
                escalated=False,
                scope_probability=p,
            )

        if p < self.confident_in_scope:
            # Uncertain -- not confident enough to act on cheaply. Escalate.
            result = self.generator.generate(
                message, "Decide if this message is in scope, and respond accordingly."
            )
            return TriageResult(
                in_scope=True, response=result.text, escalated=True, scope_probability=p
            )

        category = self.judge.choice(message, SUPPORT_CATEGORIES)
        urgency = self.judge.score(message, (0.0, 10.0))
        result = self.generator.generate(
            message, f"Respond to this {category.selected} request (urgency {urgency.value})."
        )
        return TriageResult(
            in_scope=True,
            response=result.text,
            escalated=False,
            scope_probability=p,
            category=category.selected,
            urgency=urgency.value,
        )
