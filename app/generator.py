"""The expensive, free-form path -- a full generative call, reserved for when a typed decision
isn't confident enough to act on, or for the actual response once routing is settled.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class GenerationResult:
    text: str
    escalated: bool


class Generator(Protocol):
    def generate(self, state: str, instructions: str) -> GenerationResult: ...


class FakeGenerator:
    """No real network call -- records what it was asked so tests can assert on it."""

    def __init__(self):
        self.calls: list[tuple[str, str]] = []

    def generate(self, state: str, instructions: str) -> GenerationResult:
        self.calls.append((state, instructions))
        return GenerationResult(text=f"[generated for: {instructions}]", escalated=True)
