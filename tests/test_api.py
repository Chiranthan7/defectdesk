"""Check that every address of the API gives the right answer."""

from fastapi.testclient import TestClient

from defectdesk import agent, api
from defectdesk.api import app
from defectdesk.cases import mask

client = TestClient(app)
GOLF = {"make": "VOLKSWAGEN", "family": "GOLF", "year": 2017}


def test_brands():
    brands = client.get("/brands").json()
    assert len(brands) == 7
    assert {"value": "MERCEDES-BENZ", "label": "Mercedes-Benz"} in brands


def test_families_belong_to_the_brand():
    families = client.get("/families", params={"make": "BMW"}).json()
    names = [family["label"] for family in families]
    assert {"3 Series", "X5", "i4", "iX"} <= set(names)
    # These are Mercedes models or BMW motorcycles
    assert not {"C-Class", "GLC", "C 400", "G 310", "R 1200", "S 1000"} & set(names)


def test_mercedes_has_proper_names():
    names = [family["label"] for family in client.get("/families", params={"make": "MERCEDES-BENZ"}).json()]
    assert {"C-Class", "E-Class", "GLC", "Sprinter"} <= set(names)


def test_years():
    years = client.get("/years", params={"make": "BMW", "family": "3 SERIES"}).json()
    assert 2011 in years


def test_search_finds_the_coil_spring_recall():
    problem = "Thumping sound from the rear, and one side of the car sits lower."
    results = client.get("/search", params={**GOLF, "problem": problem}).json()
    assert results[0]["id"] == "19V188000"
    assert len(results) == 3


def test_search_needs_a_real_problem():
    assert client.get("/search", params={**GOLF, "problem": "broken"}).status_code == 422


def test_recall():
    recall = client.get("/recalls/19V188000").json()
    assert "coil springs" in recall["repair"]


def test_unknown_recall():
    assert client.get("/recalls/00V000000").status_code == 404


def test_similar_complaints():
    result = client.get("/complaints/similar", params={"make": "VOLKSWAGEN", "family": "GOLF", "words": "coil spring"}).json()
    assert result["total"] == 41


def test_page():
    assert "DefectDesk" in client.get("/").text


def test_areas():
    assert "Suspension" in client.get("/areas").json()


def test_check_is_sure_with_the_right_area():
    problem = "Thumping sound from the rear, and one side of the car sits lower."
    result = client.post("/check", json={**GOLF, "areas": ["Suspension"], "problem": problem}).json()
    assert result["level"] == "strong match"
    assert result["recalls"][0]["id"] == "19V188000"


def test_case_needs_an_existing_recall():
    case = {**GOLF, "problem": "Thumping sound from the rear.", "level": "strong match",
            "decision": "approved", "recall_id": "00V000000"}
    assert client.post("/cases", json=case).status_code == 422


def test_private_details_are_hidden():
    text = mask("Call +49 5121 883456 or max@example.de, car WVWZZZ1KZAW123456")
    assert text == "Call [PHONE] or [EMAIL], car [VIN]"


PROBLEM = {**GOLF, "areas": ["Suspension"], "problem": "Thumping sound from the rear, one side sits lower."}


def test_agent_uses_a_tool_and_then_answers(monkeypatch):
    answers = [
        {"action": "similar_complaints", "recall_id": "none", "search_words": "coil spring", "answer": ""},
        {"action": "finish", "recall_id": "19V188000", "search_words": "", "answer": "Recall 19V188000 fits best."},
    ]
    monkeypatch.setattr(agent, "ask_model", lambda *_: answers.pop(0))
    draft = client.post("/explain", json=PROBLEM).json()
    assert draft["similar_complaints"]["total"] == 41
    assert draft["answer"] == "Recall 19V188000 fits best."


def test_agent_must_not_invent_a_recall(monkeypatch):
    invented = {"action": "finish", "recall_id": "none", "search_words": "", "answer": "Recall 99V999000 fits."}
    monkeypatch.setattr(agent, "ask_model", lambda *_: invented)
    assert client.post("/explain", json=PROBLEM).json()["answer"] == ""


def test_page_still_works_without_the_language_model(monkeypatch):
    def not_running(*_):
        raise ConnectionError

    monkeypatch.setattr(api, "run_agent", not_running)
    assert client.post("/explain", json=PROBLEM).status_code == 503
