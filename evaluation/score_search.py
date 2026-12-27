"""Measure how often the search finds the right recall."""

import csv

from defectdesk.db import connect
from defectdesk.search import hybrid_search, keyword_search, vector_search

METHODS = {"keyword": keyword_search, "vector": vector_search, "hybrid": hybrid_search}

with open("data/questions.csv", newline="", encoding="utf-8") as f:
    questions = [q for q in csv.DictReader(f) if q["split"] == "tune"]

print(len(questions), "questions")
print("method     first   top 3   top 10")
with connect() as conn:
    for name, search in METHODS.items():
        ranks = []
        for q in questions:
            results = search(conn, q["make"], q["family"], int(q["year"]), q["question"])
            found = [row[0] for row in results]
            ranks.append(found.index(q["recall_id"]) + 1 if q["recall_id"] in found else 999)
        scores = [sum(r <= k for r in ranks) / len(ranks) for k in (1, 3, 10)]
        print(f"{name:8}", *(f"{s:7.1%}" for s in scores))