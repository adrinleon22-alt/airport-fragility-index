"""Run a SQL file against the database:  python src/query.py sql/01_recovery.sql"""
import sqlite3
import sys
from pathlib import Path

db = sqlite3.connect(Path(__file__).resolve().parent.parent / "data" / "airports.db")
cursor = db.execute(Path(sys.argv[1]).read_text(encoding="utf-8"))
print(" | ".join(column[0] for column in cursor.description))
for row in cursor:
    print(" | ".join(str(value) for value in row))
