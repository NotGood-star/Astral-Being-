import asyncio
import random
import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed


GAMES_CATALOG: dict[str, dict] = {
    "roulette": {
        "name": "Russian Roulette",
        "emoji": EMOJIS["roulette"],
        "min_players": 2,
        "desc": "Every round a random player gets the gun and has **10 seconds** to kick one other player out — too slow and they're out themselves! Last player standing wins.",
    },
    "mafia": {
        "name": "Mafia",
        "emoji": EMOJIS["mafia"],
        "min_players": 5,
        "desc": "Secret roles, night kills and day votes. Find the Mafia — or hide among the town!",
    },
    "chairs": {
        "name": "Musical Chairs",
        "emoji": EMOJIS["chairs"],
        "min_players": 3,
        "desc": "Music plays, then stops — grab a chair! There's always one chair too few.",
    },
    "fastclick": {
        "name": "Fast Click",
        "emoji": EMOJIS["fastclick"],
        "min_players": 2,
        "desc": "A button appears after a random delay — the fastest finger scores the point.",
    },
    "fasttype": {
        "name": "Fast Type",
        "emoji": EMOJIS["fasttype"],
        "min_players": 2,
        "desc": "Type the sentence exactly as shown, faster than everyone else. No copy-paste!",
    },
    "guessanimal": {
        "name": "Guess the Animal",
        "emoji": EMOJIS["guessanimal"],
        "min_players": 2,
        "desc": "Three hints get easier and easier — guess the animal early for more points.",
    },
    "guessname": {
        "name": "Guess the Name",
        "emoji": EMOJIS["guessname"],
        "min_players": 2,
        "desc": "Name the country from its flag. Extra hints appear if nobody knows it.",
    },
    "guessnumber": {
        "name": "Guess the Number",
        "emoji": EMOJIS["guessnumber"],
        "min_players": 2,
        "desc": "I pick a number from 1 to 100 — type your guesses in chat. First to find it wins!",
    },
    "hotpotato": {
        "name": "Hot Potato",
        "emoji": EMOJIS["hotpotato"],
        "min_players": 3,
        "desc": "Pass the potato before it explodes! Whoever holds it when it blows up is out.",
    },
    "scramble": {
        "name": "Word Scramble",
        "emoji": EMOJIS["scramble"],
        "min_players": 2,
        "desc": "Unscramble the letters into a word — first to type it wins the round.",
    },
}

FAST_SENTENCES = [
    "Cody brings the party to every Discord channel",
    "Fast fingers win the golden trophy tonight",
    "Never look back when the timer starts ticking",
    "Champions type clean without making a single typo",
    "Victory belongs to the quickest player in chat",
]

ANIMALS = [
    ("penguin", ["I wear a tuxedo every day", "I am a flightless bird from the Southern Hemisphere", "I love sliding on Antarctic ice"]),
    ("chameleon", ["I can move my eyes in two directions at once", "My tongue is longer than my body", "I change skin color to match my mood"]),
    ("octopus", ["I have three hearts and blue blood", "I have eight flexible arms", "I squirt ink to escape predators"]),
    ("cheetah", ["I cannot roar, I chirp instead", "I have black tear marks under my eyes", "I am the fastest land animal"]),
    ("platypus", ["I am a mammal that lays eggs", "I have a duck bill and a beaver tail", "I am native to eastern Australia"]),
]

FLAGS = [
    ("🇯🇵", "japan", "Island nation in East Asia known as the Land of the Rising Sun"),
    ("🇧🇷", "brazil", "Largest country in South America, famous for Carnival and football"),
    ("🇨🇦", "canada", "North American country with a red maple leaf on its flag"),
    ("🇮🇳", "india", "South Asian nation home to the Taj Mahal"),
    ("🇩🇪", "germany", "European nation famous for Berlin, Bavaria, and the Autobahn"),
    ("🇦🇺", "australia", "Country and continent home to kangaroos and koalas"),
    ("🇫🇷", "france", "European country known for the Eiffel Tower and Paris"),
    ("🇰🇷", "south korea", "East Asian country famous for Seoul and K-pop"),
]

