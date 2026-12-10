import pytest

from semifab import Confidence, Tagged


def test_weakest_tag_wins():
    c = Confidence.weakest(
        Confidence.VERIFIED_PHYSICS,
        Confidence.LITERATURE_EXTRAPOLATION,
    )
    assert c is Confidence.LITERATURE_EXTRAPOLATION
    assert Confidence.weakest(c, Confidence.UNRESOLVED_HYPOTHESIS) is Confidence.UNRESOLVED_HYPOTHESIS


def test_weakest_needs_input():
    with pytest.raises(ValueError):
        Confidence.weakest()


def test_labels():
    assert Confidence.VERIFIED_PHYSICS.label == "[검증된 물리식]"
    assert Confidence.LITERATURE_EXTRAPOLATION.label == "[문헌 외삽]"
    assert Confidence.UNRESOLVED_HYPOTHESIS.label == "[미규명 가설]"


def test_ci_must_contain_value():
    Tagged(10.0, "nm/min", Confidence.LITERATURE_EXTRAPOLATION, ci95=(8.0, 12.0))
    with pytest.raises(ValueError):
        Tagged(10.0, "nm/min", Confidence.LITERATURE_EXTRAPOLATION, ci95=(11.0, 12.0))


def test_str_shows_tag():
    t = Tagged(10.0, "nm/min", Confidence.LITERATURE_EXTRAPOLATION, ci95=(8.0, 12.0))
    assert "[문헌 외삽]" in str(t)
