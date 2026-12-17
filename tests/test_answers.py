import pytest

from app.answers import is_correct, parse_answer


@pytest.mark.parametrize("text, value", [
    ("7", 7), ("0.4375", 0.4375), ("7/16", 0.4375), ("43.75%", 0.4375),
    ("-1/18", -1 / 18), ("1,000", 1000), (" 3 / 8 ", 0.375), (".5", 0.5),
    ("$15", 15), ("-0.325", -0.325),
])
def test_parse(text, value):
    assert parse_answer(text) == pytest.approx(value)


@pytest.mark.parametrize("text", ["", "abc", "1/0", "1/2/3", "two", "3e", None])
def test_parse_rejects_non_numbers(text):
    assert parse_answer(text) is None


def test_three_sig_figs_is_enough_but_two_is_not():
    assert is_correct("0.333", "1/3")
    assert is_correct("33.3%", "1/3")
    assert not is_correct("0.33", "1/3")


def test_zero_and_negative_answers():
    assert is_correct("0", "0")
    assert not is_correct("0.01", "0")
    assert is_correct("-1.8", "-1.8")
    assert not is_correct("1.8", "-1.8")


def test_custom_tolerance_for_estimates():
    assert is_correct("3000000000", "2943360000", tol=0.5)
    assert not is_correct("300000000", "2943360000", tol=0.5)
