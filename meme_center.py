"""Desicord Meme Center: regional/category feeds, duplicate history and personal favorites."""
from __future__ import annotations

import json
import logging
import os
import random
import sqlite3
from pathlib import Path
from typing import Any

import aiohttp
import discord

log = logging.getLogger("desicord.memes")
DB_PATH = Path(os.getenv("DESICORD_DB_PATH", "desicord.db"))

# Sources are deliberately separated by subject, region and language.
# The meme-api.com endpoint is a Reddit-backed public source; availability and
# community moderation are controlled by Reddit, not Desicord.
CATEGORY_SOURCES = {
    "Anime & Manga": ["animemes", "goodanimemes"],
    "Programming": ["ProgrammerHumor"],
    "Technology": ["techsupportgore", "technology"],
    "Gaming": ["gamingmemes", "PewdiepieSubmissions"],
    "Everyday Life": ["me_irl", "2meirl4meirl"],
    "Dark Humor": ["darkmemes"],
    "Animals": ["AnimalsBeingBros", "aww"],
    "Movies & TV": ["MovieDetails", "PrequelMemes"],
    "Education": ["SchoolMemes"],
    "Work & Office": ["antiwork", "WorkReform"],
    "Nostalgia & Archive": ["AdviceAnimals", "MemeTemplatesOfficial", "classicmemes", "nostalgia"],
    "General Internet": ["memes", "dankmemes", "wholesomememes", "britishproblems", "CasualUK", "2westerneurope4u", "EuropeMemes", "chutyapa", "PakMemeistan", "IndianDankMemes", "dankinindia", "BangladeshMemes", "RussianMemes"],
}

REGION_SOURCES = {
    "USA": ["memes", "dankmemes", "ProgrammerHumor", "gamingmemes", "animemes", "me_irl", "wholesomememes", "AdviceAnimals", "AnimalsBeingBros", "SchoolMemes", "MovieDetails", "darkmemes", "techsupportgore"],
    "UK & Ireland": ["britishproblems", "CasualUK"],
    "Europe": ["2westerneurope4u", "EuropeMemes"],
    "Pakistan": ["chutyapa", "PakMemeistan"],
    "India": ["IndianDankMemes", "dankinindia"],
    "Bangladesh": ["BangladeshMemes"],
    "Russia": ["RussianMemes"],
}
REGION_GROUPS = {
    "English-Speaking Community": ["USA", "UK & Ireland", "Europe"],
}
LANGUAGE_SOURCES = {
    "English": ["memes", "dankmemes", "ProgrammerHumor", "gamingmemes", "animemes", "me_irl", "wholesomememes", "AdviceAnimals", "AnimalsBeingBros", "SchoolMemes", "MovieDetails", "darkmemes", "techsupportgore", "britishproblems", "CasualUK", "2westerneurope4u", "EuropeMemes"],
    "Urdu": ["chutyapa", "PakMemeistan"],
    "Hindi": ["IndianDankMemes", "dankinindia"],
    "Roman Urdu": ["chutyapa", "PakMemeistan"],
    "Russian": ["RussianMemes"],
    "Bengali": ["BangladeshMemes"],
}

CATEGORIES = list(CATEGORY_SOURCES)
REGIONS = list(REGION_SOURCES) + list(REGION_GROUPS)
LANGUAGES = list(LANGUAGE_SOURCES)
FILTERS = ["Block NSFW", "Block spoilers", "Allow dark humor"]
DEFAULTS = {
    "categories": ["General Internet", "Everyday Life"],
    "regions": ["USA", "UK & Ireland", "Europe"],
    "languages": ["English"],
    "filters": ["Block NSFW", "Block spoilers"],
}
HISTORY_LIMIT = 500
FETCH_ATTEMPTS = 30


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.execute("""CREATE TABLE IF NOT EXISTS guild_meme_preferences (
        guild_id TEXT PRIMARY KEY, categories TEXT NOT NULL,
        regions TEXT NOT NULL, languages TEXT NOT NULL)""")
    columns = {row[1] for row in db.execute("PRAGMA table_info(guild_meme_preferences)")}
    if "filters_json" not in columns:
        db.execute("ALTER TABLE guild_meme_preferences ADD COLUMN filters_json TEXT NOT NULL DEFAULT '[]'")
    db.execute("""CREATE TABLE IF NOT EXISTS meme_seen (
        user_id TEXT NOT NULL, post_url TEXT NOT NULL, seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY(user_id, post_url))""")
    db.execute("""CREATE INDEX IF NOT EXISTS idx_meme_seen_user_time
        ON meme_seen(user_id, seen_at)""")
    db.execute("""CREATE TABLE IF NOT EXISTS meme_favorites (
        user_id TEXT NOT NULL, post_url TEXT NOT NULL, image_url TEXT NOT NULL,
        title TEXT NOT NULL, subreddit TEXT NOT NULL, saved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY(user_id, post_url))""")
    return db


