"""Desicord — Pakistani-flavoured Discord fun bot.

Requires Python 3.10+, discord.py 2.x and a DISCORD_TOKEN environment variable.
"""
from __future__ import annotations

import logging
import os
import random
import re

import aiohttp

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

from meme_center import (MemeSettingsView, MemeFeedView, FavoritesView, fetch_meme, build_meme_embed, record_seen, load_preferences, list_favorites, remove_favorite)
from comedy_bank import pick_chai_joke, pick_friend_roast
from leveling import award_message_xp, get_leaderboard, get_rank, is_enabled, set_enabled
from dashboard_server import start_dashboard
from dashboard_features import setup as setup_dashboard_features, get_settings
from voting import setup as setup_voting
from control_center import setup as setup_control_center
from server_templates import setup as setup_server_templates

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
log = logging.getLogger("desicord")

JOKES = [
    "Teacher: Homework kahan hai?\nStudent: Sir, Google Drive mein tha... Google ne hi delete kar diya! 😂",
    "Ammi: Phone side par rakho aur parhai karo.\nMe: Ammi, phone par hi PDF kholi hui hai.\nAmmi: To phir TikTok wali PDF band karo! 💀",
    "Friend: Bhai gym ja raha hai?\nMe: Haan, fridge tak. Wahan se wapas aana bhi cardio hai. 😭",
    "Abu: Bijli ka bill itna kyun aya?\nMe: Abu, fan bhi ghoomta hai aur meter bhi. Dono apna kaam kar rahe hain. 😂",
    "Pakistani ghar mein 'bas 5 minute' ka matlab hota hai: Allah hi jaane kitna time. ☕",
    "Teacher: Late kyun aaye?\nStudent: Sir, khwab mein school aa gaya tha. Uth kar laga attendance lag chuki hai. 😅",
    "Dost: Tera future bright hai.\nMe: Haan, bas present ka bulb fused hai. 💡",
    "Ammi: Mehmaan aa rahe hain, tameez se rehna.\nMe: Theek hai.\nAmmi: Aur Wi-Fi ka password kisi ko mat dena. 😂",
]

TRIVIA = [
    {"q": "Pakistan ka national animal kaunsa hai?", "a": ["markhor"]},
    {"q": "Pakistan ka national flower kaunsa hai?", "a": ["jasmine", "chambeli", "chameli"]},
    {"q": "Minar-e-Pakistan kis shehar mein hai?", "a": ["lahore"]},
    {"q": "Pakistan ka Independence Day kis date ko hota hai?", "a": ["14 august", "14th august", "14-august"]},
    {"q": "Cricket mein ek over mein kitni legal balls hoti hain?", "a": ["6", "six"]},
    {"q": "Pakistan ka capital city kya hai?", "a": ["islamabad"]},
]

# Games are per-user and per-server so members do not overwrite each other's games.
active_trivia: dict[tuple[int, int], dict[str, object]] = {}
active_guesses: dict[tuple[int, int], int] = {}


class Desicord(commands.Bot):
    async def setup_hook(self) -> None:
        await setup_dashboard_features(self)
        setup_voting(self)
        setup_control_center(self)
        setup_server_templates(self)
        try:
            synced = await self.tree.sync()
            log.info("Synced %s global application commands.", len(synced))
        except discord.HTTPException:
            log.exception("Could not sync application commands. Check bot permissions and connection.")
        # Keep the dashboard API in the bot's existing event loop to minimise hosting use.
        try:
            self.dashboard_runner = await start_dashboard(self)
        except Exception:
            # A dashboard bind/configuration issue must never take the Discord bot offline.
            log.exception("Dashboard server could not start; Discord bot will continue running.")


intents = discord.Intents.default()
# Required for join/leave automation and message-based AutoMod.
# Enable Server Members Intent and Message Content Intent in the Developer Portal.
intents.members = True
intents.message_content = True
bot = Desicord(command_prefix="!", intents=intents)


@bot.event
async def on_ready() -> None:
    if bot.user:
        log.info("Logged in as %s (ID: %s)", bot.user, bot.user.id)


