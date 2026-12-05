"""SQLite persistence helpers for Desicord Ludo snapshots."""
import json
import sqlite3
from pathlib import Path

DB_PATH = Path("desicord_ludo.sqlite3")

def initialise():
    with sqlite3.connect(DB_PATH) as db:
        db.execute("CREATE TABLE IF NOT EXISTS ludo_games (message_id INTEGER PRIMARY KEY, channel_id INTEGER NOT NULL, guild_id INTEGER NOT NULL, state TEXT NOT NULL, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")

def save(message_id: int, channel_id: int, guild_id: int, game):
    initialise()
    with sqlite3.connect(DB_PATH) as db:
        db.execute("INSERT OR REPLACE INTO ludo_games(message_id, channel_id, guild_id, state, updated_at) VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)",
                   (message_id, channel_id, guild_id, json.dumps(game.to_dict())))

def delete(message_id: int):
    with sqlite3.connect(DB_PATH) as db:
        db.execute("DELETE FROM ludo_games WHERE message_id=?", (message_id,))