def _clean(values: Any, allowed: list[str], fallback: list[str]) -> list[str]:
    if not isinstance(values, list):
        return list(fallback)
    cleaned = list(dict.fromkeys(x for x in values if isinstance(x, str) and x in allowed))
    return cleaned or list(fallback)


def load_preferences(guild_id: int) -> dict[str, list[str]]:
    with _connect() as db:
        row = db.execute(
            "SELECT categories, regions, languages, filters_json FROM guild_meme_preferences WHERE guild_id=?",
            (str(guild_id),),
        ).fetchone()
    if not row:
        return {key: list(value) for key, value in DEFAULTS.items()}
    try:
        return {
            "categories": _clean(json.loads(row[0]), CATEGORIES, DEFAULTS["categories"]),
            "regions": _clean(json.loads(row[1]), REGIONS, DEFAULTS["regions"]),
            "languages": _clean(json.loads(row[2]), LANGUAGES, DEFAULTS["languages"]),
            "filters": _clean(json.loads(row[3] or "[]"), FILTERS, DEFAULTS["filters"]),
        }
    except (TypeError, ValueError):
        return {key: list(value) for key, value in DEFAULTS.items()}


def save_preferences(guild_id: int, prefs: dict[str, Any]) -> None:
    categories = _clean(prefs.get("categories"), CATEGORIES, DEFAULTS["categories"])
    regions = _clean(prefs.get("regions"), REGIONS, DEFAULTS["regions"])
    languages = _clean(prefs.get("languages"), LANGUAGES, DEFAULTS["languages"])
    filters = _clean(prefs.get("filters"), FILTERS, DEFAULTS["filters"])
    with _connect() as db:
        db.execute("""INSERT INTO guild_meme_preferences
            (guild_id, categories, regions, languages, filters_json) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(guild_id) DO UPDATE SET
            categories=excluded.categories, regions=excluded.regions,
            languages=excluded.languages, filters_json=excluded.filters_json""",
            (str(guild_id), json.dumps(categories), json.dumps(regions),
             json.dumps(languages), json.dumps(filters)))


def _expanded_regions(selected: list[str]) -> set[str]:
    result: set[str] = set()
    for region in selected:
        result.update(REGION_GROUPS.get(region, [region]))
    return result


def _candidate_sources(prefs: dict[str, list[str]]) -> list[str]:
    selected_categories = list(prefs["categories"])
    if "Dark Humor" in selected_categories and "Allow dark humor" not in prefs["filters"]:
        selected_categories.remove("Dark Humor")
    category_sources = {source for category in selected_categories
                        for source in CATEGORY_SOURCES.get(category, [])}
    regions = _expanded_regions(prefs["regions"])
    region_sources = {source for region in regions for source in REGION_SOURCES.get(region, [])}
    language_sources = {source for language in prefs["languages"]
                        for source in LANGUAGE_SOURCES.get(language, [])}
    # Intersect all three dimensions. This prevents a source selected for one
    # region from leaking into a different region merely because categories match.
    candidates = category_sources & region_sources & language_sources
    result = list(candidates)
    random.shuffle(result)
    return result


def _was_seen(user_id: int, post_url: str) -> bool:
    with _connect() as db:
        return db.execute("SELECT 1 FROM meme_seen WHERE user_id=? AND post_url=?",
                          (str(user_id), post_url)).fetchone() is not None


def record_seen(user_id: int, post_url: str) -> None:
    with _connect() as db:
        db.execute("INSERT OR IGNORE INTO meme_seen(user_id, post_url) VALUES (?, ?)",
                   (str(user_id), post_url))
        db.execute("""DELETE FROM meme_seen WHERE user_id=? AND post_url NOT IN
            (SELECT post_url FROM meme_seen WHERE user_id=? ORDER BY seen_at DESC LIMIT ?)""",
            (str(user_id), str(user_id), HISTORY_LIMIT))


