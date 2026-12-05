"""SQLite persistence for Desicord's AI Companion.

Keeps the existing companion_settings and companion_usage tables compatible,
while adding only Companion-specific configuration fields.
"""
from __future__ import annotations

import json
import os
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any

DB_PATH = Path(os.getenv("DESICORD_DB_PATH", "desicord.db"))
DEFAULT_SETTINGS: dict[str, Any] = {
    "enabled": False, "paused": False, "channel_ids": [],
    "interval_minutes": 30, "last_question_at": 0.0,
    "personality": "friendly", "language_priority": ["Roman Urdu", "Urdu", "English", "Hindi"],
    "last_autonomous_at": 0.0,
}


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=15)
    db.execute("PRAGMA busy_timeout=15000")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("""CREATE TABLE IF NOT EXISTS companion_settings (
        guild_id TEXT PRIMARY KEY, enabled INTEGER NOT NULL DEFAULT 0,
        paused INTEGER NOT NULL DEFAULT 0, channel_ids TEXT NOT NULL DEFAULT '[]',
        interval_minutes INTEGER NOT NULL DEFAULT 60, last_question_at REAL NOT NULL DEFAULT 0
    )""")
    columns = {row[1] for row in db.execute("PRAGMA table_info(companion_settings)")}
    migrations = {
        "personality": "TEXT NOT NULL DEFAULT 'friendly'",
        "language_priority": "TEXT NOT NULL DEFAULT '[\"Roman Urdu\",\"Urdu\",\"English\",\"Hindi\"]'",
        "last_autonomous_at": "REAL NOT NULL DEFAULT 0",
    }
    for name, declaration in migrations.items():
        if name not in columns:
            db.execute(f"ALTER TABLE companion_settings ADD COLUMN {name} {declaration}")
    db.execute("""CREATE TABLE IF NOT EXISTS companion_usage (
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id TEXT NOT NULL,
        action TEXT NOT NULL, created_at REAL NOT NULL
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS idx_companion_usage_lookup ON companion_usage(guild_id, action, created_at)")
    return db


@contextmanager
def _connection():
    db = _connect()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_settings(guild_id: int) -> dict[str, Any]:
    with _connection() as db:
        row = db.execute("""SELECT enabled, paused, channel_ids, interval_minutes,
            last_question_at, personality, language_priority, last_autonomous_at
            FROM companion_settings WHERE guild_id=?""", (str(guild_id),)).fetchone()
    if not row:
        return dict(DEFAULT_SETTINGS)
    try:
        channels = json.loads(row[2])
        if not isinstance(channels, list):
            channels = []
    except (TypeError, ValueError):
        channels = []
    try:
        languages = json.loads(row[6])
        if not isinstance(languages, list) or not languages:
            languages = list(DEFAULT_SETTINGS["language_priority"])
    except (TypeError, ValueError):
        languages = list(DEFAULT_SETTINGS["language_priority"])
    personality = row[5] if row[5] in {"friendly", "roast", "rage"} else "friendly"
    try:
        interval = max(12, min(360, int(row[3])))
    except (TypeError, ValueError):
        interval = 30
    return {
        "enabled": bool(row[0]), "paused": bool(row[1]),
        "channel_ids": [int(x) for x in channels if str(x).isdigit()],
        "interval_minutes": interval, "last_question_at": float(row[4] or 0),
        "personality": personality, "language_priority": languages,
        "last_autonomous_at": float(row[7] or 0),
    }


def update_settings(guild_id: int, **changes: Any) -> dict[str, Any]:
    settings = get_settings(guild_id)
    settings.update(changes)
    settings["channel_ids"] = sorted(set(int(x) for x in settings["channel_ids"]))
    settings["interval_minutes"] = max(12, min(360, int(settings["interval_minutes"])))
    if settings["personality"] not in {"friendly", "roast", "rage"}:
        settings["personality"] = "friendly"
    settings["language_priority"] = [x for x in settings["language_priority"] if x in {"Roman Urdu", "Urdu", "English", "Hindi"}]
    if not settings["language_priority"]:
        settings["language_priority"] = list(DEFAULT_SETTINGS["language_priority"])
    with _connection() as db:
        db.execute("""INSERT INTO companion_settings
            (guild_id, enabled, paused, channel_ids, interval_minutes, last_question_at,
             personality, language_priority, last_autonomous_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(guild_id) DO UPDATE SET enabled=excluded.enabled,
            paused=excluded.paused, channel_ids=excluded.channel_ids,
            interval_minutes=excluded.interval_minutes, last_question_at=excluded.last_question_at,
            personality=excluded.personality, language_priority=excluded.language_priority,
            last_autonomous_at=excluded.last_autonomous_at""",
            (str(guild_id), int(settings["enabled"]), int(settings["paused"]),
             json.dumps(settings["channel_ids"]), settings["interval_minutes"],
             float(settings["last_question_at"]), settings["personality"],
             json.dumps(settings["language_priority"]), float(settings["last_autonomous_at"])))
    return settings


def consume_limit(guild_id: int, action: str, limit: int, window_seconds: int) -> bool:
    now = time.time()
    with _connect() as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM companion_usage WHERE guild_id=? AND created_at<?",
                   (str(guild_id), now - 7 * 86400))
        count = db.execute("""SELECT COUNT(*) FROM companion_usage
            WHERE guild_id=? AND action=? AND created_at>=?""",
            (str(guild_id), action, now - window_seconds)).fetchone()[0]
        if count >= limit:
            return False
        db.execute("INSERT INTO companion_usage(guild_id, action, created_at) VALUES (?, ?, ?)",
                   (str(guild_id), action, now))
    return True
