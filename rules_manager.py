"""Persistent per-guild rules builder and pinned-message publisher."""
from __future__ import annotations

import io
import json
import os
import sqlite3
import time
from collections import defaultdict
import asyncio
from pathlib import Path

import discord
from PIL import Image, ImageDraw, ImageFont, ImageOps

DB_PATH = Path(os.getenv("DESICORD_DB_PATH", "desicord.db"))
MAX_BANNER_BYTES = 4 * 1024 * 1024
BANNER_SIZE = (1200, 450)

RULE_TEMPLATES = {
    "friendly": {
        "name": "Friendly Community",
        "title": "COMMUNITY RULES",
        "rules": [
            "Treat everyone with kindness and respect.",
            "Keep conversations in the correct channels.",
            "No spam, flooding, or unwanted advertising.",
            "Do not harass, threaten, or discriminate against anyone.",
            "Follow Discord's Terms of Service and moderator instructions.",
        ],
    },
    "gaming": {
        "name": "Gaming & Hangout",
        "title": "GAMING SERVER RULES",
        "rules": [
            "Respect teammates and other community members.",
            "No cheating, exploits, or intentionally ruining games.",
            "Keep voice chat friendly; no screaming or disruptive audio.",
            "Use the right channels and mark major spoilers.",
            "No spam, scams, or advertising without staff approval.",
        ],
    },
    "strict": {
        "name": "Safe & Strict",
        "title": "SERVER RULES",
        "rules": [
            "Be respectful. Harassment, hate speech, and threats are prohibited.",
            "No explicit, illegal, harmful, or otherwise prohibited content.",
            "No spam, scams, malicious links, or unauthorised promotion.",
            "Respect privacy. Never share another person's private information.",
            "Follow staff instructions. Serious or repeated violations may result in removal.",
        ],
    },
}
DEFAULT_TEMPLATE = "friendly"
_locks: defaultdict[int, asyncio.Lock] = defaultdict(asyncio.Lock)


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.execute("PRAGMA busy_timeout=10000")
    db.execute("""CREATE TABLE IF NOT EXISTS guild_rules (
        guild_id TEXT PRIMARY KEY,
        template_key TEXT NOT NULL,
        title TEXT NOT NULL,
        rules_json TEXT NOT NULL,
        channel_id TEXT NOT NULL DEFAULT '',
        replace_existing INTEGER NOT NULL DEFAULT 1,
        banner BLOB,
        published_channel_id TEXT NOT NULL DEFAULT '',
        message_id TEXT NOT NULL DEFAULT '',
        updated_at INTEGER NOT NULL,
        updated_by TEXT
    )""")
    return db


def _default_config() -> dict:
    template = RULE_TEMPLATES[DEFAULT_TEMPLATE]
    return {
        "template_key": DEFAULT_TEMPLATE,
        "title": template["title"],
        "rules": list(template["rules"]),
        "channel_id": "",
        "replace_existing": True,
        "banner_custom": False,
        "published_channel_id": "",
        "message_id": "",
    }


def get_rules_config(guild_id: int) -> dict:
    with _connect() as db:
        row = db.execute(
            """SELECT template_key,title,rules_json,channel_id,replace_existing,
                      banner,published_channel_id,message_id
               FROM guild_rules WHERE guild_id=?""", (str(guild_id),)
        ).fetchone()
    if not row:
        return _default_config()
    try:
        rules = json.loads(row[2])
        if not isinstance(rules, list):
            raise ValueError("invalid rules")
    except (TypeError, ValueError):
        rules = list(RULE_TEMPLATES[DEFAULT_TEMPLATE]["rules"])
    return {
        "template_key": row[0] if row[0] in RULE_TEMPLATES else DEFAULT_TEMPLATE,
        "title": row[1],
        "rules": rules,
        "channel_id": row[3],
        "replace_existing": bool(row[4]),
        "banner_custom": row[5] is not None,
        "published_channel_id": row[6],
        "message_id": row[7],
    }


