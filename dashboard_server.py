"""Lightweight same-origin OAuth2 dashboard API for Desicord."""
from __future__ import annotations

import json
import logging
import os
import secrets
import sqlite3
import time
from pathlib import Path
from urllib.parse import urlencode

import aiohttp
import discord
from aiohttp import web

from dashboard_features import get_settings, save_settings, list_cases

log = logging.getLogger("desicord.dashboard")
DISCORD_API = "https://discord.com/api/v10"
# Public Discord Application ID used by the working Desicord bot invite.
DESICORD_APPLICATION_ID = "1492496068766732431"
DB_PATH = Path(os.getenv("DESICORD_DB_PATH", "desicord.db"))
DASHBOARD_DIR = Path(__file__).resolve().parent / "dashboard"
SESSION_COOKIE = "desicord_session"
STATE_COOKIE = "desicord_oauth_state"
SESSION_TTL = 7 * 24 * 60 * 60


def _db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.execute("PRAGMA busy_timeout=10000")
    db.execute("""CREATE TABLE IF NOT EXISTS dashboard_sessions (
        session_id TEXT PRIMARY KEY, user_id TEXT NOT NULL, username TEXT NOT NULL,
        avatar TEXT, access_token TEXT NOT NULL, refresh_token TEXT NOT NULL,
        expires_at INTEGER NOT NULL, created_at INTEGER NOT NULL
    )""")
    return db


def _oauth_config() -> tuple[str, str, str]:
    client_id = os.getenv("DISCORD_CLIENT_ID", "").strip()
    # A placeholder or blank host variable was being sent literally to Discord.
    # The Application ID is public, so safely fall back to the verified bot app ID.
    if not client_id.isdigit():
        log.warning("DISCORD_CLIENT_ID is blank or invalid; using the Desicord Application ID fallback.")
        client_id = DESICORD_APPLICATION_ID
    client_secret = os.getenv("DISCORD_CLIENT_SECRET", "").strip()
    redirect_uri = os.getenv("DASHBOARD_REDIRECT_URI", "").strip()
    if not (client_id and client_secret and redirect_uri):
        raise web.HTTPServiceUnavailable(
            text="Dashboard OAuth is not configured. Set DISCORD_CLIENT_ID, "
                 "DISCORD_CLIENT_SECRET and DASHBOARD_REDIRECT_URI in the hosting environment."
        )
    return client_id, client_secret, redirect_uri


def _secure_cookie(response: web.StreamResponse, name: str, value: str,
                   *, max_age: int, httponly: bool = True) -> None:
    response.set_cookie(name, value, max_age=max_age, httponly=httponly,
                        secure=True, samesite="Lax", path="/")


async def _discord_json(session: aiohttp.ClientSession, url: str, *,
                        token: str | None = None, data: dict | None = None) -> tuple[int, object]:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    async with session.request("POST" if data else "GET", url, headers=headers, data=data) as resp:
        try:
            payload = await resp.json()
        except (aiohttp.ContentTypeError, json.JSONDecodeError):
            payload = {}
        return resp.status, payload


async def dashboard_home(request: web.Request) -> web.StreamResponse:
    return web.FileResponse(DASHBOARD_DIR / "index.html")


async def health(request: web.Request) -> web.Response:
    return web.json_response({"ok": True, "service": "desicord-dashboard"})


async def login(request: web.Request) -> web.StreamResponse:
    client_id, _, redirect_uri = _oauth_config()
    state = secrets.token_urlsafe(32)
    response = web.HTTPFound("https://discord.com/oauth2/authorize?" + urlencode({
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "identify guilds",
        "state": state,
    }))
    _secure_cookie(response, STATE_COOKIE, state, max_age=600)
    raise response


