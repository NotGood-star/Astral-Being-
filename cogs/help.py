import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed
from utils.prefix import CUSTOM_PREFIX, NORMAL_PREFIX

CATEGORIES: dict[str, tuple[str, str, list[str]]] = {
    "utility": (
        "Utility",
        "bot_badge",
        [
            "`/help` (`.help [context]`) — Interactive menu or lookup",
            "`/serverinfo` (`.si`) — Server stats, boosts & channels",
            "`/invite` (`.i [member]`) — Invite count",
            "`/messages` (`.m [member]`) — Message count",
            "`/lbi` (`.lbi`) — Invite leaderboard",
            "`/lbm` (`.lbm`) — Message leaderboard",
            "`/userinfo` (`.ui [member]`) — Member details & roles",
            "`/avatar` (`.av [user]`) — Full-size avatar",
            "`/rmi`, `/ri`, `/rsi` — Reset invites",
            "`/rmm`, `/rm`, `/rsm` — Reset messages",
        ],
    ),
    "fun": (
        "Fun & Social",
        "pepe",
        [
            "`/crush` (`.crush add/remove`) — Manage your crush",
            "`/propose` (`.propose <member>`) — Send a proposal",
            "`/marry` (`.marry <member>`) — Marry a member",
            "`/divorce` (`.divorce`) — End current marriage",
            "`/loveship` (`.loveship <u1> [u2]`) — Compatibility meter",
        ],
    ),
    "owner": (
        "Owner (Prefix Only)",
        "vip",
        [
            "`.np add <user> <state> <time>` — Toggle VIP (`0` = infinite)",
            "`.np list` — View active VIP entries",
        ],
    ),
}


def _find_command_help(bot: commands.Bot, query: str) -> CodyEmbed | None:
    key = query.strip().lstrip("/.").lower()
    if key in CATEGORIES:
        return _category_embed(key, bot.user)

    cmd = bot.get_command(key)
    if not cmd:
        return None

    aliases = ", ".join(f"`{a}`" for a in cmd.aliases) or "None"
    sig = f"{CUSTOM_PREFIX}{cmd.qualified_name} {cmd.signature}".strip()
    return CodyEmbed(
        title=f"{EMOJIS['bot_badge']} Command: `{cmd.qualified_name}`",
        description=(
            f"> {EMOJIS['arrow_white']} **Usage:** `{sig}`\n"
            f"> {EMOJIS['bullet']} **Aliases:** {aliases}\n"
            f"> {EMOJIS['bullet']} **Cog:** `{cmd.cog_name or 'Core'}`"
        ),
        style="gold",
        footer_text="Cody • Command Reference",
    )


def _home_embed(bot: commands.Bot, user: discord.abc.User) -> CodyEmbed:
    total_cmds = len({c.qualified_name for c in bot.commands})
    category_lines = "\n".join(
        f"> {EMOJIS[icon]} `»` **{label}**"
        for label, icon, _ in CATEGORIES.values()
    )
    embed = CodyEmbed(
        title=f"{EMOJIS['crown']} Hey, I'm **Cody**",
        description=(
            f"- **Prefixes:** `{NORMAL_PREFIX}` (slash) & `{CUSTOM_PREFIX}` (custom)\n"
            f"- **Type `.help [context]` for more**\n"
            f"- **Loaded commands:** `{total_cmds}`\n\n"
            f"{category_lines}\n\n"
            f"**__Pro Tip__**\n"
            f"Jump straight to any module or command with `.help si` or `/help query:fun`.\n"
            f"-# Powered By Cody Devs"
        ),
        style="gold",
        user=user,
        footer_text="Cody • Select a category below",
    )
    return embed


def _category_embed(category: str, user: discord.abc.User | None) -> CodyEmbed:
    label, icon, lines = CATEGORIES[category]
    return CodyEmbed(
        title=f"{EMOJIS[icon]} {label}",
        description="\n".join(f"> {EMOJIS['arrow_white']} {line}" for line in lines),
        style="gold",
        user=user,
        footer_text="Cody • Use the dropdown to return",
    )


class HelpSelect(discord.ui.Select):
    def __init__(self, bot: commands.Bot, author_id: int):
        self.bot = bot
        self.author_id = author_id
        options = [
            discord.SelectOption(label="Overview", value="home", emoji=discord.PartialEmoji.from_str(EMOJIS["crown"])),
            *[
                discord.SelectOption(label=label, value=key, emoji=discord.PartialEmoji.from_str(EMOJIS[icon]))
                for key, (label, icon, _) in CATEGORIES.items()
            ],
        ]
        super().__init__(placeholder="Choose a category...", options=options)

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.author_id:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("Only the command author can use this menu.", interaction.user),
                ephemeral=True,
            )
        embed = _home_embed(self.bot, interaction.user) if self.values[0] == "home" else _category_embed(self.values[0], interaction.user)
        await interaction.response.edit_message(embed=embed, view=self.view)


class HelpView(discord.ui.View):
    def __init__(self, bot: commands.Bot, author_id: int, timeout: float = 120):
        super().__init__(timeout=timeout)
        self.add_item(HelpSelect(bot, author_id))


class HelpCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="help", aliases=["h"])
    async def help_prefix(self, ctx: commands.Context, *, context: str | None = None):
        if context:
            detail = _find_command_help(self.bot, context)
            if detail:
                return await ctx.reply(embed=detail, mention_author=False)
        await ctx.reply(embed=_home_embed(self.bot, ctx.author), view=HelpView(self.bot, ctx.author.id), mention_author=False)

    @app_commands.command(name="help", description="Show Cody's help menu or look up a category/command")
    @app_commands.describe(query="Optional category (utility, fun, owner) or command name")
    async def help_slash(self, interaction: discord.Interaction, query: str | None = None):
        if query:
            detail = _find_command_help(self.bot, query)
            if detail:
                return await interaction.response.send_message(embed=detail)
        await interaction.response.send_message(embed=_home_embed(self.bot, interaction.user), view=HelpView(self.bot, interaction.user.id))


async def setup(bot: commands.Bot):
    await bot.add_cog(HelpCog(bot))
