"""Penyimpanan lokal SQLite. Tidak memakai cloud database."""
import sqlite3
from uuid import uuid4
from pathlib import Path

DB_FILE = Path(__file__).parent / "smarttask.db"


def connect():
    c = sqlite3.connect(DB_FILE)
    c.row_factory = sqlite3.Row
    return c


def init():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, course TEXT NOT NULL,
            deadline TEXT NOT NULL, minutes INTEGER NOT NULL, importance INTEGER NOT NULL,
            done INTEGER DEFAULT 0)""")
        c.execute("""CREATE TABLE IF NOT EXISTS events (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, start TEXT NOT NULL,
            end TEXT NOT NULL, kind TEXT NOT NULL, task_id TEXT,
            external_uid TEXT UNIQUE)""")


def tasks():
    with connect() as c:
        return [dict(r) for r in c.execute("SELECT * FROM tasks ORDER BY deadline")]


def events():
    with connect() as c:
        return [dict(r) for r in c.execute("SELECT * FROM events ORDER BY start")]


def add_task(name, course, deadline, minutes, importance):
    with connect() as c:
        c.execute("INSERT INTO tasks VALUES (?,?,?,?,?,?,0)",
                  (uuid4().hex, name, course, deadline, minutes, importance))


def set_done(task_id, done=True):
    with connect() as c:
        c.execute("UPDATE tasks SET done=? WHERE id=?", (int(done), task_id))


def delete_task(task_id):
    with connect() as c:
        c.execute("DELETE FROM events WHERE task_id=?", (task_id,))
        c.execute("DELETE FROM tasks WHERE id=?", (task_id,))


def add_event(title, start, end, kind="busy", task_id=None, external_uid=None):
    with connect() as c:
        c.execute("""INSERT OR IGNORE INTO events
                     (id,title,start,end,kind,task_id,external_uid)
                     VALUES (?,?,?,?,?,?,?)""",
                  (uuid4().hex, title, start, end, kind, task_id, external_uid))


def delete_event(event_id):
    with connect() as c:
        c.execute("DELETE FROM events WHERE id=?", (event_id,))


def save_proposal(proposal):
    with connect() as c:
        for e in proposal["sessions"]:
            c.execute("""INSERT INTO events (id,title,start,end,kind,task_id)
                         VALUES (?,?,?,?,?,?)""",
                      (uuid4().hex, e["title"], e["start"], e["end"], "planned", e["task_id"]))