async def oauth_callback(request: web.Request) -> web.StreamResponse:
    client_id, client_secret, redirect_uri = _oauth_config()
    state = request.query.get("state", "")
    saved_state = request.cookies.get(STATE_COOKIE, "")
    code = request.query.get("code", "")
    if not state or not saved_state or not secrets.compare_digest(state, saved_state) or not code:
        raise web.HTTPBadRequest(text="OAuth state check failed. Please return to the dashboard and try again.")

    timeout = aiohttp.ClientTimeout(total=15)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        status, token_data = await _discord_json(
            session, f"{DISCORD_API}/oauth2/token",
            data={"client_id": client_id, "client_secret": client_secret,
                  "grant_type": "authorization_code", "code": code,
                  "redirect_uri": redirect_uri},
        )
        if status != 200 or not isinstance(token_data, dict) or not token_data.get("access_token"):
            # Keep the Discord response details in the host logs (never expose secrets/tokens
            # to the browser) so malformed OAuth configuration can be diagnosed precisely.
            error_code = token_data.get("error") if isinstance(token_data, dict) else None
            error_description = token_data.get("error_description") if isinstance(token_data, dict) else None
            log.error("Discord OAuth token exchange failed: status=%s error=%r description=%r",
                      status, error_code, error_description)
            raise web.HTTPBadGateway(
                text="Discord login could not be completed. Check the FadeHost logs for the OAuth error."
            )
        access_token = str(token_data["access_token"])
        refresh_token = str(token_data.get("refresh_token", ""))
        expires_at = int(time.time()) + int(token_data.get("expires_in", 604800))
        user_status, user = await _discord_json(session, f"{DISCORD_API}/users/@me", token=access_token)
        if user_status != 200 or not isinstance(user, dict) or not user.get("id"):
            raise web.HTTPBadGateway(text="Discord did not return your account details.")

    session_id = secrets.token_urlsafe(40)
    with _db() as db:
        db.execute(
            """INSERT INTO dashboard_sessions
            (session_id,user_id,username,avatar,access_token,refresh_token,expires_at,created_at)
            VALUES (?,?,?,?,?,?,?,?)""",
            (session_id, str(user["id"]), str(user.get("global_name") or user.get("username") or "Discord user"),
             user.get("avatar"), access_token, refresh_token, expires_at, int(time.time())),
        )
    response = web.HTTPFound("/dashboard")
    _secure_cookie(response, SESSION_COOKIE, session_id, max_age=SESSION_TTL)
    response.del_cookie(STATE_COOKIE, path="/")
    raise response


def _get_session(request: web.Request) -> dict | None:
    session_id = request.cookies.get(SESSION_COOKIE)
    if not session_id:
        return None
    with _db() as db:
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT * FROM dashboard_sessions WHERE session_id=?", (session_id,)).fetchone()
    return dict(row) if row else None


async def _valid_access_token(session_data: dict, http: aiohttp.ClientSession) -> str | None:
    if int(session_data["expires_at"]) > int(time.time()) + 60:
        return str(session_data["access_token"])
    refresh_token = str(session_data.get("refresh_token") or "")
    if not refresh_token:
        return None
    client_id, client_secret, _ = _oauth_config()
    status, data = await _discord_json(http, f"{DISCORD_API}/oauth2/token", data={
        "client_id": client_id, "client_secret": client_secret,
        "grant_type": "refresh_token", "refresh_token": refresh_token,
    })
    if status != 200 or not isinstance(data, dict) or not data.get("access_token"):
        return None
    expires_at = int(time.time()) + int(data.get("expires_in", 604800))
    with _db() as db:
        db.execute(
            "UPDATE dashboard_sessions SET access_token=?,refresh_token=?,expires_at=? WHERE session_id=?",
            (data["access_token"], data.get("refresh_token", refresh_token), expires_at,
             session_data["session_id"]),
        )
    return str(data["access_token"])


async def me(request: web.Request) -> web.Response:
    data = _get_session(request)
    if not data:
        return web.json_response({"authenticated": False}, status=401)
    return web.json_response({"authenticated": True, "user": {
        "id": data["user_id"], "username": data["username"], "avatar": data["avatar"]
    }})


