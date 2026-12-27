import datetime
import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS, OWNER_IDS
from utils.embeds import CodyEmbed

# IST timezone (UTC+5:30) so daily resets match India Standard Time
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

EVENT_DATES = [
    "2026-12-27",
    "2026-12-28",
    "2026-12-29",
    "2026-12-30",
    "2026-12-31",
    "2027-01-01",
]

REQ_INVITES = 3
REQ_MESSAGES = 300


def _today_key() -> str:
    return datetime.datetime.now(IST).strftime("%Y-%m-%d")


def _normalize_date(raw: str) -> str | None:
    s = raw.strip()
    if s in EVENT_DATES:
        return s
    # Shortcuts: "27" -> "2026-12-27", "1" or "01" -> "2027-01-01"
    for d in EVENT_DATES:
        if d.endswith(f"-{s.zfill(2)}"):
            return d
    return None


def _pretty_date(date_key: str) -> str:
    dt = datetime.datetime.strptime(date_key, "%Y-%m-%d")
    return dt.strftime("%d %b")


class AdventCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # {guild_id: {date_key: prize_text}}
        self.prizes: dict[int, dict[str, str]] = {}
        # {guild_id: {date_key: set(user_id)}}
        self.claimed: dict[int, dict[str, set[int]]] = {}

    def _get_user_invites(self, guild_id: int, user_id: int) -> int:
        inv_cog = self.bot.get_cog("InvitesCog")
        if inv_cog and hasattr(inv_cog, "stats"):
            s = inv_cog.stats.get(guild_id, {}).get(user_id, {})
            real = s.get("real", 0)
            rejoin = s.get("rejoin", 0)
            leaved = s.get("leaved", 0)
            return max(0, real + rejoin - leaved)
        return 0

    def _get_user_messages(self, guild_id: int, user_id: int) -> int:
        msg_cog = self.bot.get_cog("MessagesCog")
        if not msg_cog:
            return 0
        for attr in ("messages", "counts", "stats", "data"):
            store = getattr(msg_cog, attr, None)
            if isinstance(store, dict):
                val = store.get(guild_id, {}).get(user_id, 0)
                if isinstance(val, int):
                    return val
                if isinstance(val, dict):
                    return int(val.get("total", val.get("count", 0)))
        return 0

    def _build_calendar_embed(self, guild: discord.Guild, user: discord.abc.User) -> CodyEmbed:
        today = _today_key()
        dot = EMOJIS.get("mod_dot", "•")
        guild_prizes = self.prizes.get(guild.id, {})
        guild_claims = self.claimed.get(guild.id, {})

        lines = []
        for idx, d in enumerate(EVENT_DATES, start=1):
            label = _pretty_date(d)
            prize = guild_prizes.get(d, "*Not set yet*")
            already_claimed = user.id in guild_claims.get(d, set())

            if d < today:
                status = "✅ Claimed" if already_claimed else "🔒 Ended"
            elif d == today:
                status = "✅ Claimed" if already_claimed else "🎁 **TODAY — Claimable!**"
            else:
                status = "⏳ Locked"

            lines.append(f"> {dot} **Day {idx} ({label}):** {prize}\n> 　└ {status}")

        desc = (
            f"Claim your daily reward from **27 Dec** to **1 Jan**!\n"
            f"**Requirement:** `{REQ_INVITES}` Invites **OR** `{REQ_MESSAGES}` Messages.\n\n"
            + "\n".join(lines)
            + f"\n\n**How to claim:** `.claim` or `/claim`"
        )

        return CodyEmbed(
            title=f"{EMOJIS.get('crown', '🎄')} Advent Calendar (27 Dec – 1 Jan)",
            description=desc,
            style="gold",
            user=user,
            footer_text="Cody • Advent Calendar",
        )

    def _do_claim(self, guild: discord.Guild, user: discord.abc.User) -> CodyEmbed:
        today = _today_key()
        if today not in EVENT_DATES:
            return CodyEmbed.warn(
                f"Today (`{_pretty_date(today)}`) is outside the Advent Calendar window (**27 Dec – 1 Jan**).",
                user,
            )

        prize = self.prizes.get(guild.id, {}).get(today)
        if not prize:
            return CodyEmbed.warn(
                f"No prize has been set for **{_pretty_date(today)}** yet. Ask a staff member to run `.add prizes`.",
                user,
            )

        day_claims = self.claimed.setdefault(guild.id, {}).setdefault(today, set())
        if user.id in day_claims:
            return CodyEmbed.warn(f"You already claimed the prize for **{_pretty_date(today)}**!", user)

        invites = self._get_user_invites(guild.id, user.id)
        messages = self._get_user_messages(guild.id, user.id)

        if invites < REQ_INVITES and messages < REQ_MESSAGES:
            dot = EMOJIS.get("mod_dot", "•")
            return CodyEmbed.error(
                f"You need **{REQ_INVITES} Invites** OR **{REQ_MESSAGES} Messages** to claim today's prize.\n"
                f"> {dot} **Your Invites:** `{invites}/{REQ_INVITES}`\n"
                f"> {dot} **Your Messages:** `{messages}/{REQ_MESSAGES}`",
                user,
            )

        day_claims.add(user.id)
        dot = EMOJIS.get("mod_dot", "•")
        return CodyEmbed(
            title=f"{EMOJIS.get('crown', '🎉')} Advent Prize Claimed!",
            description=(
                f"> {dot} **Day:** {_pretty_date(today)}\n"
                f"> {dot} **Prize:** **{prize}**\n"
                f"> {dot} **Claimed By:** {user.mention}\n"
                f"> {dot} **Stats:** `{invites}` invites • `{messages}` messages\n\n"
                f"Staff can now hand out your reward!"
            ),
            style="gold",
            user=user,
            footer_text="Cody • Advent Calendar",
        )

    # ---------------- .adcal / adcal ---------------- #

    @commands.command(name="adcal", aliases=["advent", "adevent"], help="Show the Advent Calendar (27 Dec – 1 Jan).")
    @commands.guild_only()
    async def adcal_prefix(self, ctx: commands.Context):
        await ctx.reply(embed=self._build_calendar_embed(ctx.guild, ctx.author), mention_author=False)

    # ---------------- /adevent cal ---------------- #

    adevent_group = app_commands.Group(name="adevent", description="Advent Calendar commands")

    @adevent_group.command(name="cal", description="Show the Advent Calendar (27 Dec – 1 Jan)")
    @app_commands.guild_only()
    async def adevent_cal_slash(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=self._build_calendar_embed(interaction.guild, interaction.user))

    # ---------------- .add prizes <day> <prize> ---------------- #

    @commands.group(name="add", invoke_without_command=True)
    @commands.guild_only()
    async def add_group(self, ctx: commands.Context):
        await ctx.reply(
            embed=CodyEmbed.warn("Usage: `.add prizes <day> <prize>` (e.g. `.add prizes 27 Nitro Basic`)", ctx.author),
            mention_author=False,
        )

    @add_group.command(name="prizes", aliases=["prize"], help="Set an Advent Calendar prize for a day.")
    @commands.guild_only()
    async def add_prizes_prefix(self, ctx: commands.Context, day: str, *, prize: str):
        if ctx.author.id not in OWNER_IDS and not ctx.author.guild_permissions.manage_guild:
            return await ctx.reply(
                embed=CodyEmbed.error("You need `Manage Server` permission to set prizes.", ctx.author),
                mention_author=False,
            )

        date_key = _normalize_date(day)
        if not date_key:
            return await ctx.reply(
                embed=CodyEmbed.error("Invalid day. Use `27`, `28`, `29`, `30`, `31`, `1` (or `YYYY-MM-DD`).", ctx.author),
                mention_author=False,
            )

        self.prizes.setdefault(ctx.guild.id, {})[date_key] = prize
        dot = EMOJIS.get("mod_dot", "•")
        await ctx.reply(
            embed=CodyEmbed(
                title=f"{dot} Advent Prize Added",
                description=f"> {dot} **Date:** {_pretty_date(date_key)}\n> {dot} **Prize:** **{prize}**",
                style="gold",
                user=ctx.author,
                footer_text="Cody • Advent Calendar",
            ),
            mention_author=False,
        )

    # ---------------- .claim / /claim ---------------- #

    @commands.command(name="claim", help="Claim today's Advent Calendar prize (3 inv or 300 msg).")
    @commands.guild_only()
    async def claim_prefix(self, ctx: commands.Context):
        await ctx.reply(embed=self._do_claim(ctx.guild, ctx.author), mention_author=False)

    @app_commands.command(name="claim", description="Claim today's Advent Calendar prize (3 invites or 300 messages)")
    @app_commands.guild_only()
    async def claim_slash(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=self._do_claim(interaction.guild, interaction.user))


async def setup(bot: commands.Bot):
    await bot.add_cog(AdventCog(bot))
