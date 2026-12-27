"""Decide how sure we are: strong match, possible matches or no known recall."""

from defectdesk.areas import areas_of
from defectdesk.db import connect
from defectdesk.search import keyword_search, vector_search

SAME_AREA_BONUS = 0.01


def check_problem(conn, make, family, year, problem, areas=(), hide=()):
    """Return the level and the recalls, best first. hide is only for tests."""
    areas = set(areas)
    by_words = [r for r in keyword_search(conn, make, family, year, problem, limit=100) if r[0] not in hide]
    by_meaning = [r for r in vector_search(conn, make, family, year, problem, limit=100) if r[0] not in hide]
    if not by_words:
        return {"level": "no known recall", "recalls": []}

    points = {}
    for results in (by_words, by_meaning):
        for place, row in enumerate(results, start=1):
            points[row[0]] = points.get(row[0], 0) + 1 / (60 + place)

    same_area = {row[0] for row in by_words if areas & areas_of(row[1])}
    for recall_id in same_area:
        points[recall_id] += SAME_AREA_BONUS

    rows = {row[0]: row for row in by_words}
    best = sorted(points, key=points.get, reverse=True)
    recalls = [
        {"id": i, "parts": rows[i][1], "defect": rows[i][2], "same_area": i in same_area} for i in best[:3]
    ]

    # Strong: the only recall in this area, and both searches put it first
    if same_area == {best[0]} and by_words[0][0] == by_meaning[0][0] == best[0]:
        level = "strong match"
    elif areas and not same_area:
        level = "no known recall"
    else:
        level = "possible matches"
    return {"level": level, "recalls": recalls}


if __name__ == "__main__":
    problem = "Thumping sound from the rear, and one side of the car sits lower."
    with connect() as conn:
        for areas in (["Suspension"], ["Engine"], []):
            result = check_problem(conn, "VOLKSWAGEN", "GOLF", 2017, problem, areas)
            print(f"\nArea {areas}: {result['level']}")
            for recall in result["recalls"]:
                print("  ", recall["id"], "|", recall["parts"][:60])