async def guilds(request: web.Request) -> web.Response:
    data = _get_session(request)
    if not data:
        return web.json_response({"error": "login_required"}, status=401)
    timeout = aiohttp.ClientTimeout(total=15)
    async with aiohttp.ClientSession(timeout=timeout) as http:
        token = await _valid_access_token(data, http)
        if not token:
            return web.json_response({"error": "session_expired"}, status=401)
        status, user_guilds = await _discord_json(http, f"{DISCORD_API}/users/@me/guilds", token=token)
    if status != 200 or not isinstance(user_guilds, list):
        return web.json_response({"error": "discord_guild_lookup_failed"}, status=502)

    bot_guild_ids = {str(g.id) for g in request.app["bot"].guilds}
    manageable = []
    for guild in user_guilds:
        permissions = int(guild.get("permissions", "0"))
        can_manage = bool(permissions & 0x8 or permissions & 0x20)
        guild_id = str(guild.get("id", ""))
        if can_manage and guild_id in bot_guild_ids:
            manageable.append({
                "id": guild_id, "name": str(guild.get("name", "Discord server")),
                "icon": guild.get("icon"),
            })
    manageable.sort(key=lambda item: item["name"].casefold())
    return web.json_response({"guilds": manageable})


async def guild_overview(request: web.Request) -> web.Response:
    """Return live, privacy-checked statistics for one server."""
    session_data = _get_session(request)
    if not session_data:
        return web.json_response({"error": "login_required"}, status=401)

    guild_id = request.match_info.get("guild_id", "")
    if not guild_id.isdigit():
        return web.json_response({"error": "invalid_server_id"}, status=400)

    bot_guild = request.app["bot"].get_guild(int(guild_id))
    if bot_guild is None:
        return web.json_response({"error": "bot_not_in_server"}, status=404)

    timeout = aiohttp.ClientTimeout(total=15)
    async with aiohttp.ClientSession(timeout=timeout) as http:
        token = await _valid_access_token(session_data, http)
        if not token:
            return web.json_response({"error": "session_expired"}, status=401)
        status, user_guilds = await _discord_json(
            http, f"{DISCORD_API}/users/@me/guilds", token=token
        )

    if status != 200 or not isinstance(user_guilds, list):
        return web.json_response({"error": "discord_guild_lookup_failed"}, status=502)

    # Re-check the logged-in user's permissions for this exact guild on every request.
    authorized = False
    for item in user_guilds:
        if str(item.get("id", "")) != guild_id:
            continue
        permissions = int(item.get("permissions", "0"))
        authorized = bool(permissions & 0x8 or permissions & 0x20)
        break
    if not authorized:
        return web.json_response({"error": "server_access_denied"}, status=403)

    return web.json_response({
        "guild_id": guild_id,
        "bot_connected": True,
        "member_count": bot_guild.member_count,
        "role_count": len(bot_guild.roles),
        "text_channel_count": len(bot_guild.text_channels),
        "leveling_available": True,
    })


async def _authorized_guild_request(request: web.Request):
    """Return (session, guild) after fresh Discord authorization for this guild."""
    session_data = _get_session(request)
    if not session_data:
        return None, None, web.json_response({"error": "login_required"}, status=401)
    guild_id = request.match_info.get("guild_id", "")
    if not guild_id.isdigit():
        return None, None, web.json_response({"error": "invalid_server_id"}, status=400)
    guild = request.app["bot"].get_guild(int(guild_id))
    if guild is None:
        return None, None, web.json_response({"error": "bot_not_in_server"}, status=404)
    timeout = aiohttp.ClientTimeout(total=15)
    async with aiohttp.ClientSession(timeout=timeout) as http:
        token = await _valid_access_token(session_data, http)
        if not token:
            return None, None, web.json_response({"error": "session_expired"}, status=401)
        status, user_guilds = await _discord_json(http, f"{DISCORD_API}/users/@me/guilds", token=token)
    if status != 200 or not isinstance(user_guilds, list):
        return None, None, web.json_response({"error": "discord_guild_lookup_failed"}, status=502)
    allowed = False
    for item in user_guilds:
        if str(item.get("id", "")) == guild_id:
            permissions = int(item.get("permissions", "0"))
            allowed = bool(permissions & 0x8 or permissions & 0x20)
            break
    if not allowed:
        return None, None, web.json_response({"error": "server_access_denied"}, status=403)
    return session_data, guild, None


