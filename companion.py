"""Desicord AI Companion: opt-in, channel-scoped, rate-limited AI features."""
from __future__ import annotations

import logging
import random
import time

import discord
from discord import app_commands
from discord.ext import commands, tasks

from companion_ai import generate_text
from companion_storage import consume_limit, get_settings, update_settings

log = logging.getLogger("desicord.companion")

FALLBACK_JOKES = [
    "Pakistani Wi-Fi ka mood bhi rishtedaar jaisa hota hai: kabhi full signals, kabhi bilkul ghaib. 😭",
    "Ammi ne kaha phone side par rakho. Main ne phone doosri side par rakh diya. Problem solved. 😂",
    "Pakistan mein 'bas 2 minute' aur 'kal se gym' dono timeless promises hain. 💀",
    "Chai ke baghair meeting start karna? Yaar, itni bhi emergency nahi. ☕",
    "Mera budget aur month ke din: dono ka aapas mein koi coordination nahi. 😅",
]
FALLBACK_TOPICS = [
    "Agar Pakistan ka har shehar ek food hota, tumhara shehar kya hota aur kyun?",
    "Which Pakistani childhood snack deserves a comeback?",
    "What's one app or website you wish everyone in Pakistan knew about?",
    "Chai, doodh patti, or green tea — defend your choice. ☕",
    "What is the funniest harmless excuse you have heard for being late?",
]
NOTICE = (
    "🤖 **Desicord AI Companion notice:** This channel is enabled for an AI feature. "
    "When active, Desicord may read a short excerpt of recent messages here and send that "
    "excerpt to Google's Gemini API to generate a reply. Please do not post passwords, "
    "private information, or sensitive personal details here. The Companion is optional "
    "and server admins can pause or disable it at any time."
)


def _is_admin(interaction: discord.Interaction) -> bool:
    return bool(interaction.guild and interaction.user.guild_permissions.manage_guild)


def _approved(settings: dict, channel_id: int) -> bool:
    return channel_id in settings["channel_ids"]


async def _message_context(message: discord.Message, limit: int = 9) -> str:
    lines: list[str] = []
    try:
        async for item in message.channel.history(limit=limit, before=message, oldest_first=True):
            content = discord.utils.escape_mentions(item.clean_content.strip())
            if content:
                lines.append(f"{item.author.display_name}: {content[:500]}")
    except (discord.Forbidden, discord.HTTPException):
        log.info("Could not read recent history in channel %s.", message.channel.id)
    current = discord.utils.escape_mentions(message.clean_content.strip())
    if current:
        lines.append(f"{message.author.display_name}: {current[:700]}")
    return "\n".join(lines[-10:])