@bot.tree.command(name="help", description="See Desicord's commands.")
async def help_command(interaction: discord.Interaction) -> None:
    embed = discord.Embed(title="Desicord 🇵🇰 — Command Guide",
                          description="A little desi masti for your server!",
                          color=discord.Color.green())
    embed.add_field(name="/desicord", value="Open the interactive community Control Center.", inline=False)
    embed.add_field(name="/server-templates", value="Build categories, channels, roles and permissions from a community template.", inline=False)
    embed.add_field(name="/roadmap", value="View Desicord development progress.", inline=False)
    embed.add_field(name="/changelog", value="View published releases.", inline=False)
    embed.add_field(name="/about", value="View Desicord version and project information.", inline=False)
    embed.add_field(name="/joke", value="Get a Pakistani/desi joke.", inline=False)
    embed.add_field(name="/meme", value="Get a meme matching this server's preferences.", inline=False)
    embed.add_field(name="/meme-settings", value="Admins: customise meme topics, regions, languages and content filters.", inline=False)
    embed.add_field(name="/meme-favorites", value="Browse your personal saved memes.", inline=False)
    embed.add_field(name="/meme-remove-favorite", value="Remove a meme from your favorites using its Reddit post URL.", inline=False)
    embed.add_field(name="/chai", value="Get a fresh cup of chai humour.", inline=False)
    embed.add_field(name="/roast [member]", value="Give someone a friendly, harmless roast.", inline=False)
    embed.add_field(name="/trivia", value="Start a Pakistan/general knowledge question.", inline=False)
    embed.add_field(name="/answer <answer>", value="Answer your active trivia question.", inline=False)
    embed.add_field(name="/guess_start", value="Start a number guessing game (1–10).", inline=False)
    embed.add_field(name="/guess <number>", value="Make a guess.", inline=False)
    embed.add_field(name="/rank [member]", value="View your or another member's level and XP.", inline=False)
    embed.add_field(name="/leaderboard", value="See this server's top 10 members by XP.", inline=False)
    embed.add_field(name="/level-settings <enabled>", value="Admins: enable or disable server leveling.", inline=False)
    embed.add_field(name="/vote", value="Vote for Desicord on Top.gg and earn points.", inline=False)
    embed.add_field(name="/votes", value="View your verified votes and points.", inline=False)
    embed.add_field(name="/vote-rewards", value="Learn about voting rewards.", inline=False)
    embed.add_field(name="/vote-leaderboard", value="See the global Top.gg voter leaderboard.", inline=False)
    embed.add_field(name="/vote-role", value="Admins: configure this server's voter role reward.", inline=False)
    embed.set_footer(text="Keep it friendly. Respect everyone in the server.")
    await interaction.response.send_message(embed=embed)



@bot.tree.command(name="rank", description="View your or another member's level and XP.")
@app_commands.guild_only()
@app_commands.describe(member="The member whose rank you want to view.")
async def rank(interaction: discord.Interaction, member: discord.Member | None = None) -> None:
    target = member or interaction.user
    total_xp, level, progress_xp, needed_xp = get_rank(interaction.guild_id, target.id)
    filled = min(10, int((progress_xp / needed_xp) * 10)) if needed_xp else 10
    progress_bar = "🟩" * filled + "⬛" * (10 - filled)
    embed = discord.Embed(
        title=f"{target.display_name}'s Rank",
        color=discord.Color.green(),
        description=f"**Level {level}**\n{progress_bar}\n**{progress_xp:,} / {needed_xp:,} XP** to the next level",
    )
    embed.add_field(name="Total XP", value=f"{total_xp:,}", inline=True)
    embed.add_field(name="Current Level", value=str(level), inline=True)
    embed.set_thumbnail(url=target.display_avatar.url)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="leaderboard", description="Show this server's top 10 members by XP.")
@app_commands.guild_only()
async def leaderboard(interaction: discord.Interaction) -> None:
    entries = get_leaderboard(interaction.guild_id, limit=10)
    if not entries:
        await interaction.response.send_message("No one has earned XP yet. Start chatting to claim the first spot! 💬")
        return
    lines = []
    for position, (user_id, total_xp) in enumerate(entries, start=1):
        level = int((total_xp / 100) ** 0.5)
        medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(position, f"**{position}.**")
        lines.append(f"{medal} <@{user_id}> — Level **{level}** · {total_xp:,} XP")
    embed = discord.Embed(
        title="🏆 Desicord Server Leaderboard",
        description="\n".join(lines),
        color=discord.Color.gold(),
    )
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="level-settings", description="Enable or disable leveling for this server.")
@app_commands.guild_only()
@app_commands.default_permissions(manage_guild=True)
@app_commands.describe(enabled="Turn the leveling system on or off.")
async def level_settings(interaction: discord.Interaction, enabled: bool) -> None:
    if not interaction.user.guild_permissions.manage_guild:
        await interaction.response.send_message(
            "Only members with Manage Server permission can change leveling settings.",
            ephemeral=True,
        )
        return
    set_enabled(interaction.guild_id, enabled)
    state = "enabled" if enabled else "disabled"
    await interaction.response.send_message(
        f"Desicord leveling is now **{state}** for this server.",
        ephemeral=True,
    )


