"""Working dashboard-configurable server features for Desicord.

All persisted configuration and moderation records are isolated by guild ID.
"""
from __future__ import annotations

import json
import logging
import os
import re
import sqlite3
import time
from collections import defaultdict, deque
from pathlib import Path

import io
import discord
from discord import app_commands
from discord.ext import commands

from rules_manager import normalize_banner

log = logging.getLogger("desicord.features")
DB_PATH = Path(os.getenv("DESICORD_DB_PATH", "desicord.db"))
INVITE_RE = re.compile(r"(?:discord\.gg/|discord(?:app)?\.com/invite/)[A-Za-z0-9-]+", re.I)
_spam: dict[tuple[int, int], deque[float]] = defaultdict(deque)


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.execute("PRAGMA busy_timeout=10000")
    db.execute("""CREATE TABLE IF NOT EXISTS guild_dashboard_settings (
        guild_id TEXT PRIMARY KEY, settings_json TEXT NOT NULL,
        updated_at INTEGER NOT NULL, updated_by TEXT
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS moderation_cases (
        id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id TEXT NOT NULL,
        actor_id TEXT NOT NULL, target_id TEXT NOT NULL, action TEXT NOT NULL,
        reason TEXT NOT NULL, created_at INTEGER NOT NULL, outcome TEXT NOT NULL DEFAULT 'success'
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS idx_mod_cases_guild ON moderation_cases(guild_id, id DESC)")
    db.execute("""CREATE TABLE IF NOT EXISTS guild_event_banners (guild_id TEXT PRIMARY KEY, banner BLOB NOT NULL)""")
    return db


DEFAULT_SETTINGS = {
    "welcome": {"enabled": False, "channel_id": "", "message": "Welcome {user} to {server}! 🇵🇰"},
    "goodbye": {"enabled": False, "channel_id": "", "message": "{username} has left {server}. Goodbye!"},
    "autorole": {"enabled": False, "role_id": ""},
    "automod": {"enabled": False, "invite_filter": False, "blocked_words": [],
                "spam_limit": 5, "spam_window": 8, "timeout_minutes": 5, "ignored_channel_ids": []},
    "logging": {"enabled": False, "channel_id": "", "member_events": True,
                "message_events": False, "moderation_events": True},
    "leveling": {"level_up_channel_id": "", "level_up_message": "{user} reached level {level}! 🇵🇰"},
}


def get_settings(guild_id: int) -> dict:
    with _connect() as db:
        row = db.execute("SELECT settings_json FROM guild_dashboard_settings WHERE guild_id=?",
                         (str(guild_id),)).fetchone()
    settings = json.loads(json.dumps(DEFAULT_SETTINGS))
    if row:
        try:
            saved = json.loads(row[0])
            for section, values in saved.items():
                if section in settings and isinstance(values, dict):
                    settings[section].update(values)
        except (TypeError, ValueError):
            log.exception("Invalid dashboard settings for guild %s; defaults loaded.", guild_id)
    return settings


def save_settings(guild_id: int, settings: dict, actor_id: int) -> None:
    payload = json.dumps(settings, separators=(",", ":"), ensure_ascii=False)
    with _connect() as db:
        db.execute("""INSERT INTO guild_dashboard_settings
            (guild_id, settings_json, updated_at, updated_by) VALUES (?, ?, ?, ?)
            ON CONFLICT(guild_id) DO UPDATE SET settings_json=excluded.settings_json,
            updated_at=excluded.updated_at, updated_by=excluded.updated_by""",
            (str(guild_id), payload, int(time.time()), str(actor_id)))


def add_case(guild_id: int, actor_id: int, target_id: int, action: str,
             reason: str, outcome: str = "success") -> int:
    with _connect() as db:
        cur = db.execute("""INSERT INTO moderation_cases
            (guild_id,actor_id,target_id,action,reason,created_at,outcome)
            VALUES (?,?,?,?,?,?,?)""",
            (str(guild_id), str(actor_id), str(target_id), action, reason[:500], int(time.time()), outcome))
        return int(cur.lastrowid)


def list_cases(guild_id: int, limit: int = 20) -> list[dict]:
    with _connect() as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("""SELECT id,actor_id,target_id,action,reason,created_at,outcome
            FROM moderation_cases WHERE guild_id=? ORDER BY id DESC LIMIT ?""",
            (str(guild_id), max(1, min(limit, 50)))).fetchall()
    return [dict(row) for row in rows]


def save_event_banner(guild_id: int, data: bytes) -> None:
    banner = normalize_banner(data)
    with _connect() as db:
        db.execute("""INSERT INTO guild_event_banners (guild_id,banner) VALUES (?,?)
            ON CONFLICT(guild_id) DO UPDATE SET banner=excluded.banner""",
            (str(guild_id), banner))


def get_event_banner(guild_id: int) -> bytes | None:
    with _connect() as db:
        row = db.execute("SELECT banner FROM guild_event_banners WHERE guild_id=?",
                         (str(guild_id),)).fetchone()
    return bytes(row[0]) if row else None


def clear_event_banner(guild_id: int) -> None:
    with _connect() as db:
        db.execute("DELETE FROM guild_event_banners WHERE guild_id=?", (str(guild_id),))


def render_template(template: str, member: discord.Member) -> str:
    return (template[:1800].replace("{user}", member.mention)
            .replace("{username}", discord.utils.escape_markdown(member.display_name))
            .replace("{server}", discord.utils.escape_markdown(member.guild.name))
            .replace("{member_count}", str(member.guild.member_count or len(member.guild.members))))


async def send_log(guild: discord.Guild, title: str, description: str) -> None:
    settings = get_settings(guild.id)["logging"]
    if not settings.get("enabled") or not settings.get("channel_id"):
        return
    channel = guild.get_channel(int(settings["channel_id"]))
    if isinstance(channel, discord.TextChannel):
        try:
            await channel.send(embed=discord.Embed(title=title, description=description[:4000],
                                                   color=discord.Color.dark_teal()))
        except (discord.Forbidden, discord.HTTPException):
            log.warning("Unable to post logs for guild %s.", guild.id)


class DashboardFeatures(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        settings = get_settings(member.guild.id)
        auto = settings["autorole"]
        if auto.get("enabled") and auto.get("role_id"):
            role = member.guild.get_role(int(auto["role_id"]))
            if role and role < member.guild.me.top_role and member.guild.me.guild_permissions.manage_roles:
                try:
                    await member.add_roles(role, reason="Desicord configured join auto-role")
                except (discord.Forbidden, discord.HTTPException):
                    log.warning("Auto-role failed for guild %s.", member.guild.id)
        welcome = settings["welcome"]
        if welcome.get("enabled") and welcome.get("channel_id"):
            channel = member.guild.get_channel(int(welcome["channel_id"]))
            if isinstance(channel, discord.TextChannel):
                try:
                    banner = get_event_banner(member.guild.id)
                    content = render_template(welcome.get("message", ""), member)
                    if banner:
                        file = discord.File(io.BytesIO(banner), filename="desicord-event.png")
                        embed = discord.Embed(description=content, color=discord.Color.green())
                        embed.set_image(url="attachment://desicord-event.png")
                        await channel.send(embed=embed, file=file)
                    else:
                        await channel.send(content)
                except (discord.Forbidden, discord.HTTPException):
                    log.warning("Welcome message failed for guild %s.", member.guild.id)
        if settings["logging"].get("member_events"):
            await send_log(member.guild, "Member joined", f"{member.mention} joined the server.")

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        settings = get_settings(member.guild.id)
        goodbye = settings["goodbye"]
        if goodbye.get("enabled") and goodbye.get("channel_id"):
            channel = member.guild.get_channel(int(goodbye["channel_id"]))
            if isinstance(channel, discord.TextChannel):
                try:
                    banner = get_event_banner(member.guild.id)
                    content = render_template(goodbye.get("message", ""), member)
                    if banner:
                        file = discord.File(io.BytesIO(banner), filename="desicord-event.png")
                        embed = discord.Embed(description=content, color=discord.Color.dark_green())
                        embed.set_image(url="attachment://desicord-event.png")
                        await channel.send(embed=embed, file=file)
                    else:
                        await channel.send(content)
                except (discord.Forbidden, discord.HTTPException):
                    log.warning("Goodbye message failed for guild %s.", member.guild.id)
        if settings["logging"].get("member_events"):
            await send_log(member.guild, "Member left", discord.utils.escape_markdown(member.display_name))

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if not message.guild or message.author.bot or message.webhook_id:
            return
        settings = get_settings(message.guild.id)["automod"]
        if not settings.get("enabled"):
            return
        if str(message.channel.id) in set(map(str, settings.get("ignored_channel_ids", []))):
            return
        member = message.author
        if not isinstance(member, discord.Member):
            return
        if member.guild_permissions.manage_messages or member.guild_permissions.administrator:
            return
        if any(r.permissions.manage_messages for r in member.roles):
            return
        reason = ""
        content = message.content.casefold()
        blocked = [str(word).casefold() for word in settings.get("blocked_words", []) if str(word).strip()]
        if settings.get("invite_filter") and INVITE_RE.search(message.content):
            reason = "Discord invite link filter"
        elif any(word in content for word in blocked):
            reason = "Blocked phrase filter"
        else:
            key = (message.guild.id, member.id)
            now = time.monotonic()
            window = max(3, min(int(settings.get("spam_window", 8)), 60))
            events = _spam[key]
            while events and now - events[0] > window:
                events.popleft()
            events.append(now)
            if len(events) >= max(3, min(int(settings.get("spam_limit", 5)), 15)):
                reason = "Message burst / spam filter"
                events.clear()
        if not reason:
            return
        try:
            await message.delete()
        except (discord.Forbidden, discord.NotFound, discord.HTTPException):
            return
        minutes = max(1, min(int(settings.get("timeout_minutes", 5)), 1440))
        try:
            await member.timeout(discord.utils.utcnow() + __import__("datetime").timedelta(minutes=minutes),
                                 reason=f"Desicord AutoMod: {reason}")
            action = f"Deleted message and timed out for {minutes} minutes"
        except (discord.Forbidden, discord.HTTPException):
            action = "Deleted message; timeout unavailable"
        add_case(message.guild.id, self.bot.user.id if self.bot.user else 0,
                 member.id, "automod", reason)
        await send_log(message.guild, "Auto Moderation", f"{member.mention}: {reason}. {action}.")

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message) -> None:
        if message.guild and not message.author.bot:
            settings = get_settings(message.guild.id)["logging"]
            if settings.get("enabled") and settings.get("message_events"):
                await send_log(message.guild, "Message deleted",
                               f"Author: {message.author.mention}\nChannel: {message.channel.mention}\nMessage content is not retained.")

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        if before.guild and not before.author.bot and before.content != after.content:
            settings = get_settings(before.guild.id)["logging"]
            if settings.get("enabled") and settings.get("message_events"):
                await send_log(before.guild, "Message edited",
                               f"Author: {before.author.mention}\nChannel: {before.channel.mention}\nMessage content is not retained.")

    @app_commands.command(name="warn", description="Record a moderation warning for a member.")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    async def warn(self, interaction: discord.Interaction, member: discord.Member, reason: str) -> None:
        if not interaction.user.guild_permissions.moderate_members:
            await interaction.response.send_message("You need Moderate Members permission.", ephemeral=True)
            return
        case_id = add_case(interaction.guild_id, interaction.user.id, member.id, "warn", reason)
        await interaction.response.send_message(f"Warning recorded as case #{case_id} for {member.mention}.", ephemeral=True)
        await send_log(interaction.guild, "Member warned", f"Case #{case_id} · {member.mention}\nReason: {reason[:500]}")

    @app_commands.command(name="timeout", description="Temporarily timeout a server member.")
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    async def timeout_member(self, interaction: discord.Interaction, member: discord.Member,
                             minutes: app_commands.Range[int, 1, 40320], reason: str = "No reason provided") -> None:
        if not interaction.user.guild_permissions.moderate_members:
            await interaction.response.send_message("You need Moderate Members permission.", ephemeral=True)
            return
        if member.top_role >= interaction.user.top_role and interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message("You cannot timeout a member with an equal or higher role.", ephemeral=True)
            return
        try:
            await member.timeout(discord.utils.utcnow() + __import__("datetime").timedelta(minutes=minutes), reason=reason[:500])
        except discord.Forbidden:
            await interaction.response.send_message("Desicord is missing permission or role hierarchy access.", ephemeral=True)
            return
        case_id = add_case(interaction.guild_id, interaction.user.id, member.id, "timeout", reason)
        await interaction.response.send_message(f"Timed out {member.mention} for {minutes} minutes. Case #{case_id}.")
        await send_log(interaction.guild, "Member timed out", f"Case #{case_id} · {member.mention}\nReason: {reason[:500]}")

    @app_commands.command(name="kick", description="Kick a member from this server.")
    @app_commands.guild_only()
    @app_commands.default_permissions(kick_members=True)
    async def kick_member(self, interaction: discord.Interaction, member: discord.Member,
                          reason: str = "No reason provided") -> None:
        if not interaction.user.guild_permissions.kick_members:
            await interaction.response.send_message("You need Kick Members permission.", ephemeral=True)
            return
        if member.top_role >= interaction.user.top_role and interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message("You cannot kick a member with an equal or higher role.", ephemeral=True)
            return
        try:
            await member.kick(reason=reason[:500])
        except discord.Forbidden:
            await interaction.response.send_message("Desicord is missing permission or role hierarchy access.", ephemeral=True)
            return
        case_id = add_case(interaction.guild_id, interaction.user.id, member.id, "kick", reason)
        await interaction.response.send_message(f"Kicked {member.mention}. Case #{case_id}.")
        await send_log(interaction.guild, "Member kicked", f"Case #{case_id} · User ID: {member.id}\nReason: {reason[:500]}")

    @app_commands.command(name="ban", description="Ban a member from this server.")
    @app_commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    async def ban_member(self, interaction: discord.Interaction, member: discord.Member,
                         reason: str = "No reason provided") -> None:
        if not interaction.user.guild_permissions.ban_members:
            await interaction.response.send_message("You need Ban Members permission.", ephemeral=True)
            return
        if member.top_role >= interaction.user.top_role and interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message("You cannot ban a member with an equal or higher role.", ephemeral=True)
            return
        try:
            await member.ban(reason=reason[:500])
        except discord.Forbidden:
            await interaction.response.send_message("Desicord is missing permission or role hierarchy access.", ephemeral=True)
            return
        case_id = add_case(interaction.guild_id, interaction.user.id, member.id, "ban", reason)
        await interaction.response.send_message(f"Banned {member.mention}. Case #{case_id}.")
        await send_log(interaction.guild, "Member banned", f"Case #{case_id} · User ID: {member.id}\nReason: {reason[:500]}")

    @app_commands.command(name="purge", description="Delete recent messages from this channel.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    async def purge(self, interaction: discord.Interaction,
                    amount: app_commands.Range[int, 1, 100]) -> None:
        if not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message("You need Manage Messages permission.", ephemeral=True)
            return
        if not isinstance(interaction.channel, discord.TextChannel):
            await interaction.response.send_message("This command only works in text channels.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        deleted = await interaction.channel.purge(limit=amount)
        await interaction.followup.send(f"Deleted {len(deleted)} messages.", ephemeral=True)
        await send_log(interaction.guild, "Messages purged", f"{interaction.user.mention} deleted {len(deleted)} messages in {interaction.channel.mention}.")


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(DashboardFeatures(bot))
