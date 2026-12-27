"""Create the tables and load the three clean CSV files into PostgreSQL."""

import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

TABLES = ["complaints", "recalls", "recall_vehicles"]

load_dotenv()

with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    conn.execute(Path("sql/tables.sql").read_text())

    for table in TABLES:
        command = f"COPY {table} FROM STDIN WITH (FORMAT csv, HEADER match)"
        with open(f"data/{table}.csv", "rb") as file, conn.cursor().copy(command) as copy:
            while chunk := file.read(100_000):
                copy.write(chunk)
        rows = conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        print(table, rows, "rows")

print("Done. Everything is saved.")