@bot.listen("on_message")
async def leveling_message_listener(message: discord.Message) -> None:
    if message.guild is None or message.author.bot or message.webhook_id is not None:
        return
    if not is_enabled(message.guild.id):
        return
    result = award_message_xp(message.guild.id, message.author.id)
    if result is None:
        return
    _, previous_level, new_level = result
    if new_level > previous_level:
        settings = get_settings(message.guild.id)["leveling"]
        target = message.channel
        channel_id = settings.get("level_up_channel_id")
        if channel_id:
            configured = message.guild.get_channel(int(channel_id))
            if isinstance(configured, discord.TextChannel):
                target = configured
        template = settings.get("level_up_message", "{user} reached level {level}! 🇵🇰")
        text = (template[:1800].replace("{user}", message.author.mention)
                .replace("{level}", str(new_level))
                .replace("{server}", discord.utils.escape_markdown(message.guild.name)))
        try:
            await target.send(text)
        except (discord.Forbidden, discord.HTTPException):
            log.info("Could not send a level-up message in channel %s.", target.id)

@bot.tree.command(name="joke", description="Get a Pakistani-style desi joke.")
async def joke(interaction: discord.Interaction) -> None:
    await interaction.response.send_message(random.choice(JOKES))


@bot.tree.command(name="meme", description="Get a fresh meme matching this server's settings.")
@app_commands.guild_only()
async def meme(interaction: discord.Interaction) -> None:
    if interaction.guild_id is None:
        await interaction.response.send_message("Use /meme inside a server, yaar! 🇵🇰", ephemeral=True)
        return
    await interaction.response.defer(thinking=True)
    try:
        prefs = load_preferences(interaction.guild_id)
        item = await fetch_meme(prefs, interaction.user.id)
        if item is None:
            await interaction.followup.send(
                "I couldn't find an unseen meme matching all your selected topics, regions and languages. "
                "Try broadening /meme-settings. Some public sources may also be temporarily unavailable.")
            return
        record_seen(interaction.user.id, item["post_url"])
        view = MemeFeedView(interaction.guild_id, interaction.user.id, prefs, item)
        await interaction.followup.send(embed=build_meme_embed(item, prefs), view=view)
    except Exception:
        log.exception("Unexpected error while fetching a meme.")
        await interaction.followup.send("The meme service is taking a chai break. Please try again. ☕")


@bot.tree.command(name="meme-settings", description="Configure this server's meme topics, regions, languages and filters.")
@app_commands.guild_only()
@app_commands.default_permissions(manage_guild=True)
async def meme_settings(interaction: discord.Interaction) -> None:
    if not interaction.user.guild_permissions.manage_guild:
        await interaction.response.send_message("Only server admins with Manage Server permission can change meme preferences.", ephemeral=True)
        return
    view = MemeSettingsView(interaction.guild_id, interaction.user.id)
    embed = discord.Embed(
        title="Desicord Meme Settings",
        description=(
            "Choose meme topics, regions and languages. These preferences apply to the whole server. "
            "The English-Speaking Community option combines USA, UK & Ireland and Europe.\n\n"
            "Filters include blocking NSFW posts and spoilers, and optionally allowing dark humor. "
            "Nostalgia & Archive contains classic and older meme sources."
        ),
        color=discord.Color.green())
    embed.set_footer(text="Sources are community-provided. Language matching is source-based and cannot guarantee the text inside every image.")
    await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


@bot.tree.command(name="meme-favorites", description="Browse your personal favorite memes.")
async def meme_favorites(interaction: discord.Interaction) -> None:
    favorites = list_favorites(interaction.user.id)
    if not favorites:
        await interaction.response.send_message(
            "You haven't saved any favorite memes yet. Use the ⭐ Add to Favorites button under /meme.",
            ephemeral=True)
        return
    view = FavoritesView(interaction.user.id, favorites)
    await interaction.response.send_message(embed=view.current_embed(), view=view, ephemeral=True)