def normalize_rules_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("Invalid rules configuration.")
    template_key = payload.get("template_key", DEFAULT_TEMPLATE)
    if template_key not in RULE_TEMPLATES:
        raise ValueError("Choose one of the available rules templates.")
    title = payload.get("title", RULE_TEMPLATES[template_key]["title"])
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 80:
        raise ValueError("The rules heading must be between 1 and 80 characters.")
    rules = payload.get("rules")
    if not isinstance(rules, list) or not 1 <= len(rules) <= 20:
        raise ValueError("Add between 1 and 20 rules.")
    cleaned = []
    for item in rules:
        if not isinstance(item, str) or not item.strip() or len(item.strip()) > 350:
            raise ValueError("Each rule must contain 1–350 characters.")
        cleaned.append(item.strip())
    if sum(len(item) for item in cleaned) + len(cleaned) * 8 > 3800:
        raise ValueError("The combined rules are too long for one Discord embed. Shorten the rules or use fewer lines.")
    channel_id = payload.get("channel_id", "")
    if channel_id is None:
        channel_id = ""
    if not isinstance(channel_id, str) or (channel_id and not channel_id.isdigit()):
        raise ValueError("Choose a valid text channel.")
    replace_existing = payload.get("replace_existing", True)
    if not isinstance(replace_existing, bool):
        raise ValueError("Replace existing rules must be enabled or disabled.")
    return {
        "template_key": template_key,
        "title": title.strip(),
        "rules": cleaned,
        "channel_id": channel_id,
        "replace_existing": replace_existing,
    }


def save_rules_config(guild_id: int, payload: dict, actor_id: int) -> dict:
    clean = normalize_rules_payload(payload)
    with _connect() as db:
        db.execute(
            """INSERT INTO guild_rules
               (guild_id,template_key,title,rules_json,channel_id,replace_existing,
                updated_at,updated_by)
               VALUES (?,?,?,?,?,?,?,?)
               ON CONFLICT(guild_id) DO UPDATE SET
                 template_key=excluded.template_key,title=excluded.title,
                 rules_json=excluded.rules_json,channel_id=excluded.channel_id,
                 replace_existing=excluded.replace_existing,
                 updated_at=excluded.updated_at,updated_by=excluded.updated_by""",
            (str(guild_id), clean["template_key"], clean["title"],
             json.dumps(clean["rules"], ensure_ascii=False), clean["channel_id"],
             int(clean["replace_existing"]), int(time.time()), str(actor_id)),
        )
    return get_rules_config(guild_id)


def normalize_banner(data: bytes) -> bytes:
    if not data or len(data) > MAX_BANNER_BYTES:
        raise ValueError("Upload a banner image smaller than 4 MB.")
    try:
        with Image.open(io.BytesIO(data)) as source:
            if source.format not in {"PNG", "JPEG", "WEBP"}:
                raise ValueError("Use a PNG, JPG, or WEBP banner.")
            if source.width * source.height > 20_000_000:
                raise ValueError("The image dimensions are too large.")
            source.load()
            image = ImageOps.fit(source.convert("RGB"), BANNER_SIZE, method=Image.Resampling.LANCZOS)
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError("That image could not be opened. Try another PNG, JPG, or WEBP.") from exc
    output = io.BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()


def save_banner(guild_id: int, data: bytes) -> None:
    normalized = normalize_banner(data)
    with _connect() as db:
        db.execute(
            """INSERT INTO guild_rules
               (guild_id,template_key,title,rules_json,banner,updated_at)
               VALUES (?,?,?,?,?,?)
               ON CONFLICT(guild_id) DO UPDATE SET banner=excluded.banner,
                 updated_at=excluded.updated_at""",
            (str(guild_id), DEFAULT_TEMPLATE, RULE_TEMPLATES[DEFAULT_TEMPLATE]["title"],
             json.dumps(RULE_TEMPLATES[DEFAULT_TEMPLATE]["rules"]), normalized, int(time.time())),
        )


def get_banner(guild_id: int) -> bytes | None:
    with _connect() as db:
        row = db.execute("SELECT banner FROM guild_rules WHERE guild_id=?", (str(guild_id),)).fetchone()
    return bytes(row[0]) if row and row[0] else None


def clear_banner(guild_id: int) -> None:
    with _connect() as db:
        db.execute("UPDATE guild_rules SET banner=NULL,updated_at=? WHERE guild_id=?",
                   (int(time.time()), str(guild_id)))


def _load_banner(guild_id: int, server_name: str, title: str) -> bytes:
    with _connect() as db:
        row = db.execute("SELECT banner FROM guild_rules WHERE guild_id=?", (str(guild_id),)).fetchone()
    if row and row[0]:
        return bytes(row[0])
    image = Image.new("RGB", BANNER_SIZE)
    draw = ImageDraw.Draw(image)
    for x in range(BANNER_SIZE[0]):
        ratio = x / BANNER_SIZE[0]
        color = (int(8 + 10 * ratio), int(30 + 38 * ratio), int(18 + 22 * ratio))
        draw.line((x, 0, x, BANNER_SIZE[1]), fill=color)
    draw.ellipse((850, -210, 1320, 260), outline=(70, 145, 92), width=3)
    draw.ellipse((900, -160, 1270, 210), outline=(55, 115, 76), width=2)
    draw.rounded_rectangle((54, 55, 1146, 395), radius=30, outline=(75, 145, 94), width=2)
    draw.text((90, 105), "DESICORD  /  COMMUNITY", fill=(155, 210, 169), font=_font(24, True))
    draw.text((90, 172), title[:40].upper(), fill=(245, 250, 246), font=_font(58, True))
    draw.line((92, 260, 300, 260), fill=(119, 194, 135), width=5)
    name = server_name.strip()[:70] or "Your Discord Server"
    draw.text((90, 294), name, fill=(190, 218, 197), font=_font(30, False))
    draw.text((90, 350), "RESPECT  •  COMMUNITY  •  GOOD VIBES", fill=(128, 174, 139), font=_font(17, True))
    output = io.BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()


