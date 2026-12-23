"""Local analysis history. Keep extracted text only when explicitly saved."""
import json
import sqlite3
from contextlib import contextmanager

from fastapi import HTTPException

from .analysis import ROOT
from .website import infer_website_name

DB = ROOT / "data" / "history.sqlite3"


@contextmanager
def connect():
    db = sqlite3.connect(DB)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript("""
        CREATE TABLE IF NOT EXISTS analyses(id TEXT PRIMARY KEY, created TEXT, source TEXT, meta TEXT);
        CREATE TABLE IF NOT EXISTS clauses(
          parent TEXT REFERENCES analyses(id) ON DELETE CASCADE, position INTEGER, item TEXT,
          PRIMARY KEY(parent, position));
        CREATE TABLE IF NOT EXISTS findings(
          parent TEXT REFERENCES analyses(id) ON DELETE CASCADE, position INTEGER, item TEXT,
          PRIMARY KEY(parent, position));
        """)
        with db:
            yield db
    finally:
        db.close()


def store(result):
    meta = {k: v for k, v in result.items() if k not in ("clauses", "findings")}
    with connect() as db:
        db.execute("INSERT INTO analyses VALUES(?,?,?,?)",
                   (meta["id"], meta["created"], meta["source"], json.dumps(meta)))
        for table in ("clauses", "findings"):
            db.executemany(f"INSERT INTO {table} VALUES(?,?,?)",
                           [(meta["id"], i, json.dumps(row)) for i, row in enumerate(result[table])])


def add_inferred_name(result, clauses):
    if not result.get("website_name"):
        name = infer_website_name("\n".join(c["text"] for c in clauses))
        if name:
            result["website_name"] = name


def history():
    with connect() as db:
        results = [json.loads(row[0]) for row in db.execute(
            "SELECT meta FROM analyses ORDER BY created DESC")]
        for item in results:
            if not item.get("website_name"):
                clauses = db.execute("SELECT item FROM clauses WHERE parent=? ORDER BY position",
                                     (item["id"],))
                add_inferred_name(item, (json.loads(row[0]) for row in clauses))
        return results


def get(key):
    with connect() as db:
        row = db.execute("SELECT meta FROM analyses WHERE id=?", (key,)).fetchone()
        if not row:
            raise HTTPException(404, "Analysis not found.")
        result = json.loads(row[0])
        for table in ("clauses", "findings"):
            result[table] = [json.loads(item[0]) for item in db.execute(
                f"SELECT item FROM {table} WHERE parent=? ORDER BY position", (key,))]
        add_inferred_name(result, result['clauses'])
        return result


def delete(key):
    with connect() as db:
        if not db.execute("DELETE FROM analyses WHERE id=?", (key,)).rowcount:
            raise HTTPException(404, "Analysis not found.")
