"""Write the CSV files for the Tableau dashboard into the folder data/dashboard."""

import csv
from collections import defaultdict
from datetime import timedelta
from pathlib import Path

from defectdesk.areas import areas_of
from defectdesk.cars import BRAND_LABELS, family_label, is_car
from defectdesk.db import connect

FOLDER = Path("data/dashboard")
MIN_COMPLAINTS = 10  # smaller groups jump up and down by chance


def save(name, header, rows):
    with open(FOLDER / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"{name}.csv: {len(rows)} rows")


with connect() as conn:
    complaints = conn.execute(
        "SELECT id, make, family, year, received, crash, fire, injured, parts FROM complaints ORDER BY id"
    ).fetchall()
    recalls = conn.execute(
        """SELECT DISTINCT v.make, v.family, v.year, r.id, r.report_date, r.parts, r.affected, r.do_not_drive
           FROM recall_vehicles v JOIN recalls r ON r.id = v.recall_id"""
    ).fetchall()
    cases = conn.execute(
        "SELECT id, created_at, make, family, year, level, decision, COALESCE(recall_id, '') FROM cases ORDER BY id"
    ).fetchall()

# Which car has a recall in which area?
recalled = {(make, family, year, area) for make, family, year, *_, parts, _, _ in recalls for area in areas_of(parts)}
newest = max(row[4] for row in complaints)
last_start = newest - timedelta(days=364)
previous_start = last_start - timedelta(days=365)

complaint_rows = []
watch = defaultdict(lambda: {"last": 0, "previous": 0, "open": 0, "crash": 0, "fire": 0})
for number, make, family, year, received, crash, fire, injured, parts in complaints:
    if not is_car(make, family):
        continue
    brand, model = BRAND_LABELS.get(make, make), family_label(make, family)
    for area in sorted(areas_of(parts)) or ["Unknown"]:
        has_recall = (make, family, year, area) in recalled
        complaint_rows.append([
            number, received, received.replace(day=1), brand, model, year, area,
            int(crash), int(fire), injured, "Recall exists" if has_recall else "No recall in this area",
        ])
        if area == "Unknown":
            continue
        group = watch[brand, model, area]
        if received >= last_start:
            group["last"] += 1
            group["open"] += not has_recall
            group["crash"] += crash
            group["fire"] += fire
        elif received >= previous_start:
            group["previous"] += 1

watch_rows = [
    [*key, g["last"], g["previous"], g["last"] - g["previous"], g["open"], round(g["open"] / g["last"], 3),
     g["crash"], g["fire"]]
    for key, g in watch.items() if g["last"] >= MIN_COMPLAINTS
]
watch_rows.sort(key=lambda row: row[5], reverse=True)

recall_rows = sorted({
    (number, date, BRAND_LABELS.get(make, make), area, affected, "Yes" if warning else "No")
    for make, family, _, number, date, parts, affected, warning in recalls if is_car(make, family)
    for area in (areas_of(parts) or {"Unknown"})
})

case_rows = [
    [number, created.replace(tzinfo=None), BRAND_LABELS.get(make, make), family_label(make, family), *rest]
    for number, created, make, family, *rest in cases
]

with open("evaluation/final_results.csv", newline="", encoding="utf-8") as f:
    results = [[r["test"], r["method"], r["measure"], float(r["value"])] for r in csv.DictReader(f)]

FOLDER.mkdir(parents=True, exist_ok=True)
save("complaints", ["Complaint ID", "Received", "Month", "Brand", "Model", "Model Year", "Area",
                    "Crash", "Fire", "Injured", "Recall Status"], complaint_rows)
save("watch_list", ["Brand", "Model", "Area", "Last 12 Months", "Previous 12 Months", "Change",
                    "Without Recall", "Share Without Recall", "Crashes", "Fires"], watch_rows)
save("recalls", ["Recall ID", "Report Date", "Brand", "Area", "Affected Cars", "Do Not Drive"], recall_rows)
save("test_results", ["Test", "Method", "Measure", "Value"], results)
save("cases", ["Case ID", "Created", "Brand", "Model", "Model Year", "Level", "Decision", "Recall ID"], case_rows)
print(f"Saved in {FOLDER}. Last 12 months: {last_start} to {newest}")
