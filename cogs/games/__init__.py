import importlib
from pathlib import Path
import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed
from .base import GamesManager


def _load_game_modules(manager: GamesManager):
    games_dir = Path(__file__).parent
    for file_path in sorted(games_dir.glob("*.py")):
        stem = file_path.stem
        if stem.startswith("_") or stem == "base":
            continue
        mod = importlib.import_module(f"{__package__}.{stem}")
        if hasattr(mod, "register") and callable(mod.register):
            mod.register(manager)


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
        super().__init__(
            placeholder="Pick a game to open a lobby...",
            min_values=1,
            max_values=1,
            options=options,
        )

    async def callback(self, interaction: discord.Interaction):
        if not isinstance(interaction.channel, discord.TextChannel) or not isinstance(
            interaction.user, discord.Member
        ):
            return
        await interaction.response.defer()
        await self.manager.open_lobby(interaction.channel, interaction.user, self.values[0])


class GamesHubView(discord.ui.View):
    def __init__(self, manager: GamesManager):
        super().__init__(timeout=120)
        self.add_item(GameSelect(manager))


class GamesCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.manager = GamesManager(bot)
        _load_game_modules(self.manager)
        self._dynamic_prefix_names: list[str] = []
        self._dynamic_slash_names: list[str] = []

    def _make_prefix_runner(self, game_key: str):
        async def _runner(ctx: commands.Context):
            if (
                not ctx.guild
                or not isinstance(ctx.channel, discord.TextChannel)
                or not isinstance(ctx.author, discord.Member)
            ):
                return await ctx.send(
                    embed=CodyEmbed.error("Run this inside a server text channel.", ctx.author)
                )
            await self.manager.open_lobby(ctx.channel, ctx.author, game_key)

        return _runner

    def _make_slash_runner(self, game_key: str, game_name: str):
        async def _runner(interaction: discord.Interaction):
            if not isinstance(interaction.channel, discord.TextChannel) or not isinstance(
                interaction.user, discord.Member
            ):
                return await interaction.response.send_message(
                    embed=CodyEmbed.error("Run this inside a server text channel.", interaction.user),
                    ephemeral=True,
                )
            await interaction.response.send_message(
                embed=CodyEmbed.success(f"Opening **{game_name}** lobby!", interaction.user),
                ephemeral=True,
            )
            await self.manager.open_lobby(interaction.channel, interaction.user, game_key)

        return _runner

    async def cog_load(self):
        for key, info in self.manager.games_meta.items():
            if not self.bot.get_command(key):
                p_cmd = commands.Command(self._make_prefix_runner(key), name=key)
                self.bot.add_command(p_cmd)
                self._dynamic_prefix_names.append(key)

            if not self.bot.tree.get_command(key):
                s_cmd = app_commands.Command(
                    name=key,
                    description=f"Open a {info['name']} lobby",
                    callback=self._make_slash_runner(key, info["name"]),
                )
                self.bot.tree.add_command(s_cmd)
                self._dynamic_slash_names.append(key)

    async def cog_unload(self):
        for name in self._dynamic_prefix_names:
            self.bot.remove_command(name)
        for name in self._dynamic_slash_names:
            self.bot.tree.remove_command(name)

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
    @app_commands.describe(user="Target user (defaults to you)")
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


async def setup(bot: commands.Bot):
    await bot.add_cog(GamesCog(bot))
            