async def guild_config(request: web.Request) -> web.Response:
    session_data, guild, error = await _authorized_guild_request(request)
    if error:
        return error
    settings = get_settings(guild.id)
    channels = [{"id": str(c.id), "name": c.name, "type": "text"}
                for c in guild.text_channels if c.permissions_for(guild.me).send_messages]
    roles = [{"id": str(r.id), "name": r.name, "managed": r.managed}
             for r in guild.roles if not r.is_default() and not r.managed and r < guild.me.top_role]
    return web.json_response({
        "guild_id": str(guild.id), "guild_name": guild.name, "settings": settings,
        "channels": channels, "roles": roles,
        "capabilities": {"welcome": True, "goodbye": True, "autorole": True,
                         "automod": True, "logging": True, "moderation_commands": True,
                         "leveling_core": True, "social_notifications": False,
                         "scheduled_messages": False, "reaction_roles": False},
    })


async def update_guild_config(request: web.Request) -> web.Response:
    session_data, guild, error = await _authorized_guild_request(request)
    if error:
        return error
    try:
        payload = await request.json()
    except (json.JSONDecodeError, ValueError):
        return web.json_response({"error": "invalid_json"}, status=400)
    if not isinstance(payload, dict):
        return web.json_response({"error": "invalid_payload"}, status=400)
    settings = get_settings(guild.id)
    allowed = {
        "welcome": {"enabled", "channel_id", "message"},
        "goodbye": {"enabled", "channel_id", "message"},
        "autorole": {"enabled", "role_id"},
        "automod": {"enabled", "invite_filter", "blocked_words", "spam_limit",
                    "spam_window", "timeout_minutes", "ignored_channel_ids"},
        "logging": {"enabled", "channel_id", "member_events", "message_events", "moderation_events"},
        "leveling": {"level_up_channel_id", "level_up_message"},
    }
    if set(payload) - set(allowed):
        return web.json_response({"error": "unknown_settings_section"}, status=400)
    text_channel_fields = {
        ("welcome", "channel_id"), ("goodbye", "channel_id"),
        ("logging", "channel_id"), ("leveling", "level_up_channel_id"),
    }
    for section, values in payload.items():
        if not isinstance(values, dict) or set(values) - allowed[section]:
            return web.json_response({"error": f"invalid_{section}_settings"}, status=400)
        for key, value in values.items():
            if key == "enabled" or key in {"invite_filter", "member_events", "message_events", "moderation_events"}:
                if not isinstance(value, bool):
                    return web.json_response({"error": f"{section}.{key}_must_be_boolean"}, status=400)
            elif (section, key) in text_channel_fields:
                if value in ("", None):
                    settings[section][key] = ""
                    continue
                channel = guild.get_channel(int(value)) if str(value).isdigit() else None
                if not isinstance(channel, discord.TextChannel):
                    return web.json_response({"error": f"invalid_channel_for_{section}"}, status=400)
                settings[section][key] = str(channel.id)
                continue
            elif section == "autorole" and key == "role_id":
                if value in ("", None):
                    settings[section][key] = ""
                    continue
                role = guild.get_role(int(value)) if str(value).isdigit() else None
                if role is None or role.managed or role.is_default() or role >= guild.me.top_role:
                    return web.json_response({"error": "invalid_or_unassignable_role"}, status=400)
                settings[section][key] = str(role.id)
                continue
            elif section == "automod" and key == "blocked_words":
                if not isinstance(value, list) or len(value) > 25 or any(
                    not isinstance(x, str) or not x.strip() or len(x) > 50 for x in value
                ):
                    return web.json_response({"error": "blocked_words_must_be_up_to_25_short_strings"}, status=400)
                settings[section][key] = list(dict.fromkeys(x.strip() for x in value))
                continue
            elif section == "automod" and key == "ignored_channel_ids":
                if not isinstance(value, list) or len(value) > 30:
                    return web.json_response({"error": "invalid_ignored_channels"}, status=400)
                ids = []
                for raw in value:
                    channel = guild.get_channel(int(raw)) if str(raw).isdigit() else None
                    if not isinstance(channel, discord.TextChannel):
                        return web.json_response({"error": "invalid_ignored_channel"}, status=400)
                    ids.append(str(channel.id))
                settings[section][key] = ids
                continue
            elif section == "automod" and key in {"spam_limit", "spam_window", "timeout_minutes"}:
                bounds = {"spam_limit": (3, 15), "spam_window": (3, 60), "timeout_minutes": (1, 1440)}
                if not isinstance(value, int) or isinstance(value, bool) or not bounds[key][0] <= value <= bounds[key][1]:
                    return web.json_response({"error": f"{key}_out_of_range"}, status=400)
            elif key in {"message", "level_up_message"}:
                if not isinstance(value, str) or len(value) > 1800:
                    return web.json_response({"error": f"{section}.{key}_must_be_text_under_1800_chars"}, status=400)
            settings[section][key] = value
    save_settings(guild.id, settings, int(session_data["user_id"]))
    return web.json_response({"ok": True, "settings": settings})


