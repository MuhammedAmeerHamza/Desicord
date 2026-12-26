"""Interactive Discord server template builder for Desicord.

The builder creates roles, categories, text/voice/forum/announcement channels and
role-based permission overwrites. It never grants Administrator by default.
"""
from __future__ import annotations

import re
import discord
from discord import app_commands
from discord.ext import commands

# Each template is intentionally data-driven so future templates can be added
# without duplicating the creation engine.
TEMPLATES: dict[str, dict] = {
    "gaming": {"label": "Gaming Community", "description": "Public gaming servers, clans and game nights.", "roles": ["Admin", "Moderator", "Supporter", "Server Booster", "VIP", "Verified", "Member", "New Member", "Muted"], "groups": [
        ("📌・START HERE", [("👋・welcome", "text", "public"), ("📜・rules", "text", "public"), ("📢・announcements", "announcement", "public"), ("✅・verify", "text", "public")]),
        ("💬・COMMUNITY", [("💭・general", "text", "public"), ("📸・clips-and-shots", "text", "public"), ("🤝・looking-for-group", "text", "public")]),
        ("🎮・GAMING ZONE", [("🕹️・game-chat", "text", "public"), ("🏆・tournaments", "text", "public"), ("🔊・Gaming Lounge", "voice", "public"), ("🔊・Squad Room 1", "voice", "public"), ("🔊・Squad Room 2", "voice", "public")]),
        ("🛡️・STAFF ONLY", [("🔐・staff-chat", "text", "staff"), ("📋・mod-logs", "text", "staff"), ("🔊・Staff Voice", "voice", "staff")])]},
    "education": {"label": "Education & Study", "description": "Schools, colleges, classes and study groups.", "roles": ["Admin", "Teacher", "Teaching Assistant", "Student", "Study Buddy", "Muted"], "groups": [
        ("📌・INFORMATION", [("👋・welcome", "text", "public"), ("📜・rules", "text", "public"), ("📢・announcements", "announcement", "public"), ("📅・timetable", "text", "public")]),
        ("📚・CLASSROOMS", [("💬・general-study", "text", "public"), ("📝・homework-help", "text", "public"), ("❓・questions", "text", "public"), ("📂・resources", "text", "public")]),
        ("🎙️・STUDY ROOMS", [("🔊・Study Hall", "voice", "public"), ("🔊・Quiet Study", "voice", "public")]),
        ("🔒・FACULTY", [("🔐・faculty-chat", "text", "staff"), ("📋・staff-notes", "text", "staff")])]},
    "workplace": {"label": "Workplace & Team", "description": "Remote teams, offices and company workspaces.", "roles": ["Admin", "Manager", "Team Lead", "Employee", "Guest", "Muted"], "groups": [
        ("📌・COMPANY HUB", [("👋・welcome", "text", "public"), ("📜・workspace-guidelines", "text", "public"), ("📢・company-news", "announcement", "public")]),
        ("💼・WORKSPACE", [("💬・team-chat", "text", "public"), ("📌・announcements", "text", "public"), ("🗂️・resources", "text", "public"), ("✅・tasks-and-updates", "text", "public")]),
        ("🤝・MEETINGS", [("🔊・Meeting Room 1", "voice", "public"), ("🔊・Meeting Room 2", "voice", "public")]),
        ("🔐・MANAGEMENT", [("🔒・management-chat", "text", "staff"), ("📋・private-notes", "text", "staff")])]},
    "anime": {"label": "Anime & Manga", "description": "Anime fans, manga readers and watch parties.", "roles": ["Admin", "Moderator", "Manga Reader", "Anime Fan", "VIP", "Member"], "groups": [
        ("📌・START HERE", [("👋・welcome", "text", "public"), ("📜・rules", "text", "public"), ("📢・news", "announcement", "public")]),
        ("🌸・FANDOM", [("💬・general", "text", "public"), ("🎌・anime-talk", "text", "public"), ("📖・manga-talk", "text", "public"), ("⚠️・spoilers", "text", "public"), ("🎨・fan-art", "text", "public")]),
        ("🎧・WATCH PARTY", [("🔊・Watch Party", "voice", "public"), ("🔊・Chill Lounge", "voice", "public")]),
        ("🔒・STAFF", [("🔐・staff-chat", "text", "staff")])]},
    "creator": {"label": "Creator & Streamer", "description": "YouTubers, streamers, artists and their audiences.", "roles": ["Admin", "Moderator", "Creator", "Editor", "Supporter", "VIP", "Member"], "groups": [
        ("📌・WELCOME", [("👋・welcome", "text", "public"), ("📜・rules", "text", "public"), ("📢・creator-updates", "announcement", "public")]),
        ("🎬・CONTENT", [("💬・community-chat", "text", "public"), ("📺・videos-and-streams", "text", "public"), ("💡・suggestions", "text", "public"), ("🎨・fan-content", "text", "public")]),
        ("🎙️・LIVE", [("🔊・Live Lounge", "voice", "public"), ("🔊・Community Hangout", "voice", "public")]),
        ("🔒・CREATOR TEAM", [("🔐・team-chat", "text", "staff"), ("📋・content-planning", "text", "staff")])]},
    "music": {"label": "Music Community", "description": "Musicians, producers, listeners and collaborations.", "roles": ["Admin", "Moderator", "Artist", "Producer", "Supporter", "Member"], "groups": [
        ("📌・WELCOME", [("👋・welcome", "text", "public"), ("📜・rules", "text", "public"), ("📢・releases", "announcement", "public")]),
        ("🎵・MUSIC LOUNGE", [("💬・general", "text", "public"), ("🎧・music-sharing", "text", "public"), ("🎹・production-talk", "text", "public"), ("🤝・collaborations", "text", "public")]),
        ("🔊・LISTENING ROOMS", [("🎶・Listening Room", "voice", "public"), ("🎤・Open Mic", "voice", "public")]),
        ("🔒・TEAM", [("🔐・staff-chat", "text", "staff")])]},
    "development": {"label": "Software & Development", "description": "Software, bots, APIs, games, open-source projects and developer communities.", "roles": ["Admin", "Project Lead", "Maintainer", "Developer", "Contributor", "Tester", "Supporter", "Community Member"], "groups": [
        ("📌・PROJECT HQ", [("👋・welcome", "text", "public"), ("📜・community-rules", "text", "public"), ("📢・release-announcements", "announcement", "public"), ("🗺️・roadmap-and-changelog", "text", "public")]),
        ("💻・DEVELOPMENT", [("💬・general-dev", "text", "public"), ("🧑‍💻・software-development", "text", "public"), ("🐛・bug-reports", "text", "public"), ("💡・feature-requests", "text", "public"), ("🔌・api-development", "text", "public"), ("🤖・bot-development", "text", "public"), ("🎮・game-development", "text", "public"), ("🧰・tools-and-resources", "text", "public")]),
        ("🧪・TESTING & SUPPORT", [("🧪・testing-feedback", "text", "public"), ("🆘・get-help", "text", "public"), ("🔊・Dev Meeting", "voice", "public")]),
        ("🔒・MAINTAINERS", [("🔐・maintainer-chat", "text", "staff"), ("📋・private-planning", "text", "staff")])]},
    "business": {"label": "Business & Startup", "description": "Founders, entrepreneurs, freelancers and business networks.", "roles": ["Admin", "Founder", "Manager", "Mentor", "Member", "Guest"], "groups": [
        ("📌・START HERE", [("👋・welcome", "text", "public"), ("📜・guidelines", "text", "public"), ("📢・news", "announcement", "public")]),
        ("🚀・NETWORK", [("💬・introductions", "text", "public"), ("🤝・networking", "text", "public"), ("💡・ideas", "text", "public"), ("💼・opportunities", "text", "public")]),
        ("🎙️・MEETUPS", [("🔊・Networking Room", "voice", "public"), ("🔊・Workshop Room", "voice", "public")]),
        ("🔒・LEADERSHIP", [("🔐・leadership-chat", "text", "staff")])]},
    "social": {"label": "Social & Friendship", "description": "Meet people, chat, share interests and make friends.", "roles": ["Admin", "Moderator", "Event Host", "VIP", "Member", "New Member"], "groups": [
        ("📌・WELCOME", [("👋・welcome", "text", "public"), ("📜・rules", "text", "public"), ("📢・news", "announcement", "public")]),
        ("💬・SOCIAL", [("💭・general", "text", "public"), ("🙋・introductions", "text", "public"), ("📷・photos", "text", "public"), ("🎮・games", "text", "public")]),
        ("🔊・HANGOUTS", [("🔊・Chill Lounge", "voice", "public"), ("🔊・Music Lounge", "voice", "public")]),
        ("🔒・MODERATION", [("🔐・mod-chat", "text", "staff")])]},
    "support": {"label": "Support & Helpdesk", "description": "Product support, customer service and community help.", "roles": ["Admin", "Support Lead", "Support Agent", "Developer", "Customer", "Member"], "groups": [
        ("📌・HELP CENTER", [("👋・welcome", "text", "public"), ("📜・support-rules", "text", "public"), ("📢・service-status", "announcement", "public")]),
        ("🆘・SUPPORT", [("❓・faq", "text", "public"), ("🎫・open-a-ticket", "text", "public"), ("🐛・report-a-problem", "text", "public"), ("💡・suggestions", "text", "public")]),
        ("🔊・LIVE HELP", [("🔊・Support Voice", "voice", "public")]),
        ("🔒・AGENTS", [("🔐・agent-chat", "text", "staff"), ("📋・case-notes", "text", "staff")])]},
    "events": {"label": "Events & Clubs", "description": "Clubs, organisations, meetups and event communities.", "roles": ["Admin", "Event Manager", "Host", "Volunteer", "Attendee", "Member"], "groups": [
        ("📌・EVENT INFO", [("👋・welcome", "text", "public"), ("📜・code-of-conduct", "text", "public"), ("📢・announcements", "announcement", "public"), ("📅・event-calendar", "text", "public")]),
        ("🎉・COMMUNITY", [("💬・general", "text", "public"), ("🗳️・polls", "text", "public"), ("📸・event-photos", "text", "public")]),
        ("🎤・LIVE EVENTS", [("🔊・Main Stage", "voice", "public"), ("🔊・Breakout Room", "voice", "public")]),
        ("🔒・ORGANISERS", [("🔐・organiser-chat", "text", "staff")])]},
    "esports": {"label": "Esports & Tournaments", "description": "Competitive teams, brackets, scrims and tournaments.", "roles": ["Admin", "Tournament Director", "Referee", "Team Captain", "Player", "Substitute", "Spectator"], "groups": [
        ("📌・TOURNAMENT HQ", [("👋・welcome", "text", "public"), ("📜・tournament-rules", "text", "public"), ("📢・match-announcements", "announcement", "public"), ("🗓️・schedule-and-brackets", "text", "public")]),
        ("🏆・COMPETITION", [("💬・tournament-chat", "text", "public"), ("📊・results", "text", "public"), ("🎥・highlights", "text", "public")]),
        ("🎮・MATCH ROOMS", [("🔊・Scrim Room 1", "voice", "public"), ("🔊・Scrim Room 2", "voice", "public")]),
        ("🔒・OFFICIALS", [("🔐・official-chat", "text", "staff"), ("📋・match-reports", "text", "staff")])]},
    "art": {"label": "Art & Design", "description": "Artists, designers, illustrators and creative feedback.", "roles": ["Admin", "Art Director", "Moderator", "Artist", "Designer", "Supporter", "Member"], "groups": [
        ("📌・WELCOME", [("👋・welcome", "text", "public"), ("📜・community-rules", "text", "public"), ("📢・announcements", "announcement", "public")]),
        ("🎨・CREATIVE STUDIO", [("💬・general", "text", "public"), ("🖼️・showcase", "text", "public"), ("📝・feedback-and-critiques", "text", "public"), ("🧰・resources", "text", "public")]),
        ("🔊・WORKSHOPS", [("🔊・Co-working", "voice", "public"), ("🔊・Art Lounge", "voice", "public")]),
        ("🔒・MODERATION", [("🔐・staff-chat", "text", "staff")])]},
}

