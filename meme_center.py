"""Desicord Meme Center: per-server meme preferences and source selection."""
from __future__ import annotations
import json, logging, os, random, sqlite3
from pathlib import Path
from typing import Any
import aiohttp
import discord

log = logging.getLogger("desicord.memes")
DB_PATH = Path(os.getenv("DESICORD_DB_PATH", "desicord.db"))

CATEGORY_SOURCES = {
    "Technology": ["ProgrammerHumor", "techsupportgore"],
    "Gaming": ["gamingmemes", "PewdiepieSubmissions"],
    "Programming": ["ProgrammerHumor"],
    "Anime": ["animemes", "goodanimemes"],
    "School & study": ["SchoolMemes", "2meirl4meirl"],
    "Relationships": ["me_irl", "wholesomememes"],
    "Sports": ["sportsmemes"],
    "Politics": ["PoliticalHumor", "PoliticalCompassMemes"],
    "Dark humour": ["darkmemes"],
    "Everyday life": ["me_irl", "memes"],
    "Dank memes": ["dankmemes", "memes"],
    "Wholesome": ["wholesomememes"],
    "Nostalgia & Archive": ["AdviceAnimals", "MemeTemplatesOfficial", "classicmemes", "nostalgia"],
    "Pakistani": ["chutyapa", "PakMemeistan"],
    "Indian": ["IndianDankMemes", "dankinindia"],
    "Bangladeshi": ["BangladeshMemes"],
    "Filipino": ["Philippines_memes"],
    "Western": ["memes", "dankmemes"],
    "Russian": ["RussianMemes"],
    "Global": ["memes", "me_irl"],
}
REGION_SOURCES = {
    "Pakistan": ["chutyapa", "PakMemeistan"],
    "India": ["IndianDankMemes", "dankinindia"],
    "Bangladesh": ["BangladeshMemes"],
    "Philippines": ["Philippines_memes"],
    "Western": ["memes", "dankmemes", "AdviceAnimals"],
    "Russia": ["RussianMemes"],
    "Global": ["memes", "me_irl"],
}
CATEGORIES = list(CATEGORY_SOURCES)
REGIONS = list(REGION_SOURCES)
LANGUAGES = ["English", "Urdu", "Roman Urdu", "Hindi", "Bengali", "Filipino", "Russian"]
DEFAULTS = {"categories": ["Pakistani"], "regions": ["Pakistan"], "languages": ["English", "Urdu", "Roman Urdu"]}

def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.execute("""CREATE TABLE IF NOT EXISTS guild_meme_preferences (
        guild_id TEXT PRIMARY KEY, categories TEXT NOT NULL,
        regions TEXT NOT NULL, languages TEXT NOT NULL)""")
    return db

def load_preferences(guild_id: int):
    with _connect() as db:
        row = db.execute("SELECT categories, regions, languages FROM guild_meme_preferences WHERE guild_id=?", (str(guild_id),)).fetchone()
    if not row:
        return {k: list(v) for k, v in DEFAULTS.items()}
    try:
        return {"categories": json.loads(row[0]), "regions": json.loads(row[1]), "languages": json.loads(row[2])}
    except (TypeError, ValueError):
        return {k: list(v) for k, v in DEFAULTS.items()}

def save_preferences(guild_id: int, prefs):
    categories = [x for x in prefs["categories"] if x in CATEGORIES] or ["Pakistani"]
    regions = [x for x in prefs["regions"] if x in REGIONS] or ["Pakistan"]
    languages = [x for x in prefs["languages"] if x in LANGUAGES] or ["English", "Urdu", "Roman Urdu"]
    with _connect() as db:
        db.execute("""INSERT INTO guild_meme_preferences VALUES (?, ?, ?, ?)
            ON CONFLICT(guild_id) DO UPDATE SET categories=excluded.categories,
            regions=excluded.regions, languages=excluded.languages""",
            (str(guild_id), json.dumps(categories), json.dumps(regions), json.dumps(languages)))

class PreferenceSelect(discord.ui.Select):
    def __init__(self, parent, field, choices, placeholder):
        self.parent_view, self.field = parent, field
        selected = set(parent.preferences[field])
        super().__init__(placeholder=placeholder, min_values=1, max_values=len(choices),
            options=[discord.SelectOption(label=x, value=x, default=x in selected) for x in choices])
    async def callback(self, interaction: discord.Interaction):
        self.parent_view.preferences[self.field] = list(self.values)
        await interaction.response.defer()

class MemeSettingsView(discord.ui.View):
    def __init__(self, guild_id: int, owner_id: int):
        super().__init__(timeout=180)
        self.guild_id, self.owner_id = guild_id, owner_id
        self.preferences = load_preferences(guild_id)
        self.add_item(PreferenceSelect(self, "categories", CATEGORIES, "Choose meme categories"))
        self.add_item(PreferenceSelect(self, "regions", REGIONS, "Choose countries and cultures"))
        self.add_item(PreferenceSelect(self, "languages", LANGUAGES, "Choose preferred languages"))
    async def interaction_check(self, interaction: discord.Interaction):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("Only the person who opened these settings can change them.", ephemeral=True)
            return False
        return True
    @discord.ui.button(label="Save preferences", style=discord.ButtonStyle.success, emoji="💾")
    async def save_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        save_preferences(self.guild_id, self.preferences)
        self.stop()
        await interaction.response.edit_message(content="✅ Meme preferences saved! Use /meme to try your server's personalised feed.", embed=None, view=None)

def _candidate_sources(prefs):
    candidates = []
    for category in prefs["categories"]:
        candidates.extend(CATEGORY_SOURCES.get(category, []))
    for region in prefs["regions"]:
        candidates.extend(REGION_SOURCES.get(region, []))
    result = list(dict.fromkeys(x.strip() for x in candidates if x.strip()))
    random.shuffle(result)
    return result

async def fetch_meme_embed(prefs):
    timeout = aiohttp.ClientTimeout(total=12)
    async with aiohttp.ClientSession(timeout=timeout, headers={"User-Agent": "Desicord/1.0"}) as session:
        for subreddit in _candidate_sources(prefs):
            try:
                async with session.get(f"https://meme-api.com/gimme/{subreddit}") as response:
                    if response.status != 200:
                        continue
                    data: dict[str, Any] = await response.json(content_type=None)
            except (aiohttp.ClientError, TimeoutError, ValueError):
                log.info("Meme source r/%s unavailable.", subreddit)
                continue
            if data.get("nsfw") or data.get("spoiler") or data.get("over_18"):
                continue
            image_url, post_url = data.get("url", ""), data.get("postLink", "")
            path = image_url.split("?", 1)[0].lower()
            if not image_url.startswith("https://") or not path.endswith((".jpg", ".jpeg", ".png", ".gif", ".webp")) or not post_url.startswith("https://"):
                continue
            source = data.get("subreddit") or subreddit
            embed = discord.Embed(title=(data.get("title") or "A meme for your server")[:256],
                url=post_url, description=f"🌍 r/{source} • Personalised for this server\nPreferred languages: {', '.join(prefs['languages'])}",
                color=discord.Color.green())
            embed.set_image(url=image_url)
            embed.set_footer(text=f"Reddit source • {data.get('ups', 0)} upvotes • Use /meme-settings to customise")
            return embed
    return None
