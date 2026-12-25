"""Top.gg v1 voting rewards for Desicord."""
from __future__ import annotations

import hashlib
import hmac
import logging
import os
import re
import sqlite3
import time
from pathlib import Path

import discord
from aiohttp import web
from discord import app_commands

log = logging.getLogger("desicord.voting")
DB_PATH = Path(os.getenv("DESICORD_DB_PATH", "desicord.db"))
TOPGG_BOT_ID = os.getenv("TOPGG_BOT_ID", "1492496068766732431")
POINTS_PER_VOTE = 10
VOTE_URL = f"https://top.gg/bot/{TOPGG_BOT_ID}/vote"


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.execute("PRAGMA busy_timeout=10000")
    db.execute("""CREATE TABLE IF NOT EXISTS topgg_votes (
        vote_id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        weight INTEGER NOT NULL,
        created_at TEXT NOT NULL,
        received_at INTEGER NOT NULL
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS idx_topgg_votes_user ON topgg_votes(user_id)")
    db.execute("""CREATE TABLE IF NOT EXISTS topgg_guild_vote_roles (
        guild_id TEXT PRIMARY KEY,
        role_id TEXT NOT NULL,
        votes_required INTEGER NOT NULL
    )""")
    return db


def verify_signature(raw_body: bytes, header: str, secret: str, *, now: int | None = None) -> bool:
    """Verify Top.gg v1 HMAC-SHA256 signature and five-minute replay window."""
    if not secret:
        return False
    parts: dict[str, str] = {}
    for item in header.split(","):
        if "=" not in item:
            return False
        key, value = item.split("=", 1)
        parts[key.strip()] = value.strip()
    timestamp, received = parts.get("t", ""), parts.get("v1", "")
    if not timestamp.isdigit() or not re.fullmatch(r"[0-9a-fA-F]{64}", received):
        return False
    current = int(time.time()) if now is None else now
    if abs(current - int(timestamp)) > 300:
        return False
    message = timestamp.encode("ascii") + b"." + raw_body
    expected = hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, received.lower())


def record_vote(vote_id: str, user_id: str, weight: int, created_at: str) -> bool:
    """Store a vote once. Returns False for a duplicate delivery."""
    if not vote_id or not user_id or weight not in (1, 2):
        raise ValueError("Invalid Top.gg vote data.")
    with _connect() as db:
        cursor = db.execute(
            "INSERT OR IGNORE INTO topgg_votes(vote_id,user_id,weight,created_at,received_at) VALUES(?,?,?,?,?)",
            (vote_id, user_id, weight, created_at, int(time.time())),
        )
        return cursor.rowcount == 1


def get_vote_stats(user_id: int | str) -> tuple[int, int]:
    with _connect() as db:
        row = db.execute(
            "SELECT COUNT(*), COALESCE(SUM(weight),0) FROM topgg_votes WHERE user_id=?",
            (str(user_id),),
        ).fetchone()
    return int(row[0]), int(row[1])


def get_points(user_id: int | str) -> int:
    return get_vote_stats(user_id)[1] * POINTS_PER_VOTE


def get_leaderboard(limit: int = 10) -> list[tuple[int, int]]:
    with _connect() as db:
        rows = db.execute(
            "SELECT user_id, SUM(weight) AS total FROM topgg_votes "
            "GROUP BY user_id ORDER BY total DESC, user_id ASC LIMIT ?",
            (limit,),
        ).fetchall()
    return [(int(user_id), int(weight)) for user_id, weight in rows]


def set_guild_vote_role(guild_id: int, role_id: int, votes_required: int) -> None:
    if votes_required < 1 or votes_required > 10000:
        raise ValueError("Votes required must be between 1 and 10,000.")
    with _connect() as db:
        db.execute(
            "INSERT INTO topgg_guild_vote_roles(guild_id,role_id,votes_required) VALUES(?,?,?) "
            "ON CONFLICT(guild_id) DO UPDATE SET role_id=excluded.role_id, votes_required=excluded.votes_required",
            (str(guild_id), str(role_id), votes_required),
        )


def clear_guild_vote_role(guild_id: int) -> None:
    with _connect() as db:
        db.execute("DELETE FROM topgg_guild_vote_roles WHERE guild_id=?", (str(guild_id),))


async def _apply_server_roles(bot: discord.Client, user_id: int, total_votes: int) -> None:
    with _connect() as db:
        rules = db.execute("SELECT guild_id, role_id, votes_required FROM topgg_guild_vote_roles").fetchall()
    for guild_id, role_id, required in rules:
        guild = bot.get_guild(int(guild_id))
        if guild is None or total_votes < int(required):
            continue
        role = guild.get_role(int(role_id))
        if role is None or guild.me is None or role >= guild.me.top_role:
            continue
        try:
            member = guild.get_member(user_id) or await guild.fetch_member(user_id)
            if role not in member.roles:
                await member.add_roles(role, reason="Desicord Top.gg voter reward")
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            log.info("Could not apply Top.gg voter role in guild %s for user %s.", guild_id, user_id)


async def topgg_webhook(request: web.Request) -> web.Response:
    secret = os.getenv("TOPGG_WEBHOOK_SECRET", "").strip()
    raw_body = await request.read()
    signature = request.headers.get("x-topgg-signature", "")
    if not verify_signature(raw_body, signature, secret):
        return web.json_response({"error": "invalid_webhook_signature"}, status=401)
    try:
        import json
        payload = json.loads(raw_body)
    except (ValueError, TypeError):
        return web.json_response({"error": "invalid_json"}, status=400)
    if not isinstance(payload, dict):
        return web.json_response({"error": "invalid_payload"}, status=400)
    event_type = payload.get("type")
    data = payload.get("data")
    if event_type == "webhook.test":
        return web.Response(status=204)
    if event_type != "vote.create" or not isinstance(data, dict):
        return web.json_response({"error": "unsupported_event"}, status=400)
    project = data.get("project") or {}
    if not isinstance(project, dict) or str(project.get("platform_id", "")) != TOPGG_BOT_ID:
        return web.json_response({"error": "wrong_project"}, status=400)
    user = data.get("user") or {}
    if not isinstance(user, dict):
        return web.json_response({"error": "missing_user"}, status=400)
    user_id = str(user.get("platform_id", ""))
    vote_id = str(data.get("id", ""))
    weight = data.get("weight", 1)
    created_at = str(data.get("created_at", ""))
    if not user_id.isdigit() or not vote_id or isinstance(weight, bool) or weight not in (1, 2):
        return web.json_response({"error": "invalid_vote_data"}, status=400)
    try:
        inserted = record_vote(vote_id, user_id, int(weight), created_at)
    except (ValueError, sqlite3.Error):
        log.exception("Could not persist Top.gg vote.")
        return web.json_response({"error": "vote_storage_failed"}, status=500)
    if inserted:
        _, total_votes = get_vote_stats(user_id)
        bot = request.app["bot"]
        bot.loop.create_task(_apply_server_roles(bot, int(user_id), total_votes))
        log.info("Recorded Top.gg vote %s for Discord user %s (weight %s).", vote_id, user_id, weight)
    return web.Response(status=204)


def setup(bot: discord.Client) -> None:
    @bot.tree.command(name="vote", description="Vote for Desicord on Top.gg and support the bot.")
    async def vote(interaction: discord.Interaction) -> None:
        view = discord.ui.View()
        view.add_item(discord.ui.Button(label="Vote for Desicord on Top.gg", style=discord.ButtonStyle.link, url=VOTE_URL, emoji="🗳️"))
        await interaction.response.send_message(
            "Thanks for supporting Desicord! Vote on Top.gg to earn 10 points per vote. 🇵🇰",
            view=view, ephemeral=True,
        )

    @bot.tree.command(name="votes", description="See your verified Desicord voting stats and points.")
    async def votes(interaction: discord.Interaction) -> None:
        count, weighted = get_vote_stats(interaction.user.id)
        await interaction.response.send_message(
            f"🗳️ Your Desicord voting stats\nVerified vote events: {count}\nVote credits: {weighted}\nPoints: {get_points(interaction.user.id)}",
            ephemeral=True,
        )

    @bot.tree.command(name="vote-rewards", description="See how Desicord voting rewards work.")
    async def vote_rewards(interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            "Desicord Voting Rewards 🇵🇰\n• 1 verified vote = 10 global points.\n"
            "• Double-vote events award 20 points.\n"
            "• Server admins can configure an optional voter role with /vote-role.\n"
            "• Use /votes to check your points and /vote-leaderboard to see top voters.",
            ephemeral=True,
        )

    @bot.tree.command(name="vote-leaderboard", description="Show Desicord's global Top.gg voter leaderboard.")
    async def vote_leaderboard(interaction: discord.Interaction) -> None:
        entries = get_leaderboard()
        if not entries:
            await interaction.response.send_message("No verified votes have been recorded yet. Use /vote to support Desicord!")
            return
        lines = []
        for position, (user_id, weighted) in enumerate(entries, start=1):
            medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(position, f"**{position}.**")
            lines.append(f"{medal} <@{user_id}> — **{weighted * POINTS_PER_VOTE} points**")
        embed = discord.Embed(title="🏆 Desicord Global Voter Leaderboard", description="\n".join(lines), color=discord.Color.gold())
        await interaction.response.send_message(embed=embed)

    @bot.tree.command(name="vote-role", description="Set this server's automatic role reward for voters.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.describe(role="Role to give verified Desicord voters", votes_required="Total verified vote credits needed (1–10,000)")
    async def vote_role(interaction: discord.Interaction, role: discord.Role, votes_required: app_commands.Range[int, 1, 10000]) -> None:
        if not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You need Manage Server permission.", ephemeral=True)
            return
        if role.is_default() or role.managed or interaction.guild.me is None or role >= interaction.guild.me.top_role:
            await interaction.response.send_message("I can't assign that role. Move Desicord's highest role above the reward role and choose a normal server role.", ephemeral=True)
            return
        set_guild_vote_role(interaction.guild_id, role.id, votes_required)
        await interaction.response.send_message(
            f"Configured {role.name} as this server's voter reward after {votes_required} vote credits. New verified votes will trigger eligible rewards.",
            ephemeral=True,
        )

    @bot.tree.command(name="vote-role-clear", description="Disable this server's automatic voter role reward.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def vote_role_clear(interaction: discord.Interaction) -> None:
        if not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You need Manage Server permission.", ephemeral=True)
            return
        clear_guild_vote_role(interaction.guild_id)
        await interaction.response.send_message("This server's automatic voter role reward has been disabled.", ephemeral=True)
