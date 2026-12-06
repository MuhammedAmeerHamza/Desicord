"""Lightweight, persistent per-server XP and leveling for Desicord."""
from __future__ import annotations

import logging
import os
import random
import sqlite3
import time
from pathlib import Path

import discord

log = logging.getLogger("desicord.leveling")
DB_PATH = Path(os.getenv("DESICORD_DB_PATH", "desicord.db"))
XP_COOLDOWN_SECONDS = 60
XP_MIN = 15
XP_MAX = 25
_cooldowns: dict[tuple[int, int], float] = {}
_enabled_cache: dict[int, bool] = {}


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.execute("PRAGMA busy_timeout = 10000")
    db.execute(
        """CREATE TABLE IF NOT EXISTS member_levels (
            guild_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            xp INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (guild_id, user_id)
        )"""
    )
    db.execute(
        """CREATE TABLE IF NOT EXISTS guild_level_settings (
            guild_id TEXT PRIMARY KEY,
            enabled INTEGER NOT NULL DEFAULT 1
        )"""
    )
    return db


def is_enabled(guild_id: int) -> bool:
    if guild_id in _enabled_cache:
        return _enabled_cache[guild_id]
    with _connect() as db:
        row = db.execute(
            "SELECT enabled FROM guild_level_settings WHERE guild_id = ?",
            (str(guild_id),),
        ).fetchone()
    # Leveling is enabled by default for each server.
    enabled = row is None or bool(row[0])
    _enabled_cache[guild_id] = enabled
    return enabled


def set_enabled(guild_id: int, enabled: bool) -> None:
    _enabled_cache[guild_id] = enabled
    with _connect() as db:
        db.execute(
            """INSERT INTO guild_level_settings (guild_id, enabled) VALUES (?, ?)
            ON CONFLICT(guild_id) DO UPDATE SET enabled = excluded.enabled""",
            (str(guild_id), int(enabled)),
        )


def level_from_xp(total_xp: int) -> int:
    """Each level requires progressively more XP: 100 * level squared."""
    return int((max(0, total_xp) / 100) ** 0.5)


def get_rank(guild_id: int, user_id: int) -> tuple[int, int, int, int]:
    with _connect() as db:
        row = db.execute(
            "SELECT xp FROM member_levels WHERE guild_id = ? AND user_id = ?",
            (str(guild_id), str(user_id)),
        ).fetchone()
    total_xp = int(row[0]) if row else 0
    level = level_from_xp(total_xp)
    current_level_floor = level * level * 100
    next_level_floor = (level + 1) * (level + 1) * 100
    progress_xp = total_xp - current_level_floor
    needed_xp = next_level_floor - current_level_floor
    return total_xp, level, progress_xp, needed_xp


def get_leaderboard(guild_id: int, limit: int = 10) -> list[tuple[int, int]]:
    with _connect() as db:
        rows = db.execute(
            """SELECT user_id, xp FROM member_levels
            WHERE guild_id = ? ORDER BY xp DESC, user_id ASC LIMIT ?""",
            (str(guild_id), limit),
        ).fetchall()
    return [(int(user_id), int(xp)) for user_id, xp in rows]


def award_message_xp(guild_id: int, user_id: int) -> tuple[int, int, int] | None:
    """Award XP if the member's per-server cooldown has expired.

    Returns (new_total_xp, previous_level, new_level), or None when on cooldown.
    Message text is never read or stored.
    """
    now = time.monotonic()
    key = (guild_id, user_id)
    last_award = _cooldowns.get(key)
    if last_award is not None and now - last_award < XP_COOLDOWN_SECONDS:
        return None

    gained = random.randint(XP_MIN, XP_MAX)
    with _connect() as db:
        row = db.execute(
            "SELECT xp FROM member_levels WHERE guild_id = ? AND user_id = ?",
            (str(guild_id), str(user_id)),
        ).fetchone()
        old_xp = int(row[0]) if row else 0
        old_level = level_from_xp(old_xp)
        new_xp = old_xp + gained
        db.execute(
            """INSERT INTO member_levels (guild_id, user_id, xp) VALUES (?, ?, ?)
            ON CONFLICT(guild_id, user_id) DO UPDATE SET xp = excluded.xp""",
            (str(guild_id), str(user_id), new_xp),
        )

    _cooldowns[key] = now
    return new_xp, old_level, level_from_xp(new_xp)
