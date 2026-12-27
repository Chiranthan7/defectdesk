"""The lists for the dropdowns: brand, then model family, then year."""

# Every car that appears in a complaint or a recall
CARS = """
(SELECT make, family, year FROM complaints
 UNION
 SELECT make, family, year FROM recall_vehicles) AS cars
"""


def list_brands(conn):
    rows = conn.execute(f"SELECT DISTINCT make FROM {CARS} ORDER BY make")
    return [row[0] for row in rows]


def list_families(conn, make):
    rows = conn.execute(f"SELECT DISTINCT family FROM {CARS} WHERE make = %s ORDER BY family", [make])
    return [row[0] for row in rows]


def list_years(conn, make, family):
    rows = conn.execute(
        f"SELECT DISTINCT year FROM {CARS} WHERE make = %s AND family = %s ORDER BY year DESC",
        [make, family],
    )
    return [row[0] for row in rows]