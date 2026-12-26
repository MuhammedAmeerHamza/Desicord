"""Desicord interactive Control Center, onboarding profiles and roadmap."""
from __future__ import annotations
import os
import sqlite3
from pathlib import Path
import discord
from discord import app_commands
from discord.ext import commands
from leveling import is_enabled, set_enabled
from server_templates import TemplateBuilderView

DB_PATH = Path(os.getenv("DESICORD_DB_PATH", "desicord.db"))
CURRENT_VERSION = "v0.1.0"
PROFILES = {
 "gaming": ("Gaming Community", "For gaming clans, game nights and friendly competition.", [
  ("Meme Center", "Available", "Server-specific meme preferences."),
  ("Trivia and games", "Available", "Quick games for members."),
  ("XP and leaderboards", "Available", "Reward active members."),
  ("Top.gg voting rewards", "Available", "Verified votes, points and voter roles."),
  ("Events and tournaments", "Planned", "Organised game nights and competitions."),
  ("Looking for group", "Planned", "Find teammates and organise squads.")]),
 "education": ("Education and Study", "For schools, colleges, universities and study groups.", [
  ("Trivia and knowledge games", "Available", "Run quick knowledge challenges."),
  ("Member XP and leaderboards", "Available", "Encourage helpful participation."),
  ("Study sessions and reminders", "Planned", "Schedule focused study rooms."),
  ("Timetables and class notices", "Planned", "Publish class schedules and notices."),
  ("Homework and exam planner", "Planned", "Track deadlines and exam dates."),
  ("Attendance and quizzes", "Planned", "Track sessions and classroom quizzes.")]),
 "workplace": ("Workplace and Team", "For offices, remote teams and professional communities.", [
  ("Welcome and server rules", "Available", "Help new team members get started."),
  ("Moderation and event logs", "Available", "Keep the workspace organised."),
  ("Auto moderation", "Available", "Basic server safety controls."),
  ("Meeting scheduler and RSVP", "Planned", "Plan meetings and collect attendance."),
  ("Tasks and action items", "Planned", "Assign owners and follow up."),
  ("Team shifts and reminders", "Planned", "Coordinate schedules and deadlines.")]),
 "community": ("General Community", "For public communities, clubs, creators and interest groups.", [
  ("Welcome and goodbye", "Available", "Custom member arrival and leave messages."),
  ("Rules Builder", "Available", "Create and publish server rules."),
  ("AutoMod and moderation", "Available", "Basic protection and moderation tools."),
  ("Meme Center and entertainment", "Available", "Memes, chai, jokes and games."),
  ("XP, voting and rewards", "Available", "Recognise active members."),
  ("Suggestions and support tickets", "Planned", "Collect feedback and handle requests.")]),
 "creator": ("Creator and Fan Community", "For streamers, artists and content creators.", [
  ("Welcome and rules", "Available", "Onboard and guide new fans."),
  ("Meme Center and games", "Available", "Keep the community active."),
  ("XP and voting rewards", "Available", "Recognise supporters."),
  ("Content announcements", "Planned", "Organise creator updates."),
  ("Suggestions and fan requests", "Planned", "Collect ideas from the audience."),
  ("Events and milestones", "Planned", "Celebrate launches and events.")])
}
ROADMAP = [
 ("Entertainment and games", "Complete", "Chai, jokes, roasts, trivia and guessing games."),
 ("Meme Center", "Complete", "Saved server preferences, categories and favorites."),
 ("Leveling and engagement", "Complete", "Persistent XP, ranks and server leaderboard."),
 ("Top.gg voting rewards", "Complete", "Verified votes, points and voter roles."),
 ("Core server management", "Complete", "Welcome/goodbye, rules, AutoMod and moderation tools."),
 ("Unified Control Center", "Complete", "Interactive Control Center with roadmap, changelog and settings."),
 ("Automatic Server Builder", "In progress", "12+ templates create roles, categories, channels and permission overwrites."),
 ("Education toolkit", "Planned", "Timetables, study sessions, homework and quizzes."),
 ("Workplace toolkit", "Planned", "Meeting scheduling, RSVP, tasks and team reminders.")]

