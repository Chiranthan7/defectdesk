"""Save the employee's decisions."""

import re

from defectdesk.db import connect

TABLE = """
CREATE TABLE IF NOT EXISTS cases (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    created_at  timestamptz NOT NULL DEFAULT now(),
    make        text     NOT NULL,
    family      text     NOT NULL,
    year        smallint NOT NULL,
    areas       text[]   NOT NULL,
    problem     text     NOT NULL,
    level       text     NOT NULL,
    decision    text     NOT NULL CHECK (decision IN ('approved', 'nothing fits')),
    recall_id   text,
    note        text     NOT NULL DEFAULT ''
)
"""

EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
VIN = re.compile(r"\b(?=[A-Z0-9]*\d)[A-HJ-NPR-Z0-9]{17}\b", re.IGNORECASE)
# Starts with + or 0, or looks like 555-123-4567. Dates like 05.10.2026 stay readable
PHONE = re.compile(
    r"(?<!\d)(?!\d{2}\.\d{2}\.)(?:\+|0)\d[\d ()/.-]{6,}\d(?!\d)"
    r"|(?<!\d)\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}(?!\d)"
)


def mask(text):
    """Hide emails, vehicle numbers and phone numbers before we save a text."""
    text = EMAIL.sub("[EMAIL]", text)
    text = VIN.sub("[VIN]", text)
    return PHONE.sub("[PHONE]", text)


def save_case(conn, case):
    """Save one decision and return its number."""
    values = {**case, "problem": mask(case["problem"]), "note": mask(case["note"])}
    return conn.execute(
        """INSERT INTO cases (make, family, year, areas, problem, level, decision, recall_id, note)
           VALUES (%(make)s, %(family)s, %(year)s, %(areas)s, %(problem)s, %(level)s,
                   %(decision)s, %(recall_id)s, %(note)s)
           RETURNING id""",
        values,
    ).fetchone()[0]


if __name__ == "__main__":
    with connect() as conn:
        conn.execute(TABLE)
        count = conn.execute("SELECT count(*) FROM cases").fetchone()[0]
    print("The table cases is ready. Saved cases:", count)
