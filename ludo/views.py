"""Discord UI for Desicord Ludo lobbies and turns."""
from __future__ import annotations
import asyncio
import discord
from .game import LudoGame
from .board import render_board

ACTIVE_GAMES: dict[int, dict] = {}

class LudoSetupView(discord.ui.View):
    def __init__(self, creator: discord.Member):
        super().__init__(timeout=180)
        self.creator = creator

    async def create(self, interaction: discord.Interaction, private: bool, vs_bot: bool):
        if interaction.guild is None or interaction.channel is None:
            await interaction.response.send_message("Start Ludo inside a server channel.", ephemeral=True)
            return
        if interaction.user.id != self.creator.id:
            await interaction.response.send_message("Only the person who opened this setup can create this match.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        target_channel = interaction.channel
        if private:
            try:
                target_channel = await interaction.channel.create_thread(
                    name=f"Desicord-Ludo-{self.creator.display_name[:35]}",
                    type=discord.ChannelType.private_thread,
                    invitable=False,
                    auto_archive_duration=60,
                )
                await target_channel.add_user(self.creator)
            except (discord.Forbidden, discord.HTTPException, AttributeError):
                await interaction.followup.send(
                    "I couldn't create a private Ludo thread. Please grant Create Private Threads, Send Messages in Threads, and Manage Threads permissions.",
                    ephemeral=True,
                )
                return
        lobby = LudoLobbyView(self.creator, private, vs_bot, target_channel.id)
        lobby.channel = target_channel
        lobby.players[self.creator.id] = self.creator
        if vs_bot:
            lobby.start_game()
        message = await target_channel.send(embed=lobby.lobby_embed(), view=lobby)
        lobby.message = message
        if vs_bot:
            await lobby.refresh_game()
        await interaction.followup.send(
            f"Your {'private thread' if private else 'public channel'} Ludo lobby has been created. 🎲",
            ephemeral=True,
        )

    @discord.ui.button(label="Public · Players can join", style=discord.ButtonStyle.success, row=0)
    async def public_humans(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.create(interaction, False, False)

    @discord.ui.button(label="Private · Invite-only", style=discord.ButtonStyle.primary, row=0)
    async def private_humans(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.create(interaction, True, False)

    @discord.ui.button(label="Play against Desicord AI", style=discord.ButtonStyle.secondary, row=1)
    async def versus_ai(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.create(interaction, True, True)

class LudoLobbyView(discord.ui.View):
    def __init__(self, creator: discord.Member, private: bool, vs_bot: bool, channel_id: int):
        super().__init__(timeout=1800)
        self.creator_id = creator.id
        self.private = private
        self.vs_bot = vs_bot
        self.channel_id = channel_id
        self.players: dict[int, discord.Member] = {}
        self.invited: set[int] = {creator.id}
        self.message = None
        self.channel = None
        self.game = None
        self.lock = asyncio.Lock()
        self.finished = False

    def lobby_embed(self):
        e = discord.Embed(title="🎲 Desicord Ludo Lobby", color=discord.Color.green())
        e.description = ("🔒 Private match" if self.private else "🌐 Public match")
        e.add_field(name="Players", value="\n".join(f"{i+1}. {m.mention}" for i,m in enumerate(self.players.values())) or "Waiting...")
        e.add_field(name="Seats", value=f"{len(self.players)}/4")
        e.set_footer(text="Join the lobby, then the creator presses Start. Voice chat is not required.")
        return e

    @discord.ui.button(label="Join", style=discord.ButtonStyle.success)
    async def join(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.game or self.finished:
            await interaction.response.send_message("This match has already started.", ephemeral=True); return
        if self.private and interaction.user.id not in self.invited:
            await interaction.response.send_message("This is an invite-only match.", ephemeral=True); return
        if interaction.user.id in self.players:
            await interaction.response.send_message("You're already in this lobby.", ephemeral=True); return
        if len(self.players) >= 4:
            await interaction.response.send_message("This lobby is full.", ephemeral=True); return
        if not isinstance(interaction.user, discord.Member):
            await interaction.response.send_message("Join from the server.", ephemeral=True); return
        self.players[interaction.user.id] = interaction.user
        await interaction.response.edit_message(embed=self.lobby_embed(), view=self)

    @discord.ui.button(label="Invite member", style=discord.ButtonStyle.primary)
    async def invite(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.creator_id or not self.private or self.game:
            await interaction.response.send_message("Only the creator can invite players to a private lobby before it starts.", ephemeral=True); return
        await interaction.response.send_message("Use the server member picker below to invite a player.", view=InviteView(self), ephemeral=True)

    @discord.ui.button(label="Start match", style=discord.ButtonStyle.primary)
    async def start(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.creator_id:
            await interaction.response.send_message("Only the lobby creator can start the match.", ephemeral=True); return
        if len(self.players) < 2:
            await interaction.response.send_message("You need at least two human players, or choose Play against Desicord AI when creating a lobby.", ephemeral=True); return
        await interaction.response.defer()
        self.start_game()
        await self.refresh_game()

    def start_game(self):
        members = list(self.players.values())
        names = [m.display_name for m in members]
        ids = [m.id for m in members]
        flags = [False for _ in members]
        if self.vs_bot or len(members) == 1:
            names.append("Desicord AI"); ids.append(None); flags.append(True)
        self.game = LudoGame.create(names[:4], ids[:4], flags[:4])
        self.clear_items()
        self.add_item(RollButton(self))
        for token in range(4):
            self.add_item(MoveButton(self, token))

    async def refresh_game(self):
        if not self.message or not self.game: return
        from io import BytesIO
        file = discord.File(render_board(self.game), filename="desicord-ludo.png")
        player = self.game.players[self.game.current]
        embed = discord.Embed(title="🎲 Desicord Ludo", description=f"Turn: **{player.name}**\n" + (f"Dice: **{self.game.last_roll}**" if self.game.last_roll else "Roll the dice to begin."), color=discord.Color.green())
        embed.add_field(name="Players", value="\n".join(f"{p.color}: {p.name}{' 🤖' if p.is_bot else ''}" for p in self.game.players))
        if self.game.winner is not None:
            embed.add_field(name="🏆 Winner", value=self.game.players[self.game.winner].name)
            self.finished = True
            self.stop()
        await self.message.edit(content=None, embed=embed, attachments=[file], view=None if self.finished else self)
        if not self.finished and self.game.players[self.game.current].is_bot:
            await self.run_ai_turn()

    async def run_ai_turn(self):
        await asyncio.sleep(1.2)
        if not self.game or self.finished or not self.game.players[self.game.current].is_bot: return
        value, status = self.game.roll()
        if status == "rolled":
            if self.game.pass_if_no_moves():
                pass
            else:
                move = self.game.choose_bot_move()
                if move is not None: self.game.move(move)
        await self.refresh_game()

class InviteView(discord.ui.View):
    def __init__(self, lobby: LudoLobbyView):
        super().__init__(timeout=120)
        self.lobby = lobby

    @discord.ui.select(cls=discord.ui.UserSelect, placeholder="Choose invited players", min_values=1, max_values=3)
    async def select_users(self, interaction: discord.Interaction, select: discord.ui.UserSelect):
        added = 0
        for user in select.values:
            self.lobby.invited.add(user.id)
            if self.lobby.channel is not None:
                try:
                    await self.lobby.channel.add_user(user)
                    added += 1
                except (discord.Forbidden, discord.HTTPException):
                    pass
        await interaction.response.send_message(
            f"Added {added} member(s) to the private thread. They can now press Join in the lobby.",
            ephemeral=True,
        )

class RollButton(discord.ui.Button):
    def __init__(self, lobby):
        super().__init__(label="🎲 Roll Dice", style=discord.ButtonStyle.success)
        self.lobby = lobby
    async def callback(self, interaction: discord.Interaction):
        game = self.lobby.game
        if not game: return
        player = game.players[game.current]
        if player.is_bot or player.user_id != interaction.user.id:
            await interaction.response.send_message("It's not your turn.", ephemeral=True); return
        value, status = game.roll()
        if status == "three_sixes":
            await interaction.response.send_message("Three consecutive sixes! Your turn is forfeited. 😵", ephemeral=True)
        else:
            await interaction.response.send_message(f"You rolled **{value}**. Choose a movable token.", ephemeral=True)
        if game.pass_if_no_moves():
            pass
        await self.lobby.refresh_game()

class MoveButton(discord.ui.Button):
    def __init__(self, lobby, token: int):
        super().__init__(label=f"Move token {token+1}", style=discord.ButtonStyle.secondary)
        self.lobby = lobby
        self.token = token
    async def callback(self, interaction: discord.Interaction):
        game = self.lobby.game
        if not game or game.last_roll is None: 
            await interaction.response.send_message("Roll the dice first.", ephemeral=True); return
        player = game.players[game.current]
        if player.is_bot or player.user_id != interaction.user.id:
            await interaction.response.send_message("It's not your turn.", ephemeral=True); return
        try:
            result = game.move(self.token)
        except ValueError as exc:
            await interaction.response.send_message(str(exc), ephemeral=True); return
        note = f"Token moved. Captures: {result['captured']}" if result["captured"] else "Token moved!"
        await interaction.response.send_message(note, ephemeral=True)
        await self.lobby.refresh_game()
