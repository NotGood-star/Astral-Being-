import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed
from .base import GamesManager
from . import (
    roulette,
    mafia,
    chairs,
    fastclick,
    fasttype,
    guessanimal,
    guessname,
    guessnumber,
    hotpotato,
    scramble,
)

GAME_MODULES = (
    roulette,
    mafia,
    chairs,
    fastclick,
    fasttype,
    guessanimal,
    guessname,
    guessnumber,
    hotpotato,
    scramble,
)


class GameSelect(discord.ui.Select):
    def __init__(self, manager: GamesManager):
        self.manager = manager
        options = [
            discord.SelectOption(
                label=info["name"],
                value=key,
                description=f"{info['min_players']}+ players • Command: {key}",
            )
            for key, info in manager.games_meta.items()
        ]
        super().__init__(placeholder="Pick a game to open a lobby...", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        if not isinstance(interaction.channel, discord.TextChannel) or not isinstance(interaction.user, discord.Member):
            return
        await interaction.response.defer()
        await self.manager.open_lobby(interaction.channel, interaction.user, self.values[0])


class GamesHubView(discord.ui.View):
    def __init__(self, manager: GamesManager):
        super().__init__(timeout=120)
        self.add_item(GameSelect(manager))


class GamesCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.manager = GamesManager(bot)
        for mod in GAME_MODULES:
            mod.register(self.manager)

    @app_commands.command(name="games", description="Open the Cody multiplayer Games menu")
    async def games_slash(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            embed=self.manager.hub_embed(interaction.user),
            view=GamesHubView(self.manager),
        )

    @commands.command(name="games", aliases=["game"])
    @commands.guild_only()
    async def games_prefix(self, ctx: commands.Context):
        await ctx.send(embed=self.manager.hub_embed(ctx.author), view=GamesHubView(self.manager))

    @app_commands.command(name="gamecoins", description="Check your in-memory game coins")
    async def gamecoins_slash(self, interaction: discord.Interaction, user: discord.User | None = None):
        target = user or interaction.user
        bal = self.manager.coins.get(target.id, 0)
        await interaction.response.send_message(
            embed=CodyEmbed(
                style="gold",
                title=f"{EMOJIS['game_coin']} Game Coins",
                description=f"{EMOJIS['dot']} **{target.display_name}** has **{bal}** {EMOJIS['game_coin']} coins.",
                user=interaction.user,
            )
        )

    @commands.command(name="gamecoins", aliases=["gcoins"])
    async def gamecoins_prefix(self, ctx: commands.Context, user: discord.User | None = None):
        target = user or ctx.author
        bal = self.manager.coins.get(target.id, 0)
        await ctx.send(
            embed=CodyEmbed(
                style="gold",
                title=f"{EMOJIS['game_coin']} Game Coins",
                description=f"{EMOJIS['dot']} **{target.display_name}** has **{bal}** {EMOJIS['game_coin']} coins.",
                user=ctx.author,
            )
        )


def _bind_registered_game_commands():
    temp = GamesManager(None)
    for mod in GAME_MODULES:
        mod.register(temp)

    for key, info in temp.games_meta.items():
        def make_prefix(g_key: str):
            @commands.command(name=g_key)
            @commands.guild_only()
            async def _p(self: GamesCog, ctx: commands.Context):
                await self.manager.open_lobby(ctx.channel, ctx.author, g_key)
            return _p

        def make_slash(g_key: str, g_name: str):
            @app_commands.command(name=g_key, description=f"Open a {g_name} lobby")
            async def _s(self: GamesCog, interaction: discord.Interaction):
                if not isinstance(interaction.channel, discord.TextChannel) or not isinstance(interaction.user, discord.Member):
                    return await interaction.response.send_message(
                        embed=CodyEmbed.error("Run this inside a server text channel.", interaction.user),
                        ephemeral=True,
                    )
                await interaction.response.send_message(
                    embed=CodyEmbed.success(f"Opening **{g_name}** lobby!", interaction.user),
                    ephemeral=True,
                )
                await self.manager.open_lobby(interaction.channel, interaction.user, g_key)
            return _s

        setattr(GamesCog, f"cmd_{key}_prefix", make_prefix(key))
        setattr(GamesCog, f"cmd_{key}_slash", make_slash(key, info["name"]))


_bind_registered_game_commands()


async def setup(bot):
    await bot.add_cog(GamesCog(bot))
  
