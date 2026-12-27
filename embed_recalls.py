"""Add a vector to every recall in the database."""

from defectdesk.db import connect
from defectdesk.embed import embed_many

with connect() as conn:
    conn.execute("ALTER TABLE recalls ADD COLUMN IF NOT EXISTS embedding vector(384)")
    rows = conn.execute("SELECT id, defect, risk FROM recalls ORDER BY id").fetchall()

    print("Computing", len(rows), "vectors ...")
    vectors = embed_many([f"{defect} {risk}" for _, defect, risk in rows])

    with conn.cursor() as cursor:
        cursor.executemany(
            "UPDATE recalls SET embedding = %s::vector WHERE id = %s",
            [(vector, row[0]) for vector, row in zip(vectors, rows)],
        )
    missing = conn.execute("SELECT count(*) FROM recalls WHERE embedding IS NULL").fetchone()[0]

print("Done. Recalls without a vector:", missing)