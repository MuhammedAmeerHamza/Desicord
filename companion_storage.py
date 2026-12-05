"""SQLite persistence for Desicord AI Companion settings and rate limits."""
from __future__ import annotations

import json
import os
import sqlite3
import time
from pathlib import Path
from typing import Any

DB_PATH = Path(os.getenv("DESICORD_DB_PATH", "desicord.db"))

DEFAULT_SETTINGS: dict[str, Any] = {
    "enabled": False,
    "paused": False,
    "channel_ids": [],
    "interval_minutes": 60,
    "last_question_at": 0.0,
}


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.execute(
        """CREATE TABLE IF NOT EXISTS companion_settings (
            guild_id TEXT PRIMARY KEY,
            enabled INTEGER NOT NULL DEFAULT 0,
            paused INTEGER NOT NULL DEFAULT 0,
            channel_ids TEXT NOT NULL DEFAULT '[]',
            interval_minutes INTEGER NOT NULL DEFAULT 60,
            last_question_at REAL NOT NULL DEFAULT 0
        )"""
    )
    db.execute(
        """CREATE TABLE IF NOT EXISTS companion_usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id TEXT NOT NULL,
            action TEXT NOT NULL,
            created_at REAL NOT NULL
        )"""
    )
    db.execute(
        "CREATE INDEX IF NOT EXISTS idx_companion_usage_lookup "
        "ON companion_usage(guild_id, action, created_at)"
    )
    return db


def get_settings(guild_id: int) -> dict[str, Any]:
    with _connect() as db:
        row = db.execute(
            """SELECT enabled, paused, channel_ids, interval_minutes, last_question_at
               FROM companion_settings WHERE guild_id=?""",
            (str(guild_id),),
        ).fetchone()
    if not row:
        return dict(DEFAULT_SETTINGS)
    try:
        channel_ids = json.loads(row[2])
        if not isinstance(channel_ids, list):
            channel_ids = []
    except (TypeError, ValueError):
        channel_ids = []
    return {
        "enabled": bool(row[0]),
        "paused": bool(row[1]),
        "channel_ids": [int(value) for value in channel_ids if str(value).isdigit()],
        "interval_minutes": max(20, min(360, int(row[3]))),
        "last_question_at": float(row[4] or 0),
    }


def update_settings(guild_id: int, **changes: Any) -> dict[str, Any]:
    settings = get_settings(guild_id)
    settings.update(changes)
    settings["channel_ids"] = sorted(set(int(x) for x in settings["channel_ids"]))
    settings["interval_minutes"] = max(20, min(360, int(settings["interval_minutes"])))
    with _connect() as db:
        db.execute(
            """INSERT INTO companion_settings
               (guild_id, enabled, paused, channel_ids, interval_minutes, last_question_at)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(guild_id) DO UPDATE SET
                 enabled=excluded.enabled,
                 paused=excluded.paused,
                 channel_ids=excluded.channel_ids,
                 interval_minutes=excluded.interval_minutes,
                 last_question_at=excluded.last_question_at""",
            (
                str(guild_id),
                int(bool(settings["enabled"])),
                int(bool(settings["paused"])),
                json.dumps(settings["channel_ids"]),
                settings["interval_minutes"],
                float(settings["last_question_at"]),
            ),
        )
    return settings


def consume_limit(guild_id: int, action: str, limit: int, window_seconds: int) -> bool:
    """Atomically reserve one request within a rolling time window."""
    now = time.time()
    cutoff = now - window_seconds
    with _connect() as db:
        db.execute(
            "DELETE FROM companion_usage WHERE guild_id=? AND created_at<?",
            (str(guild_id), now - 7 * 86400),
        )
        count = db.execute(
            """SELECT COUNT(*) FROM companion_usage
               WHERE guild_id=? AND action=? AND created_at>=?""",
            (str(guild_id), action, cutoff),
        ).fetchone()[0]
        if count >= limit:
            return False
        db.execute(
            "INSERT INTO companion_usage(guild_id, action, created_at) VALUES (?, ?, ?)",
            (str(guild_id), action, now),
        )
    return True