@bot.tree.command(name="meme-remove-favorite", description="Remove a meme from your favorites using its Reddit post URL.")
@app_commands.describe(post_url="The Reddit post URL of the meme to remove.")
async def meme_remove_favorite(interaction: discord.Interaction, post_url: str) -> None:
    if not post_url.startswith(("https://www.reddit.com/", "https://reddit.com/", "https://redd.it/")):
        await interaction.response.send_message("Please provide the original Reddit post URL.", ephemeral=True)
        return
    removed = remove_favorite(interaction.user.id, post_url)
    await interaction.response.send_message(
        "Removed that meme from your favorites." if removed else "That meme wasn't in your favorites.",
        ephemeral=True)


@bot.tree.command(name="chai", description="Serve a cup of Pakistani chai humour.")
async def chai(interaction: discord.Interaction) -> None:
    await interaction.response.send_message(pick_chai_joke())


@bot.tree.command(name="roast", description="Give a member a friendly, light-hearted roast.")
@app_commands.describe(member="Who should receive the friendly roast? Leave blank for yourself.")
async def roast(interaction: discord.Interaction, member: discord.Member | None = None) -> None:
    target = member or interaction.user
    await interaction.response.send_message(
        f"🔥 **{discord.utils.escape_markdown(target.display_name)}**, {pick_friend_roast()}"
    )


@bot.tree.command(name="trivia", description="Start a Pakistani/general knowledge trivia question.")
async def trivia(interaction: discord.Interaction) -> None:
    if interaction.guild_id is None:
        await interaction.response.send_message("Trivia games work inside a server, yaar! 🇵🇰", ephemeral=True)
        return
    key = (interaction.guild_id, interaction.user.id)
    question = random.choice(TRIVIA)
    active_trivia[key] = question
    await interaction.response.send_message(
        f"🧠 **Desicord Trivia**\n{question['q']}\n\nUse /answer to submit your answer!"
    )


@bot.tree.command(name="answer", description="Submit your answer to your active trivia question.")
@app_commands.describe(answer="Your answer")
async def answer(interaction: discord.Interaction, answer: str) -> None:
    if interaction.guild_id is None:
        await interaction.response.send_message("Use this game inside a server, yaar!", ephemeral=True)
        return
    key = (interaction.guild_id, interaction.user.id)
    question = active_trivia.get(key)
    if question is None:
        await interaction.response.send_message("Pehle /trivia se question start karo! 😄", ephemeral=True)
        return
    accepted = question["a"]
    normalised = re.sub(r"\s+", " ", answer.strip().casefold())
    if normalised in accepted:
        del active_trivia[key]
        await interaction.response.send_message(
            f"🎉 **Bilkul sahi!** The answer was **{accepted[0].title()}**. Shabash!"
        )
    else:
        await interaction.response.send_message("Not quite, yaar! Ek aur try karo. 😄", ephemeral=True)


@bot.tree.command(name="guess_start", description="Start a number guessing game from 1 to 10.")
async def guess_start(interaction: discord.Interaction) -> None:
    if interaction.guild_id is None:
        await interaction.response.send_message("Use this game inside a server, yaar!", ephemeral=True)
        return
    key = (interaction.guild_id, interaction.user.id)
    active_guesses[key] = random.randint(1, 10)
    await interaction.response.send_message(
        "🎲 Main ne 1 se 10 ke darmiyan number soch liya hai. /guess se try karo!"
    )


@bot.tree.command(name="guess", description="Guess the number in your active game (1–10).")
@app_commands.describe(number="Enter a whole number from 1 to 10")
async def guess(interaction: discord.Interaction, number: app_commands.Range[int, 1, 10]) -> None:
    if interaction.guild_id is None:
        await interaction.response.send_message("Use this game inside a server, yaar!", ephemeral=True)
        return
    key = (interaction.guild_id, interaction.user.id)
    answer_number = active_guesses.get(key)
    if answer_number is None:
        await interaction.response.send_message("Pehle /guess_start se game shuru karo! 🎲", ephemeral=True)
        return
    if number == answer_number:
        del active_guesses[key]
        await interaction.response.send_message(f"🎉 Wah ji wah! **{number}** bilkul sahi hai. You won!")
    elif number < answer_number:
        await interaction.response.send_message("Thora bara number try karo! ⬆️", ephemeral=True)
    else:
        await interaction.response.send_message("Thora chhota number try karo! ⬇️", ephemeral=True)


def main() -> None:
    token = os.getenv("DISCORD_TOKEN")
    if not token or token == "your_bot_token_here":
        raise SystemExit("DISCORD_TOKEN is missing. Copy .env.example to .env and add your bot token.")
    bot.run(token)


if __name__ == "__main__":
    main()
