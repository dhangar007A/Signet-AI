import sqlite3
from pathlib import Path
from threading import RLock
from contextlib import contextmanager
from backend.config import DATABASE


class Store:
    def __init__(self, path=DATABASE):
        self.key_dir = (
            None
            if str(path) == ":memory:"
            else str(Path(str(path) + ".keys").resolve())
        )
        self.lock = RLock()
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.sql = self.db.execute
        self.db.executescript("""
        PRAGMA busy_timeout=5000;
        CREATE TABLE IF NOT EXISTS agents(
          id TEXT PRIMARY KEY, name TEXT UNIQUE, card TEXT, secret BLOB,
          score REAL DEFAULT 0, strikes INTEGER DEFAULT 0, created INTEGER);
        CREATE TABLE IF NOT EXISTS nonces(agent TEXT, nonce TEXT, ts INTEGER, PRIMARY KEY(agent,nonce));
        CREATE TABLE IF NOT EXISTS leases(id TEXT PRIMARY KEY, worker TEXT, grantor TEXT, token TEXT, revoked INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY, body TEXT, envelope TEXT, weight INTEGER);
        CREATE UNIQUE INDEX IF NOT EXISTS one_settlement_per_attempt
          ON receipts(json_extract(body,'$.task_id'),json_extract(body,'$.subtask_id'),json_extract(body,'$.worker'));
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, body TEXT);
        CREATE TRIGGER IF NOT EXISTS immutable_update BEFORE UPDATE ON audit BEGIN SELECT RAISE(ABORT,'append only'); END;
        CREATE TRIGGER IF NOT EXISTS immutable_delete BEFORE DELETE ON audit BEGIN SELECT RAISE(ABORT,'append only'); END;
        CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, agent TEXT, score REAL);
        CREATE TABLE IF NOT EXISTS proofs(task TEXT PRIMARY KEY, document TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS requests(key TEXT PRIMARY KEY, fingerprint TEXT, task TEXT UNIQUE);
        """)

    @contextmanager
    def transaction(self):
        with self.lock:
            self.sql("BEGIN IMMEDIATE")
            try:
                yield
            except Exception:
                self.db.rollback()
                raise
            else:
                self.db.commit()

    def rows(self):
        return self.sql("SELECT * FROM agents ORDER BY rowid").fetchall()

    def get(self, did):
        row = self.sql("SELECT * FROM agents WHERE id=?", (did,)).fetchone()
        if row is None:
            raise ValueError("UNKNOWN_AGENT")
        return row

    def named(self, name):
        return self.sql("SELECT id FROM agents WHERE name=?", (name,)).fetchone()[0]
