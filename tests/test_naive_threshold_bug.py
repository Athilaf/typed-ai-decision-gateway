"""Demonstrates, concretely, the bug the real gateway (app/gateway.py) was built to avoid --
not just prose in the README. This is the first version actually written for this project,
kept here (not in app/) specifically to prove the fixed version behaves differently."""


def naive_is_in_scope(probability: float) -> bool:
    """The original logic: collapse a probability into a boolean with one threshold."""
    return probability > 0.5


def test_naive_threshold_wrongly_treats_a_near_coin_flip_as_confident():
    # 0.51 is barely different from 0.49 -- a real coin flip -- but the naive check treats one
    # as "confidently in scope" and the other as "confidently out", with no middle ground.
    assert naive_is_in_scope(0.51) is True
    assert naive_is_in_scope(0.49) is False
    # The real gateway's uncertain band (0.2-0.8) means both of these are properly flagged as
    # "not confident enough to act on cheaply" -- see test_uncertain_band_is_symmetric_around_both_thresholds
    # in test_gateway.py for the fixed behaviour.