SCRAMBLE_WORDS = [
    "discord", "victory", "champion", "diamond", "galaxy",
    "thunder", "phoenix", "mystery", "kingdom", "treasure",
]


class LobbyView(discord.ui.View):
    def __init__(self, cog: "Games", game_key: str, host: discord.Member, max_players: int):
        super().__init__(timeout=45)
        self.cog = cog
        self.game_key = game_key
        self.host = host
        self.max_players = max_players
        self.players: list[discord.Member] = [host]
        self.started = False

    def build_embed(self) -> CodyEmbed:
        info = GAMES_CATALOG[self.game_key]
        plist = "\n".join(f"{EMOJIS['arrow_white']} {p.mention}" for p in self.players)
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
                embed=CodyEmbed.warn("Host cannot leave — cancel or wait for timeout.", interaction.user),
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
        min_p = GAMES_CATALOG[self.game_key]["min_players"]
        if len(self.players) < min_p:
            return await interaction.response.send_message(
                embed=CodyEmbed.error(f"Need at least **{min_p}** players to start!", interaction.user),
                ephemeral=True,
            )
        self.started = True
        self.stop()
        await interaction.response.edit_message(embed=self.build_embed(), view=None)


class GameSelect(discord.ui.Select):
    def __init__(self, cog: "Games"):
        self.cog = cog
        options = [
            discord.SelectOption(
                label=info["name"],
                value=key,
                description=f"{info['min_players']}+ players • Command: {key}",
            )
            for key, info in GAMES_CATALOG.items()
        ]
        super().__init__(placeholder="Pick a game to open a lobby...", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        if not isinstance(interaction.channel, discord.TextChannel) or not isinstance(interaction.user, discord.Member):
            return
        game_key = self.values[0]
        await interaction.response.defer()
        await self.cog.open_lobby(interaction.channel, interaction.user, game_key)


class GamesHubView(discord.ui.View):
    def __init__(self, cog: "Games"):
        super().__init__(timeout=120)
        self.add_item(GameSelect(cog))


class RouletteKickSelect(discord.ui.Select):
    def __init__(self, shooter: discord.Member, targets: list[discord.Member]):
        self.shooter = shooter
        self.chosen_id: int | None = None
        options = [
            discord.SelectOption(label=t.display_name[:80], value=str(t.id))
            for t in targets[:25]
        ]
        super().__init__(placeholder="Pick a player to eliminate (10s)...", options=options)

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.shooter.id:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("Only the player holding the gun can shoot!", interaction.user),
                ephemeral=True,
            )
        self.chosen_id = int(self.values[0])
        self.view.stop()
        await interaction.response.defer()


class RouletteKickView(discord.ui.View):
    def __init__(self, shooter: discord.Member, targets: list[discord.Member]):
        super().__init__(timeout=10)
        self.select = RouletteKickSelect(shooter, targets)
        self.add_item(self.select)


class GrabChairView(discord.ui.View):
    def __init__(self, alive: list[discord.Member], seats: int):
        super().__init__(timeout=10)
        self.alive_ids = {m.id for m in alive}
        self.seats = seats
        self.seated: list[discord.Member] = []

    @discord.ui.button(label="Grab Chair!", style=discord.ButtonStyle.success)
    async def grab(self, interaction: discord.Interaction, _button: discord.ui.Button):
        if interaction.user.id not in self.alive_ids:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("You are not in this round!", interaction.user),
                ephemeral=True,
            )
        if any(m.id == interaction.user.id for m in self.seated):
            return await interaction.response.send_message(
                embed=CodyEmbed.warn("You already grabbed a chair!", interaction.user),
                ephemeral=True,
            )
        if len(self.seated) >= self.seats:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("All chairs are taken!", interaction.user),
                ephemeral=True,
            )
        self.seated.append(interaction.user)
        await interaction.response.send_message(
            embed=CodyEmbed.success(f"Seat **#{len(self.seated)}/{self.seats}** secured!", interaction.user),
            ephemeral=True,
        )
        if len(self.seated) >= self.seats:
            self.stop()


