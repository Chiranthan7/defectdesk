"""The tools that the agent can use. They only read, they never change anything."""

from defectdesk.db import connect


def read_recall(conn, recall_id):
    """Return everything we know about one recall."""
    row = conn.execute(
        """SELECT id, report_date, parts, defect, risk, repair, affected, do_not_drive, park_outside
           FROM recalls WHERE id = %s""",
        [recall_id],
    ).fetchone()
    names = ["id", "report_date", "parts", "defect", "risk", "repair", "affected", "do_not_drive", "park_outside"]
    return dict(zip(names, row)) if row else None


def similar_complaints(conn, make, family, words):
    """Count complaints about the same car line that contain all these words."""
    total, last_year = conn.execute(
        """SELECT count(*), count(*) FILTER (WHERE received > CURRENT_DATE - 365)
           FROM complaints
           WHERE make = %s AND family = %s
             AND to_tsvector('english', text) @@ plainto_tsquery('english', %s)""",
        [make, family, words],
    ).fetchone()
    return {"words": words, "total": total, "last_12_months": last_year}


if __name__ == "__main__":
    with connect() as conn:
        recall = read_recall(conn, "19V188000")
        print("Recall:", recall["id"], "|", recall["parts"])
        print("Repair:", recall["repair"][:120])
        print("Similar:", similar_complaints(conn, "VOLKSWAGEN", "GOLF", "coil spring"))
        print("Similar:", similar_complaints(conn, "VOLKSWAGEN", "ATLAS", "sunroof leak"))