async def guild_cases(request: web.Request) -> web.Response:
    _, guild, error = await _authorized_guild_request(request)
    if error:
        return error
    return web.json_response({"cases": list_cases(guild.id, limit=30)})


async def logout(request: web.Request) -> web.StreamResponse:
    session_id = request.cookies.get(SESSION_COOKIE)
    if session_id:
        with _db() as db:
            db.execute("DELETE FROM dashboard_sessions WHERE session_id=?", (session_id,))
    response = web.json_response({"ok": True})
    response.del_cookie(SESSION_COOKIE, path="/")
    return response


def create_dashboard_app(bot) -> web.Application:
    app = web.Application(client_max_size=64 * 1024)
    app["bot"] = bot
    app.router.add_get("/", lambda request: web.HTTPFound("/dashboard"))
    app.router.add_get("/dashboard", dashboard_home)
    app.router.add_get("/dashboard/auth.js", lambda request: web.FileResponse(DASHBOARD_DIR / "auth.js"))
    app.router.add_get("/dashboard/config.js", lambda request: web.FileResponse(DASHBOARD_DIR / "config.js"))
    app.router.add_get("/api/health", health)
    app.router.add_get("/login", login)
    app.router.add_get("/auth/callback", oauth_callback)
    app.router.add_get("/api/me", me)
    app.router.add_get("/api/guilds", guilds)
    app.router.add_get("/api/guilds/{guild_id}/overview", guild_overview)
    app.router.add_get("/api/guilds/{guild_id}/config", guild_config)
    app.router.add_put("/api/guilds/{guild_id}/config", update_guild_config)
    app.router.add_get("/api/guilds/{guild_id}/cases", guild_cases)
    app.router.add_post("/logout", logout)
    return app


async def start_dashboard(bot) -> web.AppRunner:
    port = int(os.getenv("PORT", "8080"))
    app = create_dashboard_app(bot)
    runner = web.AppRunner(app, access_log=log)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=port)
    await site.start()
    log.info("Dashboard HTTP server listening on port %s", port)
    return runner