class FastClickView(discord.ui.View):
    def __init__(self, players: list[discord.Member]):
        super().__init__(timeout=12)
        self.player_ids = {p.id for p in players}
        self.winner: discord.Member | None = None

    @discord.ui.button(label="CLICK NOW!", style=discord.ButtonStyle.success)
    async def click_now(self, interaction: discord.Interaction, _button: discord.ui.Button):
        if interaction.user.id not in self.player_ids:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("You aren't in this lobby!", interaction.user),
                ephemeral=True,
            )
        if self.winner is not None:
            return await interaction.response.defer()
        self.winner = interaction.user
        self.stop()
        await interaction.response.defer()


class HotPotatoView(discord.ui.View):
    def __init__(self, alive: list[discord.Member], holder: discord.Member, timeout_sec: float):
        super().__init__(timeout=timeout_sec)
        self.alive = alive
        self.holder = holder

    @discord.ui.button(label="Pass Potato!", style=discord.ButtonStyle.danger)
    async def pass_potato(self, interaction: discord.Interaction, _button: discord.ui.Button):
        if interaction.user.id != self.holder.id:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("You aren't holding the potato!", interaction.user),
                ephemeral=True,
            )
        others = [m for m in self.alive if m.id != self.holder.id]
        if not others:
            return
        self.holder = random.choice(others)
        await interaction.response.edit_message(
            embed=CodyEmbed(
                style="gold",
                title=f"{EMOJIS['hotpotato']} Hot Potato",
                description=f"{EMOJIS['arrow_white']} {self.holder.mention} is holding the potato! Pass it quick!",
            ),
            view=self,
        )


