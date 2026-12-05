"""Desicord AI Companion: opt-in, context-aware, low-noise server participation."""
from __future__ import annotations

import logging
import random
import time

import discord
from discord import app_commands
from discord.ext import commands

from companion_ai import generate_text
from companion_storage import consume_limit, get_settings, update_settings

log = logging.getLogger("desicord.companion")
NOTICE = (
    "🤖 **Desicord AI Companion is enabled in this channel.** Desicord may read a limited "
    "excerpt of recent messages in this approved channel and send that excerpt to Google's "
    "Gemini API to produce a response. It is an AI, not a human. Please do not share passwords, "
    "private or sensitive information here. An admin can pause or disable the feature at any time."
)
PERSONALITIES = {
    "friendly": "Friendly Masti",
    "roast": "Desi Roast",
    "rage": "Full Rage Roast",
}
LANGUAGES = ["Roman Urdu", "Urdu", "English", "Hindi"]


def _is_admin(interaction: discord.Interaction) -> bool:
    return bool(interaction.guild and interaction.user.guild_permissions.manage_guild)


async def _context(message: discord.Message, limit: int = 12) -> str:
    lines: list[str] = []
    try:
        async for item in message.channel.history(limit=limit, before=message, oldest_first=True):
            text = discord.utils.escape_mentions(item.clean_content.strip())
            if text:
                lines.append(f"{item.author.display_name[:60]}: {text[:450]}")
    except (discord.Forbidden, discord.HTTPException):
        log.info("Message history unavailable in channel %s.", message.channel.id)
    current = discord.utils.escape_mentions(message.clean_content.strip())
    if current:
        lines.append(f"{message.author.display_name[:60]}: {current[:700]}")
    return "\n".join(lines[-13:])


class _ChannelPicker(discord.ui.ChannelSelect):
    def __init__(self, parent: "CompanionSetupView"):
        self.parent_view = parent
        super().__init__(placeholder="Select Companion text channels (up to 25)",
            channel_types=[discord.ChannelType.text], min_values=1, max_values=25)

    async def callback(self, interaction: discord.Interaction) -> None:
        self.parent_view.channel_ids = [channel.id for channel in self.values]
        await interaction.response.defer()


class _PersonalityPicker(discord.ui.Select):
    def __init__(self, parent: "CompanionSetupView", current: str):
        self.parent_view = parent
        options = [
            discord.SelectOption(label=label, value=value, default=value == current)
            for value, label in PERSONALITIES.items()
        ]
        super().__init__(placeholder="Choose Companion personality", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction) -> None:
        self.parent_view.personality = self.values[0]
        await interaction.response.defer()


class _IntervalPicker(discord.ui.Select):
    def __init__(self, parent: "CompanionSetupView", current: int):
        self.parent_view = parent
        choices = [(12, "12 minutes"), (30, "30 minutes"), (60, "1 hour"),
                   (120, "2 hours"), (240, "4 hours"), (360, "6 hours")]
        options = [discord.SelectOption(label=label, value=str(value), default=value == current)
                   for value, label in choices]
        super().__init__(placeholder="Set minimum autonomous activity interval",
            min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction) -> None:
        self.parent_view.interval = int(self.values[0])
        await interaction.response.defer()