class Companion(commands.GroupCog, group_name="companion", group_description="Configure and chat with Desicord's AI Companion."):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.channel_cooldowns: dict[int, float] = {}
        self.guild_cooldowns: dict[int, float] = {}

    async def cog_load(self) -> None:
        self.question_scheduler.start()

    async def cog_unload(self) -> None:
        self.question_scheduler.cancel()

    async def _admin_only(self, interaction: discord.Interaction) -> bool:
        if not _is_admin(interaction):
            await interaction.response.send_message(
                "Only a server member with **Manage Server** permission can change Companion settings.",
                ephemeral=True,
            )
            return False
        return True

    @app_commands.command(name="channel_add", description="Allow the AI Companion to operate in a text channel.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def channel_add(self, interaction: discord.Interaction, channel: discord.TextChannel) -> None:
        if not await self._admin_only(interaction):
            return
        settings = get_settings(interaction.guild_id)
        if channel.id in settings["channel_ids"]:
            await interaction.response.send_message(f"{channel.mention} is already approved.", ephemeral=True)
            return
        settings["channel_ids"].append(channel.id)
        update_settings(interaction.guild_id, channel_ids=settings["channel_ids"])
        try:
            await channel.send(NOTICE, allowed_mentions=discord.AllowedMentions.none())
            note = f"Added {channel.mention}. A transparency notice was posted there."
        except (discord.Forbidden, discord.HTTPException):
            note = f"Added {channel.mention}, but I could not post the notice. Please post this notice manually before enabling: {NOTICE}"
        await interaction.response.send_message(note, ephemeral=True)

    @app_commands.command(name="channel_remove", description="Remove a text channel from the AI Companion allowlist.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def channel_remove(self, interaction: discord.Interaction, channel: discord.TextChannel) -> None:
        if not await self._admin_only(interaction):
            return
        settings = get_settings(interaction.guild_id)
        if channel.id not in settings["channel_ids"]:
            await interaction.response.send_message(f"{channel.mention} is not currently approved.", ephemeral=True)
            return
        channels = [value for value in settings["channel_ids"] if value != channel.id]
        update_settings(interaction.guild_id, channel_ids=channels)
        await interaction.response.send_message(f"Removed {channel.mention}. Desicord will no longer read or post in that channel.", ephemeral=True)

    @app_commands.command(name="channels", description="Show channels approved for the AI Companion.")
    @app_commands.guild_only()
    async def channels(self, interaction: discord.Interaction) -> None:
        settings = get_settings(interaction.guild_id)
        names = [f"<#{channel_id}>" for channel_id in settings["channel_ids"]]
        await interaction.response.send_message(
            "**Approved Companion channels:**\n" + ("\n".join(names) if names else "None yet. An admin can use /companion channel_add."),
            ephemeral=True,
        )

    @app_commands.command(name="enable", description="Enable the AI Companion in approved channels.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def enable(self, interaction: discord.Interaction) -> None:
        if not await self._admin_only(interaction):
            return
        settings = get_settings(interaction.guild_id)
        if not settings["channel_ids"]:
            await interaction.response.send_message("First approve at least one channel with /companion channel_add.", ephemeral=True)
            return
        update_settings(interaction.guild_id, enabled=True, paused=False)
        posted = 0
        for channel_id in settings["channel_ids"]:
            channel = interaction.guild.get_channel(channel_id)
            if isinstance(channel, discord.TextChannel):
                try:
                    await channel.send(NOTICE, allowed_mentions=discord.AllowedMentions.none())
                    posted += 1
                except (discord.Forbidden, discord.HTTPException):
                    pass
        await interaction.response.send_message(
            f"✅ Companion enabled in {len(settings['channel_ids'])} approved channel(s). "
            f"Posted {posted} transparency notice(s). Use /companion pause to pause it anytime.",
            ephemeral=True,
        )

    @app_commands.command(name="disable", description="Turn off the AI Companion for this server.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def disable(self, interaction: discord.Interaction) -> None:
        if not await self._admin_only(interaction):
            return
        update_settings(interaction.guild_id, enabled=False, paused=False)
        await interaction.response.send_message("🛑 Companion disabled for this server. Your channel allowlist is saved.", ephemeral=True)

    @app_commands.command(name="pause", description="Temporarily pause all Companion activity.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def pause(self, interaction: discord.Interaction) -> None:
        if not await self._admin_only(interaction):
            return
        update_settings(interaction.guild_id, paused=True)
        await interaction.response.send_message("⏸️ Companion paused. It will not read for replies or post questions until resumed.", ephemeral=True)

    @app_commands.command(name="resume", description="Resume a previously paused Companion.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def resume(self, interaction: discord.Interaction) -> None:
        if not await self._admin_only(interaction):
            return
        settings = get_settings(interaction.guild_id)
        if not settings["enabled"]:
            await interaction.response.send_message("Companion is disabled. Use /companion enable first.", ephemeral=True)
            return
        update_settings(interaction.guild_id, paused=False)
        await interaction.response.send_message("▶️ Companion resumed.", ephemeral=True)

    @app_commands.command(name="interval", description="Set how often the Companion posts a discussion question (20–360 minutes).")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def interval(self, interaction: discord.Interaction, minutes: app_commands.Range[int, 20, 360]) -> None:
        if not await self._admin_only(interaction):
            return
        update_settings(interaction.guild_id, interval_minutes=minutes)
        await interaction.response.send_message(f"Discussion question interval set to **{minutes} minutes**.", ephemeral=True)

    @app_commands.command(name="status", description="View this server's AI Companion settings.")
    @app_commands.guild_only()
    async def status(self, interaction: discord.Interaction) -> None:
        settings = get_settings(interaction.guild_id)
        state = "Disabled"
        if settings["enabled"]:
            state = "Paused" if settings["paused"] else "Enabled"
        await interaction.response.send_message(
            f"**Desicord AI Companion**\n"
            f"Status: **{state}**\n"
            f"Approved channels: **{len(settings['channel_ids'])}**\n"
            f"Discussion question interval: **{settings['interval_minutes']} minutes**\n"
            f"AI model: **Gemini** (configured by the bot owner)\n"
            f"Direct AI replies: up to 10 per server/hour; ambient replies: up to 5 per server/hour; "
            f"scheduled questions: up to 3 per server/day.",
            ephemeral=True,
        )

    @app_commands.command(name="privacy", description="Explain what the AI Companion reads and sends to Gemini.")
    @app_commands.guild_only()
    async def privacy(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            "🔎 **AI Companion privacy**\n"
            "• It operates only in channels explicitly approved by a server admin.\n"
            "• For a reply, it sends at most 10 recent short messages as context to Google's Gemini API.\n"
            "• It does not read DMs or unapproved channels, and it does not intentionally save chat transcripts.\n"
            "• Google states that content on the Gemini API free tier may be used to improve its products. "
            "Do not enable this in channels where members share confidential or sensitive information.\n"
            "• Admins can use /companion pause or /companion disable at any time.",
            ephemeral=True,
        )

    @app_commands.command(name="ask", description="Ask Desicord's AI Companion a question in an approved channel.")
    @app_commands.guild_only()
    async def ask(self, interaction: discord.Interaction, question: app_commands.Range[str, 1, 1000]) -> None:
        settings = get_settings(interaction.guild_id)
        if not settings["enabled"] or settings["paused"] or not _approved(settings, interaction.channel_id):
            await interaction.response.send_message("The Companion is not active in this channel. Ask a server admin to configure it first.", ephemeral=True)
            return
        if not consume_limit(interaction.guild_id, "direct", 10, 3600):
            await interaction.response.send_message("Desicord's AI reply limit for this server has been reached for now. Try again later. 😅", ephemeral=True)
            return
        await interaction.response.defer(thinking=True)
        prompt = f"Mode: direct reply. Server: {interaction.guild.name}.\nQuestion from {interaction.user.display_name}: {question}"
        answer = await generate_text(prompt, mode="chat")
        if not answer:
            answer = random.choice(FALLBACK_JOKES)
        await interaction.followup.send(answer[:1900], allowed_mentions=discord.AllowedMentions.none())

    @tasks.loop(seconds=60)
    async def question_scheduler(self) -> None:
        if not self.bot.is_ready():
            return
        now = time.time()
        for guild in self.bot.guilds:
            settings = get_settings(guild.id)
            if not settings["enabled"] or settings["paused"] or not settings["channel_ids"]:
                continue
            if now - settings["last_question_at"] < settings["interval_minutes"] * 60:
                continue
            if not consume_limit(guild.id, "question", 3, 86400):
                continue
            available = [
                guild.get_channel(channel_id)
                for channel_id in settings["channel_ids"]
            ]
            channels = [channel for channel in available if isinstance(channel, discord.TextChannel)]
            if not channels:
                continue
            channel = random.choice(channels)
            prompt = f"Create a fresh discussion starter for the server named {guild.name!r}. Avoid repeating generic questions."
            question = await generate_text(prompt, mode="topic")
            if not question:
                question = random.choice(FALLBACK_TOPICS)
            try:
                await channel.send(f"💬 **Desicord community question**\n{question[:900]}", allowed_mentions=discord.AllowedMentions.none())
                update_settings(guild.id, last_question_at=now)
            except (discord.Forbidden, discord.HTTPException):
                log.info("Could not post a scheduled question in guild %s.", guild.id)

    @question_scheduler.before_loop
    async def before_question_scheduler(self) -> None:
        await self.bot.wait_until_ready()

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if not message.guild or message.author.bot or not isinstance(message.channel, discord.TextChannel):
            return
        settings = get_settings(message.guild.id)
        if not settings["enabled"] or settings["paused"] or not _approved(settings, message.channel.id):
            return
        if not self.bot.user:
            return

        mentioned = self.bot.user in message.mentions
        replied_to_bot = bool(
            message.reference
            and isinstance(message.reference.resolved, discord.Message)
            and message.reference.resolved.author.id == self.bot.user.id
        )
        direct = mentioned or replied_to_bot

        if direct:
            if not consume_limit(message.guild.id, "direct", 10, 3600):
                await message.reply("Yaar, Desicord's AI limit is resting for this hour. Try again later. ☕", mention_author=False)
                return
            context = await _message_context(message)
            prompt = f"Mode: direct reply. Server: {message.guild.name}.\nRecent approved-channel conversation:\n{context}\nReply to the latest message."
            async with message.channel.typing():
                answer = await generate_text(prompt, mode="chat")
            if not answer:
                answer = random.choice(FALLBACK_JOKES)
            await message.reply(answer[:1900], mention_author=False, allowed_mentions=discord.AllowedMentions.none())
            return

        # Ambient participation is deliberately rare and cooldown-limited.
        if random.random() > 0.02:
            return
        now = time.time()
        if now - self.channel_cooldowns.get(message.channel.id, 0) < 600:
            return
        if now - self.guild_cooldowns.get(message.guild.id, 0) < 300:
            return
        if not consume_limit(message.guild.id, "ambient", 5, 3600):
            return
        self.channel_cooldowns[message.channel.id] = now
        self.guild_cooldowns[message.guild.id] = now
        context = await _message_context(message)
        prompt = f"Mode: ambient participation. Server: {message.guild.name}.\nRecent approved-channel conversation:\n{context}\nJoin only if you have a genuinely relevant or funny contribution. Otherwise output [SKIP]."
        async with message.channel.typing():
            answer = await generate_text(prompt, mode="ambient")
        if not answer or answer.strip().upper() == "[SKIP]":
            return
        await message.channel.send(answer[:1500], allowed_mentions=discord.AllowedMentions.none())