def add_favorite(user_id: int, meme: dict[str, str]) -> bool:
    with _connect() as db:
        cursor = db.execute("""INSERT OR IGNORE INTO meme_favorites
            (user_id, post_url, image_url, title, subreddit) VALUES (?, ?, ?, ?, ?)""",
            (str(user_id), meme["post_url"], meme["image_url"], meme["title"], meme["subreddit"]))
        return cursor.rowcount > 0


def list_favorites(user_id: int) -> list[dict[str, str]]:
    with _connect() as db:
        rows = db.execute("""SELECT post_url, image_url, title, subreddit
            FROM meme_favorites WHERE user_id=? ORDER BY saved_at DESC""",
            (str(user_id),)).fetchall()
    return [{"post_url": r[0], "image_url": r[1], "title": r[2], "subreddit": r[3]} for r in rows]


def remove_favorite(user_id: int, post_url: str) -> bool:
    with _connect() as db:
        cursor = db.execute("DELETE FROM meme_favorites WHERE user_id=? AND post_url=?",
                            (str(user_id), post_url))
        return cursor.rowcount > 0


class PreferenceSelect(discord.ui.Select):
    def __init__(self, parent: "MemeSettingsView", field: str,
                 choices: list[str], placeholder: str):
        self.parent_view, self.field = parent, field
        selected = set(parent.preferences[field])
        super().__init__(
            placeholder=placeholder, min_values=1, max_values=len(choices),
            options=[discord.SelectOption(label=x, value=x, default=x in selected) for x in choices],
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        self.parent_view.preferences[self.field] = list(self.values)
        await interaction.response.defer()


class MemeSettingsView(discord.ui.View):
    def __init__(self, guild_id: int, owner_id: int):
        super().__init__(timeout=240)
        self.guild_id, self.owner_id = guild_id, owner_id
        self.preferences = load_preferences(guild_id)
        self.add_item(PreferenceSelect(self, "categories", CATEGORIES, "Choose meme topics"))
        self.add_item(PreferenceSelect(self, "regions", REGIONS, "Choose regions / communities"))
        self.add_item(PreferenceSelect(self, "languages", LANGUAGES, "Choose languages"))
        self.add_item(PreferenceSelect(self, "filters", FILTERS, "Choose content filters"))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "Only the person who opened these settings can change them.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Save preferences", style=discord.ButtonStyle.success, emoji="💾")
    async def save_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        save_preferences(self.guild_id, self.preferences)
        self.stop()
        await interaction.response.edit_message(
            content="✅ Meme preferences saved for this server. Use /meme to try the feed.",
            embed=None, view=None)


def _meme_embed(meme: dict[str, str], prefs: dict[str, list[str]]) -> discord.Embed:
    embed = discord.Embed(
        title=meme["title"][:256],
        url=meme["post_url"],
        description=f"🌍 r/{meme['subreddit']} • Matched your server's selected sources",
        color=discord.Color.green(),
    )
    embed.set_image(url=meme["image_url"])
    embed.set_footer(text="Reddit source • Use /meme-settings to customise")
    return embed


async def fetch_meme(prefs: dict[str, list[str]], user_id: int) -> dict[str, str] | None:
    sources = _candidate_sources(prefs)
    if not sources:
        return None
    timeout = aiohttp.ClientTimeout(total=12)
    async with aiohttp.ClientSession(timeout=timeout, headers={"User-Agent": "Desicord/1.0"}) as session:
        attempts = min(FETCH_ATTEMPTS, max(len(sources), 1))
        tried: set[str] = set()
        for _ in range(attempts):
            available = [source for source in sources if source not in tried]
            if not available:
                break
            subreddit = random.choice(available)
            tried.add(subreddit)
            try:
                async with session.get(f"https://meme-api.com/gimme/{subreddit}") as response:
                    if response.status != 200:
                        continue
                    data: dict[str, Any] = await response.json(content_type=None)
            except (aiohttp.ClientError, TimeoutError, ValueError):
                log.info("Meme source r/%s unavailable.", subreddit)
                continue

            if "Block NSFW" in prefs["filters"] and (
                data.get("nsfw") or data.get("over_18") or data.get("adult")
            ):
                continue
            if "Block spoilers" in prefs["filters"] and data.get("spoiler"):
                continue
            image_url = str(data.get("url") or "")
            post_url = str(data.get("postLink") or "")
            path = image_url.split("?", 1)[0].lower()
            if (not image_url.startswith("https://")
                    or not path.endswith((".jpg", ".jpeg", ".png", ".gif", ".webp"))
                    or not post_url.startswith("https://")):
                continue
            if _was_seen(user_id, post_url):
                continue
            source = str(data.get("subreddit") or subreddit)
            meme = {
                "title": str(data.get("title") or "A meme for your server"),
                "image_url": image_url,
                "post_url": post_url,
                "subreddit": source,
            }
            return meme
    return None


