import discord
from config import EMOJIS
from utils.embeds import CodyEmbed


class LobbyView(discord.ui.View):
    def __init__(self, manager: "GamesManager", game_key: str, host: discord.Member, max_players: int):
        super().__init__(timeout=45)
        self.manager = manager
        self.game_key = game_key
        self.host = host
        self.max_players = max_players
        self.players: list[discord.Member] = [host]
        self.started = False

    def build_embed(self) -> CodyEmbed:
        info = self.manager.games_meta[self.game_key]
        plist = "\n".join(f"{EMOJIS['dot']} {p.mention}" for p in self.players)
        return CodyEmbed(
            style="gold",
            title=f"{info['emoji']} {info['name']} — Lobby",
            description=(
                f"{info['desc']}\n\n"
                f"**Players ({len(self.players)}/{self.max_players})** • Min `{info['min_players']}`\n"
                f"{plist}\n\n"
                f"-# Click **Join** to enter! Host can click **Start Now** once enough players join."
            ),
            user=self.host,
        )

    @discord.ui.button(label="Join", style=discord.ButtonStyle.success)
    async def join_btn(self, interaction: discord.Interaction, _button: discord.ui.Button):
        if not isinstance(interaction.user, discord.Member):
            return
        if any(p.id == interaction.user.id for p in self.players):
            return await interaction.response.send_message(
                embed=CodyEmbed.warn("You are already in this lobby!", interaction.user),
                ephemeral=True,
            )
        if len(self.players) >= self.max_players:
            return await interaction.response.send_message(
                embed=CodyEmbed.error(f"Lobby is full (**{self.max_players}** players max).", interaction.user),
                ephemeral=True,
            )
        self.players.append(interaction.user)
        await interaction.response.edit_message(embed=self.build_embed(), view=self)

    @discord.ui.button(label="Leave", style=discord.ButtonStyle.secondary)
    async def leave_btn(self, interaction: discord.Interaction, _button: discord.ui.Button):
        if interaction.user.id == self.host.id:
            return await interaction.response.send_message(
                embed=CodyEmbed.warn("Host cannot leave — wait for start or timeout.", interaction.user),
                ephemeral=True,
            )
        before = len(self.players)
        self.players = [p for p in self.players if p.id != interaction.user.id]
        if len(self.players) == before:
            return await interaction.response.send_message(
                embed=CodyEmbed.warn("You aren't in this lobby.", interaction.user),
                ephemeral=True,
            )
        await interaction.response.edit_message(embed=self.build_embed(), view=self)

    @discord.ui.button(label="Start Now", style=discord.ButtonStyle.primary)
    async def start_btn(self, interaction: discord.Interaction, _button: discord.ui.Button):
        if interaction.user.id != self.host.id:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("Only the lobby host can start early.", interaction.user),
                ephemeral=True,
            )
        min_p = self.manager.games_meta[self.game_key]["min_players"]
        if len(self.players) < min_p:
            return await interaction.response.send_message(
                embed=CodyEmbed.error(f"Need at least **{min_p}** players to start!", interaction.user),
                ephemeral=True,
            )
        self.started = True
        self.stop()
        await interaction.response.edit_message(embed=self.build_embed(), view=None)


class GamesManager:
    def __init__(self, bot):
        self.bot = bot
        self.coins: dict[int, int] = {}
        self.active_channels: set[int] = set()
        self.games_meta: dict[str, dict] = {}
        self.runners: dict[str, object] = {}

    def register_game(self, key: str, name: str, emoji: str, min_players: int, desc: str, runner):
        self.games_meta[key] = {
            "name": name,
            "emoji": emoji,
            "min_players": min_players,
            "desc": desc,
        }
        self.runners[key] = runner

    def max_players_for(self, guild: discord.Guild) -> int:
        owner_tier = self.bot.get_user_tier(guild.owner_id) if guild.owner_id else 0
        if owner_tier >= 1 or guild.premium_tier >= 1:
            return 30
        return 15

    def award_coins(self, winners: list[discord.Member], amount: int = 50) -> str:
        if not winners:
            return f"{EMOJIS['chat']} No winner this round."
        for w in winners:
            self.coins[w.id] = self.coins.get(w.id, 0) + amount
        mentions = ", ".join(w.mention for w in winners)
        return f"{EMOJIS['prize']} {mentions} won **{amount}** {EMOJIS['game_coin']} coins!"

    def hub_embed(self, author: discord.abc.User) -> CodyEmbed:
        lines = [
            f"{EMOJIS['chat']} Challenge your friends! Pick a game in the menu (or use its command) — a lobby opens and everybody joins with the **Join** button.",
            f"**Players per game:** 30 ({EMOJIS['crown']} Premium server)",
            f"Winners earn {EMOJIS['prize']} {EMOJIS['game_coin']} coins!\n",
        ]
        for key, info in self.games_meta.items():
            lines.append(
                f"{EMOJIS['dot']} {info['emoji']} **{info['name']}** — `{key}` • {info['min_players']}+ players\n"
                f"-# {info['desc']}"
            )
        return CodyEmbed(
            style="gold",
            title=f"{EMOJIS['games']} Games",
            description="\n".join(lines),
            user=author,
        )

    async def open_lobby(self, channel: discord.TextChannel, host: discord.Member, game_key: str):
        runner = self.runners.get(game_key)
        if not runner:
            return await channel.send(embed=CodyEmbed.error("Game module not found.", host))
        if channel.id in self.active_channels:
            return await channel.send(
                embed=CodyEmbed.warn("A game or lobby is already active in this channel!", host)
            )

        self.active_channels.add(channel.id)
        try:
            max_p = self.max_players_for(channel.guild)
            lobby = LobbyView(self, game_key, host, max_p)
            msg = await channel.send(embed=lobby.build_embed(), view=lobby)
            await lobby.wait()

            min_p = self.games_meta[game_key]["min_players"]
            if len(lobby.players) < min_p:
                await msg.edit(
                    embed=CodyEmbed.error(f"Lobby closed — needed at least **{min_p}** players.", host),
                    view=None,
                )
                return

            await msg.edit(embed=lobby.build_embed(), view=None)
            await runner(self, channel, lobby.players)
        finally:
            self.active_channels.discard(channel.id)
      