class CompanionSetupView(discord.ui.View):
    def __init__(self, guild_id: int, owner_id: int):
        super().__init__(timeout=240)
        self.guild_id, self.owner_id = guild_id, owner_id
        settings = get_settings(guild_id)
        self.channel_ids = list(settings["channel_ids"])
        self.personality = settings["personality"]
        self.interval = settings["interval_minutes"]
        self.add_item(_ChannelPicker(self))
        self.add_item(_PersonalityPicker(self, self.personality))
        self.add_item(_IntervalPicker(self, self.interval))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id or not _is_admin(interaction):
            await interaction.response.send_message("Only the admin who opened this setup can change it.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Save and enable", style=discord.ButtonStyle.success, emoji="✅")
    async def save(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if not self.channel_ids:
            await interaction.response.send_message("Select at least one text channel first.", ephemeral=True)
            return
        update_settings(self.guild_id, channel_ids=self.channel_ids,
                        personality=self.personality, interval_minutes=self.interval,
                        enabled=True, paused=False)
        self.stop()
        mentions = ", ".join(f"<#{channel_id}>" for channel_id in self.channel_ids)
        await interaction.response.edit_message(
            content=f"✅ **Companion configured and enabled.**\nChannels: {mentions}\n"
                    f"Personality: **{PERSONALITIES[self.personality]}**\n"
                    f"Autonomous activity eligibility: **after {self.interval} minutes**. "
                    "This is not a posting schedule; Desicord will speak only when it has a good reason.",
            embed=None, view=None)


class Companion(commands.GroupCog, group_name="companion",
                 group_description="Configure Desicord's AI Companion."):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._channel_last_spoke: dict[int, float] = {}
        self._guild_last_spoke: dict[int, float] = {}

    async def _admin_only(self, interaction: discord.Interaction) -> bool:
        if not _is_admin(interaction):
            await interaction.response.send_message(
                "Only a server member with **Manage Server** permission can change Companion settings.",
                ephemeral=True)
            return False
        return True

    @app_commands.command(name="setup", description="Open the complete AI Companion setup.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def setup(self, interaction: discord.Interaction) -> None:
        if not await self._admin_only(interaction):
            return
        view = CompanionSetupView(interaction.guild_id, interaction.user.id)
        embed = discord.Embed(
            title="🇵🇰 Desicord AI Companion Setup",
            description="Select multiple text channels, choose a personality and set the minimum interval before autonomous participation. "
                        "The interval is an eligibility window, **not** an automatic posting timer.",
            color=discord.Color.green())
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @app_commands.command(name="enable", description="Enable the Companion using saved settings.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def enable(self, interaction: discord.Interaction) -> None:
        if not await self._admin_only(interaction):
            return
        settings = get_settings(interaction.guild_id)
        if not settings["channel_ids"]:
            await interaction.response.send_message("Run /companion setup and select channels first.", ephemeral=True)
            return
        update_settings(interaction.guild_id, enabled=True, paused=False)
        await interaction.response.send_message("✅ Desicord AI Companion enabled in the saved channels.", ephemeral=True)

    @app_commands.command(name="disable", description="Disable the Companion for this server.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def disable(self, interaction: discord.Interaction) -> None:
        if not await self._admin_only(interaction):
            return
        update_settings(interaction.guild_id, enabled=False, paused=False)
        await interaction.response.send_message("🛑 Companion disabled. Your settings are saved.", ephemeral=True)

    @app_commands.command(name="pause", description="Temporarily pause all Companion activity.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def pause(self, interaction: discord.Interaction) -> None:
        if not await self._admin_only(interaction):
            return
        update_settings(interaction.guild_id, paused=True)
        await interaction.response.send_message("⏸️ Companion paused.", ephemeral=True)

    @app_commands.command(name="resume", description="Resume the Companion.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def resume(self, interaction: discord.Interaction) -> None:
        if not await self._admin_only(interaction):
            return
        settings = get_settings(interaction.guild_id)
        if not settings["enabled"]:
            await interaction.response.send_message("The Companion is disabled. Run /companion enable first.", ephemeral=True)
            return
        update_settings(interaction.guild_id, paused=False)
        await interaction.response.send_message("▶️ Companion resumed.", ephemeral=True)

    @app_commands.command(name="channels", description="Show approved Companion channels.")
    @app_commands.guild_only()
    async def channels(self, interaction: discord.Interaction) -> None:
        settings = get_settings(interaction.guild_id)
        names = "\n".join(f"<#{value}>" for value in settings["channel_ids"]) or "None configured."
        await interaction.response.send_message(f"**Approved channels**\n{names}", ephemeral=True)

    @app_commands.command(name="personality", description="Change the Companion personality.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.choices(style=[
        app_commands.Choice(name="Friendly Masti", value="friendly"),
        app_commands.Choice(name="Desi Roast", value="roast"),
        app_commands.Choice(name="Full Rage Roast", value="rage")])
    async def personality(self, interaction: discord.Interaction, style: app_commands.Choice[str]) -> None:
        if not await self._admin_only(interaction):
            return
        update_settings(interaction.guild_id, personality=style.value)
        await interaction.response.send_message(f"Personality changed to **{style.name}**.", ephemeral=True)

    @app_commands.command(name="language", description="Set the Companion's preferred language order.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.choices(primary=[
        app_commands.Choice(name="Roman Urdu", value="Roman Urdu"),
        app_commands.Choice(name="Urdu", value="Urdu"),
        app_commands.Choice(name="English", value="English"),
        app_commands.Choice(name="Hindi", value="Hindi")])
    async def language(self, interaction: discord.Interaction, primary: app_commands.Choice[str]) -> None:
        if not await self._admin_only(interaction):
            return
        rest = [item for item in LANGUAGES if item != primary.value]
        update_settings(interaction.guild_id, language_priority=[primary.value] + rest)
        await interaction.response.send_message(f"Preferred language order updated. Primary: **{primary.value}**.", ephemeral=True)

    @app_commands.command(name="status", description="View Companion status and settings.")
    @app_commands.guild_only()
    async def status(self, interaction: discord.Interaction) -> None:
        settings = get_settings(interaction.guild_id)
        state = "Disabled" if not settings["enabled"] else ("Paused" if settings["paused"] else "Enabled")
        await interaction.response.send_message(
            f"**Desicord AI Companion**\nStatus: **{state}**\n"
            f"Approved channels: **{len(settings['channel_ids'])}**\n"
            f"Personality: **{PERSONALITIES[settings['personality']]}**\n"
            f"Language priority: **{' → '.join(settings['language_priority'])}**\n"
            f"Autonomous eligibility interval: **{settings['interval_minutes']} minutes**\n"
            "The interval does not trigger automatic posts. Direct mentions and replies are handled separately.",
            ephemeral=True)

    @app_commands.command(name="privacy", description="Explain Companion message processing.")
    @app_commands.guild_only()
    async def privacy(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            "🔎 **AI Companion privacy**\n"
            "• It processes only channels explicitly selected by a server admin.\n"
            "• A limited excerpt of recent text messages may be sent to Google's Gemini API for a response.\n"
            "• It does not intentionally store full chat transcripts. Short-lived context is read from Discord history.\n"
            "• It does not inspect private DMs or listen to voice audio.\n"
            "• Google may process API prompts under the terms of the selected Gemini tier. Do not enable this in confidential channels.\n"
            "• Admins can pause or disable the Companion at any time.",
            ephemeral=True)

    @app_commands.command(name="ask", description="Ask the Companion a question in an approved channel.")
    @app_commands.guild_only()
    async def ask(self, interaction: discord.Interaction,
                  question: app_commands.Range[str, 1, 1000]) -> None:
        settings = get_settings(interaction.guild_id)
        if not settings["enabled"] or settings["paused"] or interaction.channel_id not in settings["channel_ids"]:
            await interaction.response.send_message("The Companion is not active in this channel.", ephemeral=True)
            return
        if not consume_limit(interaction.guild_id, "direct", 10, 3600):
            await interaction.response.send_message("The Companion is taking a short break. Try again later.", ephemeral=True)
            return
        await interaction.response.defer(thinking=True)
        prompt = f"Server: {interaction.guild.name}\nQuestion from {interaction.user.display_name}: {question}\nAnswer naturally."
        answer = await generate_text(prompt, mode="answer", personality=settings["personality"],
                                      languages=settings["language_priority"])
        if not answer:
            await interaction.followup.send("My Gemini connection is having a temporary chai break. Please try again shortly.")
            return
        await interaction.followup.send(answer, allowed_mentions=discord.AllowedMentions.none())

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if not message.guild or message.author.bot or not isinstance(message.channel, discord.TextChannel):
            return
        settings = get_settings(message.guild.id)
        if not settings["enabled"] or settings["paused"] or message.channel.id not in settings["channel_ids"]:
            return
        if not self.bot.user or not message.content.strip():
            return
        direct = self.bot.user in message.mentions
        if message.reference:
            referenced = message.reference.resolved
            if referenced is None and message.reference.message_id:
                try:
                    referenced = await message.channel.fetch_message(message.reference.message_id)
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    referenced = None
            direct = direct or bool(isinstance(referenced, discord.Message) and referenced.author.id == self.bot.user.id)
        now = time.time()
        if direct:
            if not consume_limit(message.guild.id, "direct", 10, 3600):
                return
            context = await _context(message)
            prompt = f"Server: {message.guild.name}\nRecent conversation (oldest first):\n{context}\nRespond to the latest message."
            async with message.channel.typing():
                answer = await generate_text(prompt, mode="answer", personality=settings["personality"],
                                             languages=settings["language_priority"])
            if not answer:
                await message.reply("My Gemini connection is having a temporary chai break. Try me again shortly.",
                                    mention_author=False, allowed_mentions=discord.AllowedMentions.none())
                return
            await message.reply(answer, mention_author=False, allowed_mentions=discord.AllowedMentions.none())
            return

        # The configured interval is an eligibility gate, never a scheduled posting trigger.
        if now - settings["last_autonomous_at"] < settings["interval_minutes"] * 60:
            return
        if now - self._channel_last_spoke.get(message.channel.id, 0) < 900:
            return
        if now - self._guild_last_spoke.get(message.guild.id, 0) < 600:
            return
        # Sample only a small fraction of messages so the Companion does not
        # turn every incoming message into an AI request.
        if random.random() > 0.025:
            return
        context = await _context(message)
        prompt = (f"Server: {message.guild.name}\nConversation context (oldest first):\n{context}\n"
                  "Decide whether to join this exact conversation now. Do not force a joke or change topic. "
                  "If no meaningful contribution fits, output exactly [SKIP].")
        async with message.channel.typing():
            answer = await generate_text(prompt, mode="chat", personality=settings["personality"],
                                         languages=settings["language_priority"])
        if not answer or answer.strip().upper() == "[SKIP]":
            return
        if not consume_limit(message.guild.id, "ambient", 3, 3600):
            return
        try:
            await message.channel.send(answer, allowed_mentions=discord.AllowedMentions.none())
        except (discord.Forbidden, discord.HTTPException):
            log.exception("Could not send Companion message in channel %s.", message.channel.id)
            return
        self._channel_last_spoke[message.channel.id] = now
        self._guild_last_spoke[message.guild.id] = now
        update_settings(message.guild.id, last_autonomous_at=now)
