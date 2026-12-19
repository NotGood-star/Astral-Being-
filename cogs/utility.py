import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed
from utils.prefix import CUSTOM_PREFIX, NORMAL_PREFIX, allows_noprefix


def _build_home_embed(user: discord.abc.User) -> CodyEmbed:
    vip_note = (
        f"{EMOJIS['tick']} **VIP No-Prefix:** Active (`help`)"
        if allows_noprefix(user.id)
        else f"{EMOJIS['bullet']} **VIP No-Prefix:** Locked"
    )
    embed = CodyEmbed(
        title=f"{EMOJIS['crown']} Cody — Help Menu",
        description=(
            f"Welcome {user.mention}! Select a category from the dropdown below.\n\n"
            f"**Prefixes**\n"
            f"{EMOJIS['arrow_white']} Normal: `{NORMAL_PREFIX}` (e.g. `/help`)\n"
            f"{EMOJIS['arrow_white']} Custom: `{CUSTOM_PREFIX}` (e.g. `.help`)\n"
            f"{EMOJIS['arrow_white']} {vip_note}\n"
        ),
        style="gold",
        user=user,
        footer_text="Cody • Use the dropdown to browse commands",
    )
    embed.add_field(
        name=f"{EMOJIS['bot_badge']} Utility",
        value=f"{EMOJIS['bullet']} `help` — Show this menu",
        inline=True,
    )
    embed.add_field(
        name=f"{EMOJIS['games']} Games",
        value=f"{EMOJIS['bullet']} Coming soon",
        inline=True,
    )
    embed.add_field(
        name=f"{EMOJIS['pepe']} Fun",
        value=f"{EMOJIS['bullet']} Coming soon",
        inline=True,
    )
    return embed


def _build_category_embed(category: str, user: discord.abc.User) -> CodyEmbed:
    if category == "home":
        return _build_home_embed(user)

    if category == "utility":
        return CodyEmbed(
            title=f"{EMOJIS['bot_badge']} Utility Commands",
            description=(
                f"{EMOJIS['arrow_white']} **`help`** — Opens the interactive help menu.\n"
                f"{EMOJIS['bullet']} Works with `/help`, `.help`, or `help` (VIP)."
            ),
            style="gold",
            user=user,
            footer_text="Cody • Utility",
        )

    if category == "games":
        return CodyEmbed(
            title=f"{EMOJIS['games']} Games Commands",
            description=(
                f"{EMOJIS['clock']} No games added yet.\n"
                f"{EMOJIS['bullet']} We'll add them one by one cleanly."
            ),
            style="gold",
            user=user,
            footer_text="Cody • Games",
        )

    return CodyEmbed(
        title=f"{EMOJIS['pepe']} Fun Commands",
        description=(
            f"{EMOJIS['clock']} Fun commands coming soon.\n"
            f"{EMOJIS['bullet']} Stay tuned!"
        ),
        style="gold",
        user=user,
        footer_text="Cody • Fun",
    )


class HelpSelect(discord.ui.Select):
    def __init__(self, author_id: int):
        self.author_id = author_id
        options = [
            discord.SelectOption(
                label="Overview",
                value="home",
                description="Bot prefixes and module summary",
                emoji=discord.PartialEmoji.from_str(EMOJIS["crown"]),
            ),
            discord.SelectOption(
                label="Utility",
                value="utility",
                description="Core bot commands",
                emoji=discord.PartialEmoji.from_str(EMOJIS["bot_badge"]),
            ),
            discord.SelectOption(
                label="Games",
                value="games",
                description="Multiplayer & mini-games",
                emoji=discord.PartialEmoji.from_str(EMOJIS["games"]),
            ),
            discord.SelectOption(
                label="Fun",
                value="fun",
                description="Casual & social commands",
                emoji=discord.PartialEmoji.from_str(EMOJIS["pepe"]),
            ),
        ]
        super().__init__(
            placeholder="Choose a command category...",
            min_values=1,
            max_values=1,
            options=options,
        )

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.author_id:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("Only the person who ran `help` can use this menu.", interaction.user),
                ephemeral=True,
            )
        embed = _build_category_embed(self.values[0], interaction.user)
        await interaction.response.edit_message(embed=embed, view=self.view)


class HelpView(discord.ui.View):
    def __init__(self, author_id: int, timeout: float = 120):
        super().__init__(timeout=timeout)
        self.add_item(HelpSelect(author_id))

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True


class UtilityCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="help", aliases=["h"])
    async def help_prefix(self, ctx: commands.Context):
        embed = _build_home_embed(ctx.author)
        view = HelpView(ctx.author.id)
        await ctx.reply(embed=embed, view=view, mention_author=False)

    @app_commands.command(name="help", description="Show Cody's interactive help menu")
    async def help_slash(self, interaction: discord.Interaction):
        embed = _build_home_embed(interaction.user)
        view = HelpView(interaction.user.id)
        await interaction.response.send_message(embed=embed, view=view)


async def setup(bot: commands.Bot):
    await bot.add_cog(UtilityCog(bot))