class Games(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # In-memory game coins: user_id -> coins
        self.coins: dict[int, int] = {}
        self.active_channels: set[int] = set()

    def _max_players_for(self, guild: discord.Guild) -> int:
        # Premium server if guild owner has Cody Plus/Pro or server is boosted
        owner_tier = self.bot.get_user_tier(guild.owner_id) if guild.owner_id else 0
        if owner_tier >= 1 or guild.premium_tier >= 1:
            return 30
        return 15

    def _award_coins(self, winners: list[discord.Member], amount: int = 50) -> str:
        if not winners:
            return "No winner this round."
        for w in winners:
            self.coins[w.id] = self.coins.get(w.id, 0) + amount
        mentions = ", ".join(w.mention for w in winners)
        return f"{mentions} won **{amount}** {EMOJIS['game_coin']} coins!"

    def _hub_embed(self, author: discord.abc.User) -> CodyEmbed:
        lines = [
            "Challenge your friends! Pick a game in the menu (or use its command) — a lobby opens and everybody joins with the **Join** button.",
            f"**Players per game:** 30 ({EMOJIS['crown']} Premium server)",
            f"Winners earn {EMOJIS['game_coin']} coins!\n",
        ]
        for key, info in GAMES_CATALOG.items():
            lines.append(
                f"{info['emoji']} **{info['name']}** — `{key}` • {info['min_players']}+ players\n"
                f"-# {info['desc']}"
            )
        return CodyEmbed(
            style="gold",
            title="Games",
            description="\n".join(lines),
            user=author,
        )

    async def open_lobby(self, channel: discord.TextChannel, host: discord.Member, game_key: str):
        if channel.id in self.active_channels:
            return await channel.send(
                embed=CodyEmbed.warn("A game or lobby is already active in this channel!", host)
            )

        self.active_channels.add(channel.id)
        try:
            max_p = self._max_players_for(channel.guild)
            lobby = LobbyView(self, game_key, host, max_p)
            msg = await channel.send(embed=lobby.build_embed(), view=lobby)
            await lobby.wait()

            min_p = GAMES_CATALOG[game_key]["min_players"]
            if len(lobby.players) < min_p:
                await msg.edit(
                    embed=CodyEmbed.error(
                        f"Lobby closed — needed at least **{min_p}** players.",
                        host,
                    ),
                    view=None,
                )
                return

            await msg.edit(embed=lobby.build_embed(), view=None)
            await self._run_game(channel, game_key, lobby.players)
        finally:
            self.active_channels.discard(channel.id)

    async def _run_game(self, channel: discord.TextChannel, game_key: str, players: list[discord.Member]):
        if game_key == "roulette":
            await self._play_roulette(channel, players)
        elif game_key == "mafia":
            await self._play_mafia(channel, players)
        elif game_key == "chairs":
            await self._play_chairs(channel, players)
        elif game_key == "fastclick":
            await self._play_fastclick(channel, players)
        elif game_key == "fasttype":
            await self._play_fasttype(channel, players)
        elif game_key == "guessanimal":
            await self._play_guessanimal(channel, players)
        elif game_key == "guessname":
            await self._play_guessname(channel, players)
        elif game_key == "guessnumber":
            await self._play_guessnumber(channel, players)
        elif game_key == "hotpotato":
            await self._play_hotpotato(channel, players)
        elif game_key == "scramble":
            await self._play_scramble(channel, players)

    # --- 10 Game Engines ---

    async def _play_roulette(self, channel: discord.TextChannel, players: list[discord.Member]):
        alive = list(players)
        while len(alive) > 1:
            shooter = random.choice(alive)
            targets = [p for p in alive if p.id != shooter.id]
            view = RouletteKickView(shooter, targets)
            msg = await channel.send(
                content=shooter.mention,
                embed=CodyEmbed(
                    style="gold",
                    title=f"{EMOJIS['roulette']} Russian Roulette",
                    description=f"{EMOJIS['arrow_white']} {shooter.mention} got the gun! Pick a player within **10 seconds** or you're eliminated!",
                ),
                view=view,
            )
            await view.wait()
            await msg.edit(view=None)

            if view.select.chosen_id is None:
                alive.remove(shooter)
                await channel.send(
                    embed=CodyEmbed.warn(f"Too slow! {shooter.mention} was eliminated!")
                )
            else:
                victim = next((p for p in alive if p.id == view.select.chosen_id), None)
                if victim:
                    alive.remove(victim)
                    await channel.send(
                        embed=CodyEmbed.warn(f"{shooter.mention} eliminated {victim.mention}!")
                    )
            await asyncio.sleep(1.5)

        reward = self._award_coins(alive, 60)
        await channel.send(
            embed=CodyEmbed(
                style="gold",
                title=f"{EMOJIS['roulette']} Russian Roulette Winner!",
                description=f"{EMOJIS['arrow_white']} {reward}",
            )
        )

    async def _play_mafia(self, channel: discord.TextChannel, players: list[discord.Member]):
        alive = list(players)
        mafia_count = max(1, len(alive) // 4)
        mafia_ids = {m.id for m in random.sample(alive, mafia_count)}

        for p in alive:
            role_txt = "**MAFIA** — eliminate the town without getting voted out!" if p.id in mafia_ids else "**TOWN** — find and vote out the Mafia!"
            try:
                await p.send(
                    embed=CodyEmbed(
                        style="gold",
                        title=f"{EMOJIS['mafia']} Your Secret Mafia Role",
                        description=f"{EMOJIS['arrow_white']} You are {role_txt}",
                    )
                )
            except discord.Forbidden:
                pass

        await channel.send(
            embed=CodyEmbed(
                style="gold",
                title=f"{EM