STYLE_MODES = {
    "clean": ("Clean & readable", False),
    "emoji": ("Emoji + separators", True),
    "unicode": ("Unicode display style", True),
}

def _styled(name: str, style: str) -> str:
    # Unicode bold sans-serif for ASCII letters; default remains readable.
    if style != "unicode":
        return name
    table = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz", "𝗔𝗕𝗖𝗗𝗘𝗙𝗚𝗛𝗜𝗝𝗞𝗟𝗠𝗡𝗢𝗣𝗤𝗥𝗦𝗧𝗨𝗩𝗪𝗫𝗬𝗭𝗮𝗯𝗰𝗱𝗲𝗳𝗴𝗵𝗶𝗷𝗸𝗹𝗺𝗻𝗼𝗽𝗾𝗿𝘀𝘁𝘂𝘃𝘄𝘅𝘆𝘇")
    return name.translate(table)

def _safe_name(name: str) -> str:
    # Discord channel names are lower-case; role/category names may retain case.
    return re.sub(r"[^\\w\\-]", "-", name.casefold(), flags=re.UNICODE).strip("-")[:90] or "new-channel"

def _permissions_for(guild: discord.Guild, roles: dict[str, discord.Role], access: str, private: bool):
    everyone = discord.PermissionOverwrite()
    everyone.view_channel = not private and access == "public"
    overwrites = {guild.default_role: everyone}
    if access == "staff":
        for key in ("Admin", "Moderator", "Support Lead", "Support Agent", "Manager", "Team Lead", "Project Lead", "Maintainer", "Founder", "Owner", "Co-Owner", "Management", "Head Moderator", "Tournament Director", "Referee", "Art Director"):
            role = roles.get(key)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, connect=True, speak=True)
    elif access == "public":
        for key in ("Member", "New Member", "Verified", "Student", "Employee", "Developer", "Contributor", "Tester", "Community Member", "Customer", "Attendee", "Player", "Spectator", "Artist", "Designer", "Guest", "VIP", "Supporter", "Server Booster", "Creator", "Producer", "Artist"):
            role = roles.get(key)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, connect=True, speak=True)
    else:
        for role in roles.values():
            overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, connect=True, speak=True)
    return overwrites

