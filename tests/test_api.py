"""Check that every address of the API gives the right answer."""

from fastapi.testclient import TestClient

from defectdesk.api import app
from defectdesk.cases import mask

client = TestClient(app)
GOLF = {"make": "VOLKSWAGEN", "family": "GOLF", "year": 2017}


def test_brands():
    brands = client.get("/brands").json()
    assert len(brands) == 7
    assert "BMW" in brands


def test_families_belong_to_the_brand():
    families = client.get("/families", params={"make": "BMW"}).json()
    assert "3 SERIES" in families
    assert "GOLF" not in families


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
