from app.content import load_bank


def test_bank_loads_and_is_well_formed():
    b = load_bank()
    assert [lv.number for lv in b.levels] == [1, 2, 3, 4, 5, 6]
    assert len(b.problems) >= 120
    for lv in b.levels:
        probs = b.in_level(lv.number)
        assert len(probs) >= 15, lv.name
        assert {"easy", "medium"} <= {p.difficulty for p in probs}
        assert lv.lesson.strip()


def test_public_view_never_leaks_the_answer():
    for p in load_bank().problems:
        pub = p.public()
        assert "answer" not in pub and "solution" not in pub
        assert all(h.strip() for h in p.hints)
