"""Check that every address of the API gives the right answer."""

from fastapi.testclient import TestClient

from defectdesk.api import app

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