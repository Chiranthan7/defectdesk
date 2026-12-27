"""Build fair test questions from complaints that name their own recall."""

import csv
import re
from collections import Counter

from defectdesk.db import connect

MAX_PER_RECALL = 10
MIN_LENGTH = 100

# Finds 19V188000, 19V188, 19V-188 and 19 V 188
NUMBER = r"(?<![0-9A-Z])(\d{2})[ -]?V[ -]?(\d{3})(?:[ -]?000)?(?!\d)"
RECALL_NUMBER = re.compile(NUMBER, re.IGNORECASE)
# The same, plus the part name behind it: 19V188000 (Suspension)
ANSWER = re.compile(NUMBER + r"\s*(?:\([^)]{0,80}\))?", re.IGNORECASE)
# Owners who only wait for parts describe no problem, so nobody could answer
NO_PROBLEM = re.compile(r"not (?:yet )?(?:experienced|had) (?:a|any) failure|not experienced", re.IGNORECASE)

def hide_answer(text):
    return " ".join(ANSWER.sub(" ", text).split())


with connect() as conn:
    recall_ids = {row[0][:6]: row[0] for row in conn.execute("SELECT id FROM recalls")}
    covered = set(conn.execute("SELECT recall_id, make, family, year FROM recall_vehicles"))
    complaints = conn.execute(
        "SELECT id, make, family, year, received, text FROM complaints ORDER BY id"
    ).fetchall()

questions = []

used = Counter()
for complaint_id, make, family, year, received, text in complaints:
    named = {a + "V" + b for a, b in RECALL_NUMBER.findall(text)}
    named = {recall_ids[n] for n in named if n in recall_ids}
    if len(named) != 1:
        continue  # no recall named, or more than one
    recall_id = named.pop()
    if (recall_id, make, family, year) not in covered:
        continue  # this recall does not cover this car

    split = "tune" if received.year < 2025 else "final"
    question = hide_answer(text)
    if NO_PROBLEM.search(question):
        continue
    if len(question) < MIN_LENGTH or used[recall_id, split] >= MAX_PER_RECALL:
        continue
    used[recall_id, split] += 1
    questions.append([complaint_id, make, family, year, question, recall_id, split])

with open("data/questions.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["complaint_id", "make", "family", "year", "question", "recall_id", "split"])
    writer.writerows(questions)

print("questions:", dict(Counter(q[6] for q in questions)))