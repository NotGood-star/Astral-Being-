import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed
from utils.prefix import CUSTOM_PREFIX, NORMAL_PREFIX, allows_noprefix


def _home_embed(user: discord.abc.User) -> CodyEmbed:
    vip_note = (
        f"{EMOJIS['tick']} **VIP No-Prefix:** Active (`help`, `si`, `i`, etc.)"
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
        value=f"{EMOJIS['bullet']} `help`, `si`, `i`, `lbi`, `lbm`\n{EMOJIS['bullet']} `userinfo`, `avatar`, resets",
        inline=True,
    )
    embed.add_field(name=f"{EMOJIS['games']} Games", value=f"{EMOJIS['bullet']} Coming soon", inline=True)
    embed.add_field(name=f"{EMOJIS['pepe']} Fun", value=f"{EMOJIS['bullet']} Coming soon", inline=True)
    return embed


def _category_embed(category: str, user: discord.abc.User) -> CodyEmbed:
    if category == "home":
        return _home_embed(user)
    if category == "utility":
        return CodyEmbed(
            title=f"{EMOJIS['bot_badge']} Utility Commands",
            description=(
                f"{EMOJIS['arrow_white']} **`help`** — Help menu\n"
                f"{EMOJIS['arrow_white']} **`si` / `serverinfo`** — Server stats\n"
                f"{EMOJIS['arrow_white']} **`i` / `/invite`** — Invite count\n"
                f"{EMOJIS['arrow_white']} **`lbi` / `lbm`** — Invite & message leaderboards\n"
                f"{EMOJIS['arrow_white']} **`userinfo` / `avatar`** — Member info & avatar\n"
                f"{EMOJIS['arrow_white']} **`rmi`, `ri`, `rsi`** — Reset invites\n"
                f"{EMOJIS['arrow_white']} **`rmm`, `rm`, `rsm`** — Reset messages"
            ),
            style="gold",
            user=user,
        )
    if category == "games":
        return CodyEmbed(title=f"{EMOJIS['games']} Games", description=f"{EMOJIS['clock']} Coming soon.", style="gold", user=user)
    return CodyEmbed(title=f"{EMOJIS['pepe']} Fun", description=f"{EMOJIS['clock']} Coming soon.", style="gold", user=user)


class HelpSelect(discord.ui.Select):
    def __init__(self, author_id: int):
        self.author_id = author_id
        options = [
            discord.SelectOption(label="Overview", value="home", emoji=discord.PartialEmoji.from_str(EMOJIS["crown"])),
            discord.SelectOption(label="Utility", value="utility", emoji=discord.PartialEmoji.from_str(EMOJIS["bot_badge"])),
            discord.SelectOption(label="Games", value="games", emoji=discord.PartialEmoji.from_str(EMOJIS["games"])),
            discord.SelectOption(label="Fun", value="fun", emoji=discord.PartialEmoji.from_str(EMOJIS["pepe"])),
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