class TemplateBuilderView(discord.ui.View):
    def __init__(self, guild: discord.Guild, invoker_id: int, bot_member: discord.Member):
        super().__init__(timeout=600)
        self.guild_id = guild.id
        self.invoker_id = invoker_id
        self.template_key = "gaming"
        self.access = "public"
        self.style = "emoji"
        self.delete_source = False
        self.bot_member = bot_member
        self.add_item(TemplateSelect(self))
        self.add_item(AccessSelect(self))
        self.add_item(StyleSelect(self))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.guild_id != self.guild_id:
            await interaction.response.send_message("This builder belongs to a different server.", ephemeral=True)
            return False
        if interaction.user.id != self.invoker_id:
            await interaction.response.send_message("Only the person who opened this builder can operate it.", ephemeral=True)
            return False
        if not _is_owner_or_admin(interaction.guild, interaction.user):
            await interaction.response.send_message("You are not the owner or an authorised administrator of this server. Only the server owner or an administrator can create a community template.", ephemeral=True)
            return False
        return True

    def build_embed(self, preview: bool = False) -> discord.Embed:
        spec = TEMPLATES[self.template_key]
        e = discord.Embed(
            title=("PREVIEW  /  " if preview else "DESICORD  /  SERVER BUILDER") + spec["label"],
            description=spec["description"] + f"\n\n**Access:** {self.access.title()}\n**Naming:** {STYLE_MODES[self.style][0]}\n**Roles:** {len(spec['roles'])}\n**Categories:** {len(spec['groups'])}\n**Channels:** {sum(len(channels) for _, channels in spec['groups'])}",
            colour=discord.Colour.from_rgb(35, 139, 85))
        e.add_field(name="ROLES", value=" · ".join(spec["roles"])[:1000], inline=False)
        for category, channels in spec["groups"]:
            names = [f"{kind.title()}: {name}" for name, kind, _ in channels]
            e.add_field(name=_styled(category, self.style)[:256], value="\n".join(names)[:1024], inline=False)
        if self.delete_source:
            e.add_field(name="FINAL CLEANUP", value="The channel where this command was used will be deleted after successful creation.", inline=False)
        e.set_footer(text="Preview only — nothing has been created yet.")
        return e

    @discord.ui.button(label="Preview", style=discord.ButtonStyle.secondary, emoji="👁️", row=3)
    async def preview_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(embed=self.build_embed(preview=True), view=self)

    @discord.ui.button(label="Delete command channel after setup: OFF", style=discord.ButtonStyle.secondary, row=3)
    async def delete_toggle(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.delete_source = not self.delete_source
        button.label = "Delete command channel after setup: ON" if self.delete_source else "Delete command channel after setup: OFF"
        button.style = discord.ButtonStyle.danger if self.delete_source else discord.ButtonStyle.secondary
        await interaction.response.edit_message(embed=self.build_embed(preview=True), view=self)

    @discord.ui.button(label="CREATE SERVER", style=discord.ButtonStyle.success, emoji="🚀", row=4)
    async def create_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True, thinking=True)
        guild = interaction.guild
        if guild is None:
            await interaction.followup.send("Run this inside a server.", ephemeral=True)
            return
        if not _is_owner_or_admin(guild, interaction.user):
            await interaction.followup.send("You are not the owner or an authorised administrator of this server.", ephemeral=True)
            return
        me = guild.me
        if me is None:
            await interaction.followup.send("I couldn't verify Desicord's server membership. Please try again.", ephemeral=True)
            return
        missing = [name for name, allowed in (("Manage Roles", me.guild_permissions.manage_roles), ("Manage Channels", me.guild_permissions.manage_channels), ("View Channels", me.guild_permissions.view_channel)) if not allowed]
        if missing:
            await interaction.followup.send("I can't build the server yet. Desicord is missing: **" + ", ".join(missing) + "**. No changes were made.", ephemeral=True)
            return
        button.disabled = True
        self.stop()
        await interaction.edit_original_response(view=self)
        try:
            result = await create_server_structure(guild, self.template_key, self.access, self.style)
            summary = (f"**Server setup finished**\nTemplate: **{TEMPLATES[self.template_key]['label']}**\n"
                       f"Roles created: **{result['roles']}**\nCategories created: **{result['categories']}**\n"
                       f"Channels created: **{result['channels']}**\nSkipped existing: **{result['skipped']}**")
            if result["errors"]:
                summary += "\n\n**Items needing attention:**\n" + "\n".join(result["errors"][:10])
            if self.delete_source and interaction.channel and result["errors"] == []:
                try:
                    await interaction.channel.delete(reason="Desicord server template completed; user opted to remove setup channel.")
                    summary += "\n\nThe original command channel was deleted as requested."
                except discord.HTTPException:
                    summary += "\n\nI couldn't delete the original command channel. You can remove it manually."
            await interaction.followup.send(summary, ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("Discord rejected part of the setup because Desicord lacks a required permission or role position. Any objects already created remain; check the report and permissions before retrying.", ephemeral=True)
        except discord.HTTPException as exc:
            await interaction.followup.send(f"Discord returned an API error during setup: {exc}. Some objects may already have been created; check the server before retrying.", ephemeral=True)

class TemplateSelect(discord.ui.Select):
    def __init__(self, view: TemplateBuilderView):
        self.parent_view = view
        options = [discord.SelectOption(label=data["label"], value=key, description=data["description"][:100], default=(key == view.template_key)) for key, data in TEMPLATES.items()]
        super().__init__(placeholder="Choose a server template…", min_values=1, max_values=1, options=options, row=0)
    async def callback(self, interaction: discord.Interaction):
        self.parent_view.template_key = self.values[0]
        await interaction.response.edit_message(embed=self.parent_view.build_embed(), view=self.parent_view)

class AccessSelect(discord.ui.Select):
    def __init__(self, view: TemplateBuilderView):
        self.parent_view = view
        options = [discord.SelectOption(label="Public", value="public", description="Everyone can view public community channels.", default=True), discord.SelectOption(label="Private", value="private", description="Only configured member roles can view channels."), discord.SelectOption(label="Invite-only", value="invite", description="Restrict channels until roles are assigned.")]
        super().__init__(placeholder="Choose public, private or invite-only…", min_values=1, max_values=1, options=options, row=1)
    async def callback(self, interaction: discord.Interaction):
        self.parent_view.access = self.values[0]
        await interaction.response.edit_message(embed=self.parent_view.build_embed(), view=self.parent_view)

class StyleSelect(discord.ui.Select):
    def __init__(self, view: TemplateBuilderView):
        self.parent_view = view
        options = [discord.SelectOption(label=label, value=key, default=(key == view.style)) for key, (label, _) in STYLE_MODES.items()]
        super().__init__(placeholder="Choose channel and category naming style…", min_values=1, max_values=1, options=options, row=2)
    async def callback(self, interaction: discord.Interaction):
        self.parent_view.style = self.values[0]
        await interaction.response.edit_message(embed=self.parent_view.build_embed(), view=self.parent_view)

def _is_owner_or_admin(guild: discord.Guild | None, user: discord.abc.User) -> bool:
    if guild is None:
        return False
    if guild.owner_id == user.id:
        return True
    return bool(getattr(getattr(user, "guild_permissions", None), "administrator", False))

async def create_server_structure(guild: discord.Guild, template_key: str, access: str, style: str) -> dict:
    if template_key not in TEMPLATES:
        raise ValueError("Unknown server template.")
    spec = TEMPLATES[template_key]
    result = {"roles": 0, "categories": 0, "channels": 0, "skipped": 0, "errors": []}
    roles: dict[str, discord.Role] = {}
    existing_roles = {role.name: role for role in guild.roles}
    for role_name in spec["roles"]:
        name = _styled(role_name, style)
        if name in existing_roles:
            roles[role_name] = existing_roles[name]
            result["skipped"] += 1
            continue
        try:
            role_permissions = discord.Permissions.none()
            if role_name == "Admin":
                role_permissions.update(manage_channels=True, manage_roles=True, manage_messages=True, manage_nicknames=True, manage_events=True)
            elif role_name in {"Moderator", "Head Moderator", "Support Lead", "Support Agent"}:
                role_permissions.update(manage_messages=True, moderate_members=True, kick_members=True)
            role = await guild.create_role(name=name, permissions=role_permissions, colour=discord.Colour.default(), hoist=role_name in {"Admin", "Moderator", "Owner", "Project Lead", "Team Lead"}, mentionable=False, reason="Desicord community template")
            roles[role_name] = role
            result["roles"] += 1
        except discord.HTTPException as exc:
            result["errors"].append(f"Role {name}: {exc}")
    for category_name, channels in spec["groups"]:
        styled_category = _styled(category_name, style)
        category = discord.utils.get(guild.categories, name=styled_category)
        if category is None:
            try:
                category_access = "staff" if all(level == "staff" for _, _, level in channels) else "public"
                category_private = access != "public" or category_access == "staff"
                category_overwrites = _permissions_for(guild, roles, category_access, category_private)
                category = await guild.create_category(styled_category, overwrites=category_overwrites, reason="Desicord community template")
                result["categories"] += 1
            except discord.HTTPException as exc:
                result["errors"].append(f"Category {styled_category}: {exc}")
                continue
        else:
            result["skipped"] += 1
        for channel_name, kind, access_level in channels:
            name = _styled(channel_name, style)
            if kind == "text":
                existing = discord.utils.get(guild.text_channels, name=name)
            elif kind == "voice":
                existing = discord.utils.get(guild.voice_channels, name=name)
            elif kind == "announcement":
                existing = discord.utils.get(guild.text_channels, name=name)
            else:
                existing = None
            if existing:
                result["skipped"] += 1
                continue
            private = access != "public" or access_level == "staff"
            overwrites = _permissions_for(guild, roles, access_level, private)
            try:
                if kind == "voice":
                    await category.create_voice_channel(name=name, overwrites=overwrites, reason="Desicord community template")
                elif kind == "announcement":
                    await category.create_text_channel(name=name, overwrites=overwrites, news=True, reason="Desicord community template")
                else:
                    await category.create_text_channel(name=name, overwrites=overwrites, reason="Desicord community template")
                result["channels"] += 1
            except (discord.HTTPException, TypeError) as exc:
                result["errors"].append(f"Channel {name}: {exc}")
    return result

def setup(bot: commands.Bot):
    @bot.tree.command(name="server-templates", description="Build a complete server from a Desicord community template.")
    @app_commands.guild_only()
    async def server_templates(interaction: discord.Interaction):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message("Use this command inside a Discord server.", ephemeral=True)
            return
        if not _is_owner_or_admin(guild, interaction.user):
            await interaction.response.send_message("You are not the owner or an authorised administrator of this server. Only the server owner or an administrator can create a community template.", ephemeral=True)
            return
        if guild.me is None:
            await interaction.response.send_message("Desicord must be installed in this server first.", ephemeral=True)
            return
        view = TemplateBuilderView(guild, interaction.user.id, guild.me)
        await interaction.response.send_message(embed=view.build_embed(), view=view, ephemeral=True)
