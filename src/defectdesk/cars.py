"""The lists for the dropdowns: brand, then model family, then year."""

import re

# Every car that appears in a complaint or a recall
CARS = """
(SELECT make, family, year FROM complaints
 UNION
 SELECT make, family, year FROM recall_vehicles) AS cars
"""

BRAND_LABELS = {"MERCEDES-BENZ": "Mercedes-Benz", "SMART": "smart", "AUDI": "Audi", "PORSCHE": "Porsche",
                "VOLKSWAGEN": "Volkswagen"}

# BMW also builds motorcycles, such as C 400, G 310 or R 1200. This tool is for cars
BMW_CARS = re.compile(r"\d SERIES|X\d|XM|XB7|Z\d|I\d|IX3?|ACTIVEE|ALPINA")
NOT_CARS = {("MERCEDES-BENZ", "TOURRIDER"), ("MERCEDES-BENZ", "GTA")}  # a coach and a typing error

FAMILY_LABELS = {
    "MERCEDES-BENZ": {
        "A": "A-Class", "B": "B-Class", "C": "C-Class", "E": "E-Class", "G": "G-Class", "R": "R-Class",
        "S": "S-Class", "ML": "M-Class (ML)", "GT": "AMG GT", "SLS": "AMG SLS", "METRIS": "Metris (Vito)",
        "SPRINTER": "Sprinter", "ESPRINTER": "eSprinter", "380": "380 (1981)", "380SL": "380 SL", "190E": "190 E",
    },
    "BMW": {"IX": "iX", "IX3": "iX3", "ACTIVEE": "ActiveE", "ALPINA": "Alpina", "I3": "i3", "I4": "i4",
            "I5": "i5", "I7": "i7", "I8": "i8"},
    "AUDI": {"E-TRON": "e-tron", "E-TRON GT": "e-tron GT", "ALLROAD": "allroad", "Q4": "Q4 e-tron",
             "Q6": "Q6 e-tron"},
    "VOLKSWAGEN": {"CC": "CC", "EOS": "Eos", "ID 4": "ID.4", "ID BUZZ": "ID. Buzz", "GOLF": "Golf (GTI, R, e-Golf)",
                   "ATLAS": "Atlas (Cross Sport)"},
    "PORSCHE": {"CARRERA": "Carrera GT", "718": "718 Spyder", "918": "918 Spyder", "CAYMAN": "Cayman (718)",
                "BOXSTER": "Boxster (718)"},
    "SMART": {"FORTWO": "fortwo"},
}


def is_car(make, family):
    if make == "BMW":
        return BMW_CARS.fullmatch(family) is not None
    return (make, family) not in NOT_CARS


def family_label(make, family):
    """'C' -> 'C-Class', '3 SERIES' -> '3 Series'. Only the name on the page changes, not the data."""
    label = FAMILY_LABELS.get(make, {}).get(family)
    if label:
        return label
    return family.title() if family.isalpha() and len(family) > 3 or "SERIES" in family else family


def list_brands(conn):
    rows = conn.execute(f"SELECT DISTINCT make FROM {CARS} ORDER BY make")
    return [{"value": make, "label": BRAND_LABELS.get(make, make)} for (make,) in rows]


def list_families(conn, make):
    rows = conn.execute(f"SELECT DISTINCT family FROM {CARS} WHERE make = %s ORDER BY family", [make])
    return [{"value": f, "label": family_label(make, f)} for (f,) in rows if is_car(make, f)]


def list_years(conn, make, family):
    rows = conn.execute(
        f"SELECT DISTINCT year FROM {CARS} WHERE make = %s AND family = %s ORDER BY year DESC",
        [make, family],
    )
    return [row[0] for row in rows]
