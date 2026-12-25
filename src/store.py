import sqlite3, json
from contextlib import contextmanager
from datetime import datetime, timezone
from paths33 import ROOT
from .association import Base, ID, Literal, Field

DB = ROOT / "local/events.db"


class Review(Base):
    reviewer: ID
    conclusion: Literal["OK", "NG", "REVIEW"]
    cause: ID
    note: str = Field(min_length=2, max_length=1500)
    revision: int = Field(ge=0)


@contextmanager
def connection():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    try:
        with con:
            con.execute(
                "CREATE TABLE IF NOT EXISTS events(uid TEXT PRIMARY KEY, value TEXT NOT NULL)"
            )
            con.execute(
                "CREATE TABLE IF NOT EXISTS reviews(uid TEXT,revision INTEGER,stamp TEXT,reviewer TEXT,conclusion TEXT,cause TEXT,note TEXT,PRIMARY KEY(uid,revision))"
            )
            yield con
    finally:
        con.close()


def register(row, initial):
    key = row["inspection_id"]
    with connection() as c:
        if key not in initial:
            c.execute(
                "INSERT OR IGNORE INTO events VALUES (?,?)", (key, json.dumps(row))
            )
            prior = json.loads(
                c.execute("SELECT value FROM events WHERE uid=?", (key,)).fetchone()[0]
            )
        else:
            prior = initial[key]
        if prior["raw"] != row["raw"] or prior["rule_version"] != row["rule_version"]:
            raise ValueError("ID_COLLISION")


def extra():
    with connection() as c:
        return {x[0]: json.loads(x[1]) for x in c.execute("SELECT * FROM events")}


def history(uid=None):
    with connection() as c:
        if uid is None:
            return [
                dict(x) for x in c.execute("SELECT * FROM reviews ORDER BY revision")
            ]
        return [
            dict(x)
            for x in c.execute(
                "SELECT * FROM reviews WHERE uid=? ORDER BY revision", (uid,)
            )
        ]


def append(uid, r):
    with connection() as c:
        c.execute("BEGIN IMMEDIATE")
        if (
            c.execute("SELECT COUNT(*) FROM reviews WHERE uid=?", (uid,)).fetchone()[0]
            != r.revision
        ):
            raise ValueError("STALE_REVISION")
        c.execute(
            "INSERT INTO reviews VALUES (?,?,?,?,?,?,?)",
            (
                uid,
                r.revision + 1,
                datetime.now(timezone.utc).isoformat(),
                r.reviewer,
                r.conclusion,
                r.cause,
                r.note,
            ),
        )
    return history(uid)
