import pytest
from fastapi.testclient import TestClient

import app.server as server
from app.content import bank
from app.store import Store


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(server, "store", Store(":memory:"))
    return TestClient(server.app)


def first(level):
    return bank().in_level(level)[0]


def answer(client, p, text, restated="asks for the chance"):
    return client.post(f"/api/problems/{p.id}/attempt",
                       json={"restated": restated, "answer": text})


def test_home_page_and_levels(client):
    assert client.get("/").status_code == 200
    lv = client.get("/api/levels").json()["levels"]
    assert len(lv) == 6
    assert lv[0]["unlocked"] and not lv[1]["unlocked"]


def test_problem_hides_answer_until_you_commit(client):
    p = first(1)
    got = client.get(f"/api/problems/{p.id}").json()
    assert "answer" not in got and "solution" not in got
    assert client.get(f"/api/problems/{p.id}/hint/1").json()["hint"] == p.hints[0]
    assert client.get(f"/api/problems/{p.id}/hint/99").status_code == 404


def test_must_restate_before_answering(client):
    p = first(1)
    assert answer(client, p, p.answer, restated="").status_code == 422


def test_non_number_is_rejected_and_not_counted(client):
    p = first(1)
    r = answer(client, p, "lots")
    assert r.status_code == 400
    assert client.get("/api/levels").json()["levels"][0]["streak"] == 0


def test_wrong_answer_does_not_reveal(client):
    p = first(1)
    r = answer(client, p, "123456789").json()
    assert r["correct"] is False and "solution" not in r


def test_right_answer_reveals_and_three_in_a_row_unlocks_level_2(client):
    probs = bank().in_level(1)[:3]
    assert client.get(f"/api/problems/{first(2).id}").status_code == 403
    for i, p in enumerate(probs):
        r = answer(client, p, p.answer).json()
        assert r["correct"] and r["solution"] and r["streak"] == i + 1
    assert r["unlocked"] == [2]
    assert client.get(f"/api/problems/{first(2).id}").status_code == 200


def test_reveal_counts_as_a_miss(client):
    p = first(1)
    answer(client, p, p.answer)
    r = client.post(f"/api/problems/{p.id}/reveal", json={}).json()
    assert r["answer"] == p.answer and r["streak"] == 0


def test_list_filters(client):
    p = first(1)
    answer(client, p, p.answer)
    solved = client.get("/api/problems?status=solved").json()["problems"]
    assert [x["id"] for x in solved] == [p.id]
    easy = client.get("/api/problems?level=1&difficulty=easy").json()["problems"]
    assert easy and all(x["difficulty"] == "easy" and x["level"] == 1 for x in easy)
    found = client.get("/api/problems?q=mississippi").json()["problems"]
    assert [x["title"] for x in found] == ["MISSISSIPPI"]


def test_pick_one_for_me_stays_in_unlocked_levels(client):
    for _ in range(20):
        pid = client.get("/api/pick").json()["id"]
        assert bank().by_id(pid).level == 1


def test_races_and_stats(client):
    assert client.post("/api/races", json={"mode": "classic", "score": 68, "seconds": 120}).json()["best"] == 68
    client.post("/api/races", json={"mode": "classic", "score": 71, "seconds": 120})
    assert client.post("/api/races", json={"mode": "bogus", "score": 1, "seconds": 120}).status_code == 422
    st = client.get("/api/stats").json()
    assert [r["score"] for r in st["races"]] == [68, 71]
    assert st["day_streak"] == 1
    assert len(st["activity"]) >= 106 and st["activity"][-1]["n"] == 2
    assert st["total"] == len(bank().problems)
