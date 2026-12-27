"""Show the clean data and look up the recalls for one complaint."""

import csv

COMPLAINT_ID = "11528930"  # change this number to look at another complaint


def load(name):
    with open(f"data/{name}.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


complaints = load("complaints")
recalls = load("recalls")
vehicles = load("recall_vehicles")

print("ROWS AND COLUMNS")
for name, rows in [("complaints", complaints), ("recalls", recalls), ("recall_vehicles", vehicles)]:
    print(f"{name}: {len(rows)} rows | {', '.join(rows[0])}")

print("\nCHECKS")
recall_ids = {r["id"] for r in recalls}
print("complaint ids are unique:", len({c["id"] for c in complaints}) == len(complaints))
print("recall ids are unique:", len(recall_ids) == len(recalls))
print("every vehicle row has a recall:", all(v["recall_id"] in recall_ids for v in vehicles))

print("\nONE COMPLAINT")
complaint = next(c for c in complaints if c["id"] == COMPLAINT_ID)
for column, value in complaint.items():
    print(f"  {column}: {value}")

print("\nRECALLS FOR THE SAME BRAND, FAMILY AND YEAR")
car = (complaint["make"], complaint["family"], complaint["year"])
found = {v["recall_id"] for v in vehicles if (v["make"], v["family"], v["year"]) == car}
for r in recalls:
    if r["id"] in found:
        print(f"  {r['id']} | {r['parts'][:50]} | {r['defect'][:90]}")