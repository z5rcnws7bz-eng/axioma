"""Single serialized writer and hash-linked append-only event log."""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
from pathlib import Path
import sqlite3

from orchestrator.models import ROOT, config

RUNTIME = ROOT / "memory"
DATABASE = RUNTIME / "research.sqlite3"
STOP = RUNTIME / "stop.request"
ZERO = "0" * 64


def encode(payload):
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest(record):
    return hashlib.sha256(encode(record).encode()).hexdigest()


@contextmanager
def writer():
    RUNTIME.mkdir(parents=True, exist_ok=True)
    with (RUNTIME / "writer.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError("an AXIOMA writer is already active") from error
        db = sqlite3.connect(DATABASE, timeout=5)
        try:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, run TEXT NOT NULL,
                    kind TEXT NOT NULL, payload TEXT NOT NULL, previous TEXT NOT NULL,
                    hash TEXT NOT NULL UNIQUE
                );
                CREATE TRIGGER IF NOT EXISTS no_edit BEFORE UPDATE ON events
                BEGIN SELECT RAISE(ABORT, 'events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS no_delete BEFORE DELETE ON events
                BEGIN SELECT RAISE(ABORT, 'events are append-only'); END;
            """)
            yield db
        finally:
            db.close()


def disk_check(extra):
    roots = ("memory", "logs", "benchmarks", "reports", "figures", "notebooks", "datasets/synthetic")
    used = sum(p.stat().st_size for d in roots for p in (ROOT / d).rglob("*") if p.is_file())
    if extra + used > config("research_budget")["max_generated_bytes"]:
        raise RuntimeError("generated-results storage limit reached")


def emit(db, run, kind, payload):
    stamp = datetime.now(timezone.utc).isoformat()
    record = (stamp, run, kind, payload)
    disk_check(65536 + len(encode(payload).encode()) * 2)
    with db:
        last = db.execute("SELECT hash FROM events ORDER BY id DESC LIMIT 1").fetchone()
        previous = last[0] if last else ZERO
        value = digest([previous, *record])
        db.execute("INSERT INTO events(timestamp,run,kind,payload,previous,hash) VALUES(?,?,?,?,?,?)",
                   (stamp, run, kind, encode(payload), previous, value))
    return payload


@contextmanager
def reader():
    if not DATABASE.exists():
        with sqlite3.connect(":memory:") as db:
            db.execute("CREATE TABLE events (id, timestamp, run, kind, payload, previous, hash)")
            yield db
        return
    db = sqlite3.connect(DATABASE.as_uri() + "?mode=ro", uri=True, timeout=5)
    try:
        yield db
    finally:
        db.close()


def events(db, run=None):
    query = "SELECT timestamp,run,kind,payload,previous,hash FROM events"
    cursor = db.execute(query + " ORDER BY id") if run is None else db.execute(
        query + " WHERE run=? ORDER BY id", (run,))
    return [(t, r, k, json.loads(p), prev, h) for t, r, k, p, prev, h in cursor]


def verify_chain(db):
    last = ZERO
    for stamp, run, kind, payload, previous, value in events(db):
        if previous != last or digest([previous, stamp, run, kind, payload]) != value:
            raise RuntimeError("broken research event chain")
        last = value
    return last


def snapshot(db, run, round_number):
    import tempfile

    folder = RUNTIME / "snapshots"
    folder.mkdir(exist_ok=True)
    disk_check(DATABASE.stat().st_size + 65536)
    target = folder / f"{run}-r{round_number}.sqlite3"
    if target.exists():
        return
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as out:
        temporary = Path(out.name)
    try:
        dest = sqlite3.connect(temporary)
        try:
            db.backup(dest)
        finally:
            dest.close()
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
