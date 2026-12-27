"""Search the official recalls for one car problem."""

from defectdesk.db import connect
from defectdesk.embed import embed

# Only recalls for this brand, model family and year
SAME_CAR = """
r.id IN (
    SELECT recall_id
    FROM recall_vehicles
    WHERE make = %(make)s AND family = %(family)s AND year = %(year)s
)
"""

KEYWORD_SQL = f"""
WITH question AS (
    -- "coil spring broke" becomes: coil OR spring OR broke
    SELECT to_tsquery('english',
        replace(plainto_tsquery('english', %(text)s)::text, '&', '|')) AS words
)
SELECT r.id, r.parts, r.defect,
       ts_rank(to_tsvector('english', r.parts || ' ' || r.defect || ' ' || r.risk),
               question.words, 1) AS score
FROM recalls r, question
WHERE {SAME_CAR}
ORDER BY score DESC, r.report_date DESC
LIMIT %(limit)s
"""

VECTOR_SQL = f"""
SELECT r.id, r.parts, r.defect,
       1 - (r.embedding <=> %(vector)s::vector) AS score
FROM recalls r
WHERE {SAME_CAR}
ORDER BY score DESC, r.report_date DESC
LIMIT %(limit)s
"""


def keyword_search(conn, make, family, year, text, limit=10):
    """Sort by shared words."""
    values = {"make": make, "family": family, "year": year, "text": text, "limit": limit}
    return conn.execute(KEYWORD_SQL, values).fetchall()


def vector_search(conn, make, family, year, text, limit=10):
    """Sort by similar meaning."""
    values = {"make": make, "family": family, "year": year, "vector": embed(text), "limit": limit}
    return conn.execute(VECTOR_SQL, values).fetchall()


def hybrid_search(conn, make, family, year, text, limit=10):
    """Combine both lists. A recall that is high in both lists wins."""
    points = {}
    recalls = {}
    for search in (keyword_search, vector_search):
        for place, row in enumerate(search(conn, make, family, year, text, limit=100), start=1):
            points[row[0]] = points.get(row[0], 0) + 1 / (60 + place)
            recalls[row[0]] = row
    best = sorted(points, key=points.get, reverse=True)[:limit]
    return [(*recalls[i][:3], points[i]) for i in best]


if __name__ == "__main__":
    problem = "Thumping sound from the rear, and one side of the car sits lower."
    with connect() as conn:
        for search in (keyword_search, vector_search, hybrid_search):
            print("\n" + search.__name__)
            for recall_id, parts, defect, score in search(conn, "VOLKSWAGEN", "GOLF", 2017, problem, limit=3):
                print(f"  {score:.4f} | {recall_id} | {parts[:60]}")