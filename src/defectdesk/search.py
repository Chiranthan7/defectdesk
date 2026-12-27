"""Search the official recalls for one car problem."""

from defectdesk.db import connect

KEYWORD_SQL = """
WITH question AS (
    -- "coil spring broke" becomes: coil OR spring OR broke
    SELECT to_tsquery('english',
        replace(plainto_tsquery('english', %(text)s)::text, '&', '|')) AS words
)
SELECT r.id, r.parts, r.defect,
       ts_rank(to_tsvector('english', r.parts || ' ' || r.defect || ' ' || r.risk),
               question.words, 1) AS score
FROM recalls r, question
WHERE r.id IN (
    SELECT recall_id
    FROM recall_vehicles
    WHERE make = %(make)s AND family = %(family)s AND year = %(year)s
)
ORDER BY score DESC, r.report_date DESC
LIMIT %(limit)s
"""


def keyword_search(conn, make, family, year, text, limit=10):
    """Return the best recalls for this car, sorted by shared words."""
    values = {"make": make, "family": family, "year": year, "text": text, "limit": limit}
    return conn.execute(KEYWORD_SQL, values).fetchall()


if __name__ == "__main__":
    problem = "Thumping sound from the rear, and one side of the car sits lower."
    with connect() as conn:
        for recall_id, parts, defect, score in keyword_search(conn, "VOLKSWAGEN", "GOLF", 2017, problem):
            print(f"{score:.4f} | {recall_id} | {parts[:60]}")