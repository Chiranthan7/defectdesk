"""Test the full check: how often is it right, and can we trust the level?"""

import csv
import sys
from collections import Counter
from difflib import SequenceMatcher

from defectdesk.areas import areas_of
from defectdesk.check import check_problem
from defectdesk.db import connect

# "tune" is for building the project. "final" is the exam: run it only once, at the end
SPLIT = sys.argv[1] if len(sys.argv) > 1 else "tune"

with open("data/questions.csv", newline="", encoding="utf-8") as f:
    questions = [q for q in csv.DictReader(f) if q["split"] == SPLIT]

normal = []
without_area = []
hidden = Counter()
with connect() as conn:
    # The first sentence only lists cars, so we compare the last 300 characters
    defects = {i: text[-300:] for i, text in conn.execute("SELECT id, defect FROM recalls")}
    parts = dict(conn.execute("SELECT id, parts FROM complaints"))

    def same_defect(a, b):
        """Some defects have two recalls with almost the same text. Both count as right."""
        return a == b or SequenceMatcher(None, defects[a], defects[b], autojunk=False).ratio() > 0.8

    for number, q in enumerate(questions, start=1):
        car = (q["make"], q["family"], int(q["year"]))
        areas = areas_of(parts[int(q["complaint_id"])])
        right = q["recall_id"]

        # Test 1: the right recall is in the data
        result = check_problem(conn, *car, q["question"], areas)
        found = [same_defect(r["id"], right) for r in result["recalls"]]
        normal.append((result["level"], found[0], any(found)))

        # The same question without the fourth dropdown, to see how much the car area helps
        plain = [same_defect(r["id"], right) for r in check_problem(conn, *car, q["question"])["recalls"]]
        without_area.append((plain[0], any(plain)))

        # Test 2: hide the right recall. Now "strong match" would be a wrong answer
        twins = [r["id"] for r in result["recalls"] if same_defect(r["id"], right)]
        hidden[check_problem(conn, *car, q["question"], areas, hide=[right, *twins])["level"]] += 1
        if number % 100 == 0:
            print(number, "questions done", flush=True)

print(f"\nWithout the car area: first {sum(w[0] for w in without_area) / len(without_area):.1%}, "
      f"in the top 3 {sum(w[1] for w in without_area) / len(without_area):.1%}")
print(f"With the car area, {len(normal)} questions: first {sum(n[1] for n in normal) / len(normal):.1%}, "
      f"in the top 3 {sum(n[2] for n in normal) / len(normal):.1%}")
for level in ("strong match", "possible matches", "no known recall"):
    group = [n for n in normal if n[0] == level]
    print(f"  {level:17} {len(group):4} | first right {sum(n[1] for n in group) / len(group):6.1%}"
          f" | in the top 3 {sum(n[2] for n in group) / len(group):6.1%}")
print("Right recall hidden:", dict(hidden))