def _font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            pass
    return ImageFont.load_default()


async def publish_rules(guild: discord.Guild, replace_existing: bool) -> dict:
    async with _locks[guild.id]:
        config = get_rules_config(guild.id)
        if not config["channel_id"]:
            raise ValueError("Choose a rules channel before publishing.")
        channel = guild.get_channel(int(config["channel_id"]))
        if not isinstance(channel, discord.TextChannel):
            raise ValueError("The selected rules channel no longer exists.")
        me = guild.me
        if me is None:
            raise PermissionError("Desicord could not verify its server permissions.")
        perms = channel.permissions_for(me)
        missing = [name for name, allowed in (
            ("View Channel", perms.view_channel),
            ("Send Messages", perms.send_messages),
            ("Embed Links", perms.embed_links),
            ("Attach Files", perms.attach_files),
            ("Manage Messages (to pin)", perms.manage_messages),
        ) if not allowed]
        if missing:
            raise PermissionError("Desicord needs these channel permissions: " + ", ".join(missing) + ".")
        old_message_id = config["message_id"]
        old_channel_id = config["published_channel_id"]
        if old_message_id and not replace_existing:
            raise ValueError("A rules message is already published. Enable Replace existing rules to update it.")
        banner = _load_banner(guild.id, guild.name, config["title"])
        description = "\n\n".join(f"**{index}.** {rule}" for index, rule in enumerate(config["rules"], 1))
        embed = discord.Embed(
            title=config["title"][:256],
            description=description[:4000],
            color=discord.Color.from_rgb(67, 143, 87),
        )
        embed.set_image(url="attachment://rules-banner.png")
        embed.set_footer(text=f"{guild.name[:150]} • Desicord Rules")
        new_message = await channel.send(
            embed=embed,
            file=discord.File(io.BytesIO(banner), filename="rules-banner.png"),
            allowed_mentions=discord.AllowedMentions.none(),
        )
        try:
            await new_message.pin(reason="Rules published from the Desicord dashboard")
        except (discord.Forbidden, discord.HTTPException) as exc:
            try:
                await new_message.delete()
            except discord.HTTPException:
                pass
            raise PermissionError("Desicord sent the rules, but Discord would not let it pin the message. Check Manage Messages.") from exc

        if old_message_id:
            old_channel = guild.get_channel(int(old_channel_id)) if str(old_channel_id).isdigit() else None
            if isinstance(old_channel, discord.TextChannel):
                try:
                    old_message = await old_channel.fetch_message(int(old_message_id))
                    await old_message.delete()
                except discord.NotFound:
                    pass
                except (discord.Forbidden, discord.HTTPException) as exc:
                    try:
                        await new_message.delete()
                    except discord.HTTPException:
                        pass
                    raise PermissionError("The new rules were posted, but the old rules could not be removed. Check the bot's channel permissions and try again.") from exc

        with _connect() as db:
            db.execute(
                """UPDATE guild_rules SET published_channel_id=?,message_id=?,updated_at=?
                   WHERE guild_id=?""",
                (str(channel.id), str(new_message.id), int(time.time()), str(guild.id)),
            )
        return {"channel_id": str(channel.id), "message_id": str(new_message.id), "pinned": True}


async def remove_published_rules(guild: discord.Guild) -> bool:
    async with _locks[guild.id]:
        config = get_rules_config(guild.id)
        message_id = config["message_id"]
        channel_id = config["published_channel_id"]
        if message_id and str(channel_id).isdigit():
            channel = guild.get_channel(int(channel_id))
            if isinstance(channel, discord.TextChannel):
                try:
                    message = await channel.fetch_message(int(message_id))
                    await message.delete()
                except discord.NotFound:
                    pass
                except (discord.Forbidden, discord.HTTPException) as exc:
                    raise PermissionError("Desicord could not remove the published rules message. Check its channel permissions.") from exc
        with _connect() as db:
            db.execute(
                """UPDATE guild_rules SET message_id='',published_channel_id='',updated_at=?
                   WHERE guild_id=?""", (int(time.time()), str(guild.id))
            )
        return bool(message_id)
