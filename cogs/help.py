import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed
from utils.prefix import CUSTOM_PREFIX, NORMAL_PREFIX


def _home_embed(user: discord.abc.User) -> CodyEmbed:
    embed = CodyEmbed(
        title=f"{EMOJIS['crown']} Cody — Help Menu",
        description=(
            f"Welcome {user.mention}! Every command is available via **`/`** (and `.` where supported).\n\n"
            f"**Prefixes**\n"
            f"{EMOJIS['arrow_white']} Normal: `{NORMAL_PREFIX}`\n"
            f"{EMOJIS['arrow_white']} Custom: `{CUSTOM_PREFIX}`\n"
        ),
        style="gold",
        user=user,
        footer_text="Cody • All commands listed",
    )
    embed.add_field(
        name=f"{EMOJIS['bot_badge']} Utility",
        value=(
            f"{EMOJIS['bullet']} `/help`, `/serverinfo`, `/invite`, `/messages`\n"
            f"{EMOJIS['bullet']} `/lbi`, `/lbm`, `/userinfo`, `/avatar`\n"
            f"{EMOJIS['bullet']} `/rmi`, `/ri`, `/rsi`, `/rmm`, `/rm`, `/rsm`"
        ),
        inline=False,
    )
    embed.add_field(
        name=f"{EMOJIS['games']} Fun & Social",
        value=(
            f"{EMOJIS['bullet']} `/crush`, `/propose`, `/marry`, `/divorce`, `/loveship`"
        ),
        inline=False,
    )
    embed.add_field(
        name=f"{EMOJIS['vip']} Owner (Prefix Only)",
        value=f"{EMOJIS['bullet']} `.np add <user> <state> <time>`, `.np list`",
        inline=False,
    )
    return embed


def _category_embed(category: str, user: discord.abc.User) -> CodyEmbed:
    if category == "home":
        return _home_embed(user)

    if category == "utility":
        return CodyEmbed(
            title=f"{EMOJIS['bot_badge']} Utility Commands",
            description=(
                f"{EMOJIS['arrow_white']} **`/help`** — Interactive help menu\n"
                f"{EMOJIS['arrow_white']} **`/serverinfo`** (`.si`) — Server stats\n"
                f"{EMOJIS['arrow_white']} **`/invite`** (`.i`) — Invite count\n"
                f"{EMOJIS['arrow_white']} **`/messages`** (`.m`) — Message count\n"
                f"{EMOJIS['arrow_white']} **`/lbi`** (`.lbi`) — Invite leaderboard\n"
                f"{EMOJIS['arrow_white']} **`/lbm`** (`.lbm`) — Message leaderboard\n"
                f"{EMOJIS['arrow_white']} **`/userinfo`** (`.ui`) — Member info\n"
                f"{EMOJIS['arrow_white']} **`/avatar`** (`.av`) — User avatar\n"
                f"{EMOJIS['arrow_white']} **`/rmi`**, **`/ri`**, **`/rsi`** — Reset invites\n"
                f"{EMOJIS['arrow_white']} **`/rmm`**, **`/rm`**, **`/rsm`** — Reset messages"
            ),
            style="gold",
            user=user,
        )

    if category == "fun":
        return CodyEmbed(
            title=f"{EMOJIS['pepe']} Fun & Social Commands",
            description=(
                f"{EMOJIS['arrow_white']} **`/crush`** — Add or remove your crush\n"
                f"{EMOJIS['arrow_white']} **`/propose`** — Propose to a member\n"
                f"{EMOJIS['arrow_white']} **`/marry`** — Marry a member\n"
                f"{EMOJIS['arrow_white']} **`/divorce`** — Divorce your partner\n"
                f"{EMOJIS['arrow_white']} **`/loveship`** — Love compatibility check"
            ),
            style="gold",
            user=user,
        )

    return CodyEmbed(
        title=f"{EMOJIS['vip']} Owner Commands (Prefix Only)",
        description=(
            f"{EMOJIS['arrow_white']} **`.np add <user> <state> <time>`** — Toggle VIP (`0` = infinite)\n"
            f"{EMOJIS['arrow_white']} **`.np list`** — List active VIP entries"
        ),
        style="gold",
        user=user,
    )


class HelpSelect(discord.ui.Select):
    def __init__(self, author_id: int):
        self.author_id = author_id
        options = [
            discord.SelectOption(label="Overview", value="home", emoji=discord.PartialEmoji.from_str(EMOJIS["crown"])),
            discord.SelectOption(label="Utility", value="utility", emoji=discord.PartialEmoji.from_str(EMOJIS["bot_badge"])),
            discord.SelectOption(label="Fun & Social", value="fun", emoji=discord.PartialEmoji.from_str(EMOJIS["pepe"])),
            discord.SelectOption(label="Owner", value="owner", emoji=discord.PartialEmoji.from_str(EMOJIS["vip"])),
        ]
        super().__init__(placeholder="Choose a category...", options=options)

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.author_id:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("Only the command author can use this menu.", interaction.user),
                ephemeral=True,
            )
        await interaction.response.edit_message(embed=_category_embed(self.values[0], interaction.user), view=self.view)


class HelpView(discord.ui.View):
    def __init__(self, author_id: int, timeout: float = 120):
        super().__init__(timeout=timeout)
        self.add_item(HelpSelect(author_id))


class HelpCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="help", aliases=["h"])
    async def help_prefix(self, ctx: commands.Context):
        await ctx.reply(embed=_home_embed(ctx.author), view=HelpView(ctx.author.id), mention_author=False)

    @app_commands.command(name="help", description="Show Cody's interactive help menu")
    async def help_slash(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=_home_embed(interaction.user), view=HelpView(interaction.user.id))


async def setup(bot: commands.Bot):
    await bot.add_cog(HelpCog(bot))
