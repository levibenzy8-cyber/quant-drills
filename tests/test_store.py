from datetime import date, timedelta

from app.store import Store

D = date(2026, 12, 17)


def store():
    return Store(":memory:")


def test_streak_counts_back_from_latest_attempt():
    s = store()
    for ok in [True, False, True, True]:
        s.record_attempt("x", 1, correct=ok, today=D)
    assert s.streak(1) == 2
    assert s.best_streak(1) == 2


def test_level_unlocks_after_three_in_a_row_and_stays_open():
    s = store()
    assert s.unlocked_levels(6) == [1]
    for pid in ["a", "b"]:
        s.record_attempt(pid, 1, correct=True, today=D)
    assert s.unlocked_levels(6) == [1]
    s.record_attempt("c", 1, correct=True, today=D)
    assert s.unlocked_levels(6) == [1, 2]
    s.record_attempt("d", 1, correct=False, today=D)   # later miss doesn't relock
    assert s.unlocked_levels(6) == [1, 2]


def test_levels_unlock_in_order_only():
    s = store()
    for pid in "abc":
        s.record_attempt(pid, 3, correct=True, today=D)  # streak in a locked level
    assert s.unlocked_levels(6) == [1]


def test_miss_goes_to_review_tomorrow_then_spaces_out_then_graduates():
    s = store()
    s.record_attempt("p", 1, correct=False, today=D)
    assert s.due_reviews(D) == []
    day = D + timedelta(days=1)
    assert s.due_reviews(day) == ["p"]
    s.record_attempt("p", 1, correct=True, today=day)          # box 1 -> +3 days
    assert s.due_reviews(day + timedelta(days=2)) == []
    day += timedelta(days=3)
    assert s.due_reviews(day) == ["p"]
    s.record_attempt("p", 1, correct=True, today=day)          # box 2 -> +7 days
    day += timedelta(days=7)
    s.record_attempt("p", 1, correct=True, today=day)          # graduates
    assert s.review_count() == 0


def test_correct_before_due_does_not_advance_review():
    s = store()
    s.record_attempt("p", 1, correct=False, today=D)
    s.record_attempt("p", 1, correct=True, today=D)   # same day: too early
    assert s.due_reviews(D + timedelta(days=1)) == ["p"]


def test_miss_during_review_resets_box():
    s = store()
    s.record_attempt("p", 1, correct=False, today=D)
    s.record_attempt("p", 1, correct=True, today=D + timedelta(days=1))
    s.record_attempt("p", 1, correct=False, today=D + timedelta(days=4))
    assert s.due_reviews(D + timedelta(days=5)) == ["p"]


def test_races_and_day_streak():
    s = store()
    s.record_race("classic", 60, 120, today=D - timedelta(days=2))
    s.record_race("classic", 68, 120, today=D - timedelta(days=1))
    s.record_attempt("x", 1, correct=True, today=D)
    assert [r["score"] for r in s.races("classic")] == [60, 68]
    assert s.day_streak(D) == 3
    # not practiced yet today: streak still counts through yesterday
    assert s.day_streak(D + timedelta(days=1)) == 3
    assert s.day_streak(D + timedelta(days=2)) == 0


def test_accuracy_by_level():
    s = store()
    s.record_attempt("x", 2, correct=True, today=D)
    s.record_attempt("y", 2, correct=False, today=D)
    assert s.level_accuracy() == {2: {"right": 1, "total": 2}}
