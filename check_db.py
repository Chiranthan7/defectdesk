"""Check that Python can reach the Neon database."""

import os

import psycopg
from dotenv import load_dotenv

load_dotenv()  # reads DATABASE_URL from the .env file

with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    version = conn.execute("SHOW server_version").fetchone()[0]
    vector = conn.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector'").fetchone()[0]

print("Connected to PostgreSQL", version)
print("pgvector version", vector)