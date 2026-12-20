"""SQLite persistence for the local Phase 2 demonstration."""
from __future__ import annotations
import os, sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / 'backend' / 'data' / 'phase2.sqlite3'

SCHEMA = '''
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
 role TEXT NOT NULL CHECK(role IN ('user','organisation','admin')),
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS sessions (
 token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS items (
 id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL REFERENCES users(id),
 name TEXT NOT NULL, category TEXT NOT NULL, condition TEXT NOT NULL,
 image_url TEXT, mode TEXT NOT NULL, selected_action TEXT NOT NULL,
 reason TEXT, answers_json TEXT NOT NULL DEFAULT '{}',
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS listings (
 id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL REFERENCES users(id),
 item_id INTEGER REFERENCES items(id), title TEXT NOT NULL, category TEXT NOT NULL,
 condition TEXT NOT NULL, price REAL NOT NULL CHECK(price >= 0),
 description TEXT NOT NULL, specs_json TEXT NOT NULL DEFAULT '{}',
 general_area TEXT NOT NULL, image_url TEXT, status TEXT NOT NULL DEFAULT 'available',
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS inquiries (
 id INTEGER PRIMARY KEY AUTOINCREMENT, listing_id INTEGER NOT NULL REFERENCES listings(id),
 buyer_id INTEGER NOT NULL REFERENCES users(id), message TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS pickups (
 id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id),
 organisation_user_id INTEGER REFERENCES users(id), item_id INTEGER REFERENCES items(id),
 item_name TEXT NOT NULL, category TEXT NOT NULL, action TEXT NOT NULL,
 organization_name TEXT NOT NULL, organization_source TEXT,
 status TEXT NOT NULL DEFAULT 'requested', area TEXT NOT NULL,
 requested_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, accepted_at TEXT, completed_at TEXT,
 note TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS impact_details (
 source TEXT NOT NULL CHECK(source IN ('item','pickup')),
 source_id INTEGER NOT NULL,
 user_id INTEGER NOT NULL REFERENCES users(id),
 weight_kg REAL NOT NULL CHECK(weight_kg > 0 AND weight_kg <= 1000),
 material TEXT NOT NULL,
 co2_kg REAL,
 factor REAL,
 recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(source,source_id)
);
CREATE TABLE IF NOT EXISTS audit (
 id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER REFERENCES users(id),
 action TEXT NOT NULL, target TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
'''

def db_path() -> Path:
    return Path(os.getenv('REVIVE_DB_PATH', str(DEFAULT_DB))).resolve()

@contextmanager
def connection():
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(str(path), timeout=15)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

def initialize():
    with connection() as db:
        db.executescript(SCHEMA)

def log_action(db, user_id: int | None, action: str, target: str):
    db.execute('INSERT INTO audit(user_id,action,target) VALUES(?,?,?)', (user_id, action, target))

def record(row):
    return dict(row) if row is not None else None
