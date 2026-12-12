from app.fake_judge import FakeJudge
from app.gateway import SupportTriageGateway
from app.generator import FakeGenerator
from app.primitives import ChoiceResult, ScoreResult


def test_confidently_out_of_scope_rejects_without_calling_generator():
    judge = FakeJudge(noul_probability=0.05)
    generator = FakeGenerator()
    gateway = SupportTriageGateway(judge, generator)

    result = gateway.triage("What's the weather like today?")

    assert result.in_scope is False
    assert result.escalated is False
    assert generator.calls == []  # confidently irrelevant -- never pay for generation


def test_confidently_in_scope_routes_through_choice_and_score():
    judge = FakeJudge(
        noul_probability=0.95,
        choice_result=ChoiceResult(selected="billing", probabilities={"billing": 0.9}),
        score_result=ScoreResult(value=7.0, confidence=0.8),
    )
    generator = FakeGenerator()
    gateway = SupportTriageGateway(judge, generator)

    result = gateway.triage("I was charged twice for my subscription")

    assert result.in_scope is True
    assert result.escalated is False
    assert result.category == "billing"
    assert result.urgency == 7.0
    assert judge.calls == ["noul", "choice", "score"]


def test_uncertain_scope_probability_escalates_to_generator():
    """The bug this suite was built to catch: a probability in the uncertain middle band must
    never be silently resolved by the cheap path -- it has to go to the expensive generator to
    get a real decision, not get treated as a confident yes or no."""
    judge = FakeJudge(noul_probability=0.51)
    generator = FakeGenerator()
    gateway = SupportTriageGateway(judge, generator)

    result = gateway.triage("Can you help me understand my invoice and also reset my password?")

    assert result.escalated is True
    assert len(generator.calls) == 1
    assert "Decide if this message is in scope" in generator.calls[0][1]
    # The naive version never got here: judge.choice/score were never called for an
    # uncertain result, because the cheap path wasn't trusted to make this call.
    assert "choice" not in judge.calls
    assert "score" not in judge.calls


def test_uncertain_band_is_symmetric_around_both_thresholds():
    for probability in (0.21, 0.5, 0.79):
        judge = FakeJudge(noul_probability=probability)
        generator = FakeGenerator()
        gateway = SupportTriageGateway(judge, generator)

        result = gateway.triage("ambiguous message")

        assert result.escalated is True, f"probability {probability} should have escalated"


def test_thresholds_must_be_ordered():
    judge = FakeJudge(noul_probability=0.5)
    generator = FakeGenerator()
    try:
        SupportTriageGateway(judge, generator, confident_in_scope=0.3, confident_out_of_scope=0.7)
        assert False, "expected ValueError for inverted thresholds"
    except ValueError:
        pass
