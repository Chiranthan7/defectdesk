"""Turn the raw NHTSA files into three clean CSV files."""

import csv
import html
import io
import re
import zipfile

# Spelling in the raw file -> one clean brand name
BRANDS = {
    "VOLKSWAGEN": "VOLKSWAGEN",
    "AUDI": "AUDI",
    "PORSCHE": "PORSCHE",
    "BMW": "BMW",
    "MINI": "MINI",
    "SMART": "SMART",
    "MERCEDES-BENZ": "MERCEDES-BENZ",
    "MERCEDES BENZ": "MERCEDES-BENZ",
    "MERCEDES": "MERCEDES-BENZ",
    "MERCEDES-MAYBACH": "MERCEDES-BENZ",
}

# Owners write "328I", recalls say "3 SERIES". These rules give both the same family.
FAMILY_RULES = {
    "BMW": [
        (r"(IX3|IX|XM|X\d|Z\d|I\d)", r"\1"),
        (r"(?:M|B|ACTIVE ?HYBRID ?)?(\d)(?!\d{3})", r"\1 SERIES"),
        (r"([A-Z]+) ?(\d{3,4})", r"\1 \2"),  # motorcycles
    ],
    "MERCEDES-BENZ": [
        (r"(EQ[A-Z]|GL[ABCEKS]|CL[AEKS]|SL[CKRS]|GL|CL|SL|GT)(?![A-Z])", r"\1"),
        (r"ML?(?![A-Z])", "ML"),
        (r"([ABCEGRS])(?![A-Z])", r"\1"),
    ],
    "AUDI": [
        (r"(?:R?S )?E[- ]TRON GT", "E-TRON GT"),
        (r"(?:RS ?|S)?Q(\d)", r"Q\1"),
        (r"(?:RS ?|S|A)(\d)", r"A\1"),
    ],
    "VOLKSWAGEN": [
        (r"GTI|R32|E-?GOLF|RABBIT", "GOLF"),
        (r"GLI", "JETTA"),
        (r"ID\.? ?(\w+)", r"ID \1"),
    ],
    "PORSCHE": [(r".*(CAYMAN|BOXSTER)", r"\1")],
    "MINI": [(r".*(COUNTRYMAN|CLUBMAN|PACEMAN)", r"\1"), (r".*", "COOPER")],
    "SMART": [],
}

EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
VIN = re.compile(r"\b(?=[A-Z0-9]*\d)[A-HJ-NPR-Z0-9]{17}\b", re.IGNORECASE)
PHONE = re.compile(r"(?<!\d)(?:\+?1[-. ]?)?\(?\d{3}\)?[-. ]{1,3}\d{3}[-. ]{0,3}\d{4}(?!\d)")


def read_rows(name):
    """Read one zipped file line by line, so it needs little memory."""
    with zipfile.ZipFile(f"data/raw/{name}.zip") as z:
        with z.open(f"{name}.txt") as f:
            for line in io.TextIOWrapper(f, encoding="utf-8"):
                yield line.rstrip("\r\n").split("\t")


def family(brand, model):
    """Return the model family, for example BMW 328I -> 3 SERIES."""
    name = re.sub(r"\b(REDUNDANT|AMG|MAYBACH)\b", "", model.upper()).strip()
    for pattern, result in FAMILY_RULES[brand]:
        match = re.match(pattern, name)
        if match:
            return match.expand(result)
    return name.split()[0] if name else model.upper()


def clean(text):
    """Fix web codes like &amp; and remove extra spaces."""
    return " ".join(html.unescape(text).split())


def mask(text):
    """Hide emails, vehicle numbers and phone numbers."""
    text = EMAIL.sub("[EMAIL]", text)
    text = VIN.sub("[VIN]", text)
    return PHONE.sub("[PHONE]", text)


def iso(date):
    """20230626 -> 2023-06-26"""
    return f"{date[:4]}-{date[4:6]}-{date[6:8]}"


def save(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(path, len(rows), "rows")


def prepare_complaints():
    """One row per complaint. The raw file has one row per car part."""
    complaints = {}
    for name in ["COMPLAINTS_RECEIVED_2020-2024", "COMPLAINTS_RECEIVED_2025-2026"]:
        for r in read_rows(name):
            brand = BRANDS.get(r[3].upper())
            if brand is None or r[45] != "V" or r[5] == "9999":
                continue  # other brand, not a vehicle, or unknown year
            if r[1] not in complaints:
                complaints[r[1]] = {
                    "id": r[1],
                    "make": brand,
                    "family": family(brand, r[4]),
                    "model": r[4],
                    "year": r[5],
                    "received": iso(r[16]),
                    "crash": r[6],
                    "fire": r[8],
                    "injured": r[9],
                    "deaths": r[10],
                    "parts": set(),
                    "text": mask(clean(r[19])),
                }
            if r[11]:
                complaints[r[1]]["parts"].add(r[11])

    # The same owner sometimes sends the same text twice. Keep the first one.
    unique = {}
    for c in complaints.values():
        c["parts"] = " | ".join(sorted(c["parts"]))
        unique.setdefault((c["make"], c["model"], c["year"], c["text"].lower()), c)
    return list(unique.values())


def prepare_recalls():
    """One row per recall, plus one row for every car model and year it covers."""
    recalls = {}
    vehicles = set()
    for r in read_rows("FLAT_RCL_POST_2010"):
        brand = BRANDS.get(r[2].upper())
        if brand is None or r[10] != "V":
            continue
        if r[1] not in recalls:
            recalls[r[1]] = {
                "id": r[1],
                "report_date": iso(r[15]),
                "affected": r[11],
                "do_not_drive": r[27],
                "park_outside": r[28],
                "parts": set(),
                "defect": clean(r[19]),
                "risk": clean(r[20]),
                "repair": clean(r[21]),
            }
        recalls[r[1]]["parts"].add(r[6])
        vehicles.add((r[1], brand, family(brand, r[3]), r[3], r[4]))
    for r in recalls.values():
        r["parts"] = " | ".join(sorted(r["parts"]))
    names = ["recall_id", "make", "family", "model", "year"]
    return list(recalls.values()), [dict(zip(names, v)) for v in sorted(vehicles)]


if __name__ == "__main__":
    save("data/complaints.csv", prepare_complaints())
    recalls, vehicles = prepare_recalls()
    save("data/recalls.csv", recalls)
    save("data/recall_vehicles.csv", vehicles)