def _connect():
 DB_PATH.parent.mkdir(parents=True, exist_ok=True)
 db=sqlite3.connect(DB_PATH, timeout=10)
 db.execute("PRAGMA busy_timeout=10000")
 db.execute("CREATE TABLE IF NOT EXISTS desicord_guild_profiles (guild_id TEXT PRIMARY KEY, profile TEXT NOT NULL, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
 return db

def get_profile(guild_id):
 with _connect() as db:
  row=db.execute("SELECT profile FROM desicord_guild_profiles WHERE guild_id=?", (str(guild_id),)).fetchone()
 return row[0] if row and row[0] in PROFILES else "community"

def set_profile(guild_id, profile):
 if profile not in PROFILES: raise ValueError("Unknown community profile.")
 with _connect() as db:
  db.execute("INSERT INTO desicord_guild_profiles(guild_id,profile) VALUES(?,?) ON CONFLICT(guild_id) DO UPDATE SET profile=excluded.profile, updated_at=CURRENT_TIMESTAMP", (str(guild_id),profile))

def roadmap_progress():
 done=sum(status=="Complete" for _,status,_ in ROADMAP)
 return done,len(ROADMAP),int(done*100/len(ROADMAP)+0.5)

def _embed(title, description="", guild=None):
 e=discord.Embed(title=title,description=description,colour=discord.Colour.from_rgb(35,139,85))
 if guild and guild.icon: e.set_thumbnail(url=guild.icon.url)
 return e

def _overview(guild, profile, bot_user):
 label,desc,_=PROFILES[profile]
 e=_embed("DESICORD  /  CONTROL CENTER",desc,guild)
 if bot_user: e.set_author(name="Desicord",icon_url=bot_user.display_avatar.url)
 e.add_field(name="SERVER",value=guild.name[:100],inline=True)
 e.add_field(name="COMMUNITY TYPE",value=label,inline=True)
 e.add_field(name="RELEASE",value=CURRENT_VERSION,inline=True)
 e.add_field(name="WORKSPACE",value="Choose a section below to explore features, configure available settings or view the roadmap.",inline=False)
 e.set_footer(text="Desicord • One control center for your community")
 return e

def _features(guild, profile):
 label,desc,items=PROFILES[profile]
 e=_embed("FEATURES  /  "+label.upper(),desc,guild)
 for name,status,detail in items:
  marker="●" if status=="Available" else "○"
  e.add_field(name=marker+"  "+name+"  ·  "+status,value=detail,inline=False)
 e.set_footer(text="Available = implemented. Planned = not released yet.")
 return e

def _roadmap(guild):
 done,total,pct=roadmap_progress()
 e=_embed("DESICORD  /  DEVELOPMENT ROADMAP","A transparent view of what is built and what comes next.",guild)
 e.add_field(name="MILESTONE PROGRESS",value=f"{done} of {total} milestones completed  ·  **{pct}%**",inline=False)
 lines=[]
 for name,status,detail in ROADMAP:
  marker={"Complete":"✓","In progress":"◐","Planned":"○"}[status]
  lines.append(f"**{marker}  {name}**  —  {status}\n{detail}")
 e.description="\n\n".join(lines)
 e.set_footer(text="Percentage measures listed project milestones, not server growth.")
 return e

def _changelog(guild):
 e=_embed("DESICORD  /  RELEASE HISTORY","Published versions and current unreleased work.",guild)
 e.add_field(name="v0.1.0  ·  Initial public development release",value="Pakistani/desi humour, Meme Center, trivia, guessing games, XP leveling and slash commands.",inline=False)
 e.add_field(name="Unreleased  ·  Current development",value="Automatic Server Builder with community templates, role/channel creation and permission layouts.",inline=False)
 e.set_footer(text="Only published GitHub releases count as numbered versions.")
 return e

def _settings(guild,profile):
 enabled=is_enabled(guild.id)
 e=_embed("SETTINGS  /  SERVER CONFIGURATION","Manage currently available settings from this panel.",guild)
 e.add_field(name="Community profile",value=PROFILES[profile][0],inline=True)
 e.add_field(name="Member leveling",value="Enabled" if enabled else "Disabled",inline=True)
 e.add_field(name="Meme Center",value="Use /meme-settings to configure categories, regions and languages.",inline=False)
 e.add_field(name="Welcome, rules and moderation",value="Use existing server dashboard controls. More settings will move into this panel in later releases.",inline=False)
 e.set_footer(text="Server-wide settings require Manage Server permission.")
 return e

class ProfileSelect(discord.ui.Select):
 def __init__(self,parent):
  self.parent_view=parent
  current=get_profile(parent.guild.id)
  options=[discord.SelectOption(label=data[0],value=key,description=data[1][:100],default=(key==current)) for key,data in PROFILES.items()]
  super().__init__(placeholder="Choose your community type…",min_values=1,max_values=1,options=options,row=0)
 async def callback(self,interaction):
  if not interaction.guild or interaction.guild.id!=self.parent_view.guild.id:
   await interaction.response.send_message("This panel belongs to another server.",ephemeral=True); return
  if not interaction.user.guild_permissions.manage_guild:
   await interaction.response.send_message("You need Manage Server permission to change this profile.",ephemeral=True); return
  set_profile(interaction.guild.id,self.values[0])
  self.parent_view.profile=self.values[0]
  await interaction.response.edit_message(embed=_overview(interaction.guild,self.values[0],interaction.client.user),view=self.parent_view)

class ControlCenterView(discord.ui.View):
 def __init__(self,guild):
  super().__init__(timeout=300)
  self.guild=guild
  self.profile=get_profile(guild.id)
  self.add_item(ProfileSelect(self))
 async def _show(self,interaction,embed):
  if not interaction.guild or interaction.guild.id!=self.guild.id:
   await interaction.response.send_message("This panel belongs to another server.",ephemeral=True); return
  await interaction.response.edit_message(embed=embed,view=self)
 @discord.ui.button(label="Overview",style=discord.ButtonStyle.primary,row=1)
 async def overview_button(self,interaction,button):
  await self._show(interaction,_overview(self.guild,self.profile,interaction.client.user))
 @discord.ui.button(label="Features",style=discord.ButtonStyle.secondary,row=1)
 async def features_button(self,interaction,button):
  await self._show(interaction,_features(self.guild,self.profile))
 @discord.ui.button(label="Roadmap",style=discord.ButtonStyle.secondary,row=1)
 async def roadmap_button(self,interaction,button):
  await self._show(interaction,_roadmap(self.guild))
 @discord.ui.button(label="Changelog",style=discord.ButtonStyle.secondary,row=1)
 async def changelog_button(self,interaction,button):
  await self._show(interaction,_changelog(self.guild))
 @discord.ui.button(label="Settings",style=discord.ButtonStyle.success,row=1)
 async def settings_button(self,interaction,button):
  await self._show(interaction,_settings(self.guild,self.profile))
 @discord.ui.button(label="Server Templates",style=discord.ButtonStyle.success,emoji="🧱",row=2)
 async def templates_button(self,interaction,button):
  if not interaction.guild or interaction.guild.id!=self.guild.id:
   await interaction.response.send_message("This panel belongs to another server.",ephemeral=True); return
  if interaction.guild.owner_id!=interaction.user.id and not interaction.user.guild_permissions.administrator:
   await interaction.response.send_message("Only the server owner or an administrator can build a server template.",ephemeral=True); return
  view=TemplateBuilderView(interaction.guild,interaction.user.id,interaction.guild.me)
  await interaction.response.send_message(embed=view.build_embed(),view=view,ephemeral=True)
 @discord.ui.button(label="Toggle leveling",style=discord.ButtonStyle.secondary,row=2)
 async def leveling_button(self,interaction,button):
  if not interaction.guild or interaction.guild.id!=self.guild.id:
   await interaction.response.send_message("This panel belongs to another server.",ephemeral=True); return
  if not interaction.user.guild_permissions.manage_guild:
   await interaction.response.send_message("You need Manage Server permission to change leveling.",ephemeral=True); return
  set_enabled(self.guild.id,not is_enabled(self.guild.id))
  await interaction.response.edit_message(embed=_settings(self.guild,self.profile),view=self)

def setup(bot: commands.Bot):
 @bot.tree.command(name="desicord",description="Open Desicord's interactive community control center.")
 @app_commands.guild_only()
 async def desicord_control_center(interaction:discord.Interaction):
  if interaction.guild is None:
   await interaction.response.send_message("Open this panel inside a server.",ephemeral=True); return
  view=ControlCenterView(interaction.guild)
  await interaction.response.send_message(embed=_overview(interaction.guild,view.profile,bot.user),view=view,ephemeral=True)
 @bot.tree.command(name="roadmap",description="View Desicord's development roadmap and milestone progress.")
 @app_commands.guild_only()
 async def roadmap(interaction:discord.Interaction):
  await interaction.response.send_message(embed=_roadmap(interaction.guild),ephemeral=True)
 @bot.tree.command(name="changelog",description="View Desicord's published release history.")
 async def changelog(interaction:discord.Interaction):
  await interaction.response.send_message(embed=_changelog(interaction.guild),ephemeral=True)
 @bot.tree.command(name="about",description="View Desicord's current version and project information.")
 async def about(interaction:discord.Interaction):
  e=_embed("DESICORD  /  ABOUT","A Pakistani-rooted, universal Discord community bot.")
  if bot.user: e.set_author(name="Desicord",icon_url=bot.user.display_avatar.url)
  e.add_field(name="Latest published version",value=CURRENT_VERSION,inline=True)
  e.add_field(name="Community profiles",value="Gaming · Education · Workplace · General · Creator",inline=True)
  e.add_field(name="Project",value="[Open-source GitHub repository](https://github.com/MuhammedAmeerHamza/Desicord)",inline=False)
  e.set_footer(text="Built for communities, teams and creators.")
  await interaction.response.send_message(embed=e,ephemeral=True)