class MemeFeedView(discord.ui.View):
    def __init__(self, guild_id: int, user_id: int, prefs: dict[str, list[str]],
                 meme: dict[str, str]):
        super().__init__(timeout=900)
        self.guild_id, self.user_id = guild_id, user_id
        self.preferences, self.meme = prefs, meme
        self.add_item(discord.ui.Button(
            label="Open / Download image", style=discord.ButtonStyle.link,
            url=meme["image_url"], emoji="⬇️"))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "This meme's controls belong to the person who requested it.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Add to Favorites", style=discord.ButtonStyle.primary, emoji="⭐")
    async def favorite_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        added = add_favorite(self.user_id, self.meme)
        await interaction.response.send_message(
            "⭐ Added to your personal favorites." if added else "This meme is already in your favorites.",
            ephemeral=True)

    @discord.ui.button(label="Next Meme", style=discord.ButtonStyle.success, emoji="➡️")
    async def next_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(thinking=True)
        next_meme = await fetch_meme(self.preferences, self.user_id)
        if next_meme is None:
            await interaction.followup.send(
                "I couldn't find another unseen meme matching these settings right now. Try again later or broaden your selections.",
                ephemeral=True)
            return
        record_seen(self.user_id, next_meme["post_url"])
        self.meme = next_meme
        self.clear_items()
        self.add_item(discord.ui.Button(
            label="Open / Download image", style=discord.ButtonStyle.link,
            url=next_meme["image_url"], emoji="⬇️"))
        self.add_item(self.favorite_button)
        self.add_item(self.next_button)
        await interaction.edit_original_response(
            embed=_meme_embed(next_meme, self.preferences), view=self)


class FavoritesView(discord.ui.View):
    def __init__(self, owner_id: int, favorites: list[dict[str, str]], index: int = 0):
        super().__init__(timeout=300)
        self.owner_id, self.favorites, self.index = owner_id, favorites, index
        self._refresh_items()

    def _refresh_items(self) -> None:
        self.clear_items()
        meme = self.favorites[self.index]
        self.add_item(discord.ui.Button(
            label="Open / Download image", style=discord.ButtonStyle.link,
            url=meme["image_url"], emoji="⬇️"))
        self.previous_button.disabled = self.index <= 0
        self.next_button.disabled = self.index >= len(self.favorites) - 1
        self.add_item(self.previous_button)
        self.add_item(self.next_button)
        self.add_item(self.remove_button)

    def current_embed(self) -> discord.Embed:
        meme = self.favorites[self.index]
        embed = discord.Embed(
            title=meme["title"][:256], url=meme["post_url"],
            description=f"⭐ Your favorite • r/{meme['subreddit']}\nMeme {self.index + 1} of {len(self.favorites)}",
            color=discord.Color.gold())
        embed.set_image(url=meme["image_url"])
        return embed

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("These favorites are private to their owner.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Previous", style=discord.ButtonStyle.secondary)
    async def previous_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        self.index = max(0, self.index - 1)
        self._refresh_items()
        await interaction.response.edit_message(embed=self.current_embed(), view=self)

    @discord.ui.button(label="Next", style=discord.ButtonStyle.secondary)
    async def next_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        self.index = min(len(self.favorites) - 1, self.index + 1)
        self._refresh_items()
        await interaction.response.edit_message(embed=self.current_embed(), view=self)

    @discord.ui.button(label="Remove Favorite", style=discord.ButtonStyle.danger, emoji="🗑️")
    async def remove_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        meme = self.favorites[self.index]
        remove_favorite(self.owner_id, meme["post_url"])
        self.favorites.pop(self.index)
        if not self.favorites:
            self.stop()
            await interaction.response.edit_message(
                content="Your favorites list is now empty.", embed=None, view=None)
            return
        self.index = min(self.index, len(self.favorites) - 1)
        self._refresh_items()
        await interaction.response.edit_message(embed=self.current_embed(), view=self)


def build_meme_embed(meme: dict[str, str], prefs: dict[str, list[str]]) -> discord.Embed:
    return _meme_embed(meme, prefs)
