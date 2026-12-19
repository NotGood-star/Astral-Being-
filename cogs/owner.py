import re
import time
import discord
from discord.ext import commands
from config import EMOJIS, OWNER_IDS
from utils.embeds import CodyEmbed
from utils.prefix import VIP_USERS, get_vip_expiry, set_vip_user

_DURATION_RE = re.compile(r"(\d+)\s*([smhdw])", re.IGNORECASE)
_UNIT_SECONDS = {
    "s": 1,
    "m": 60,
    "h": 3600,
    "d": 86400,
    "w": 604800,
}


def parse_duration(raw: str) -> int | None:
    """Parse '0' (infinite) or strings like '30m', '2h', '7d', '1d12h'. Returns seconds or None if invalid."""
    cleaned = raw.strip().lower()
    if cleaned in {"0", "inf", "infinite", "perm", "permanent"}:
        return 0
    if cleaned.isdigit():
        return int(cleaned) * 60  # bare number = minutes

    total = 0
    matches = _DURATION_RE.findall(cleaned)
    if not matches:
        return None
    for amount, unit in matches:
        total += int(amount) * _UNIT_SECONDS[unit.lower()]
    return total if total > 0 else None


def format_duration(seconds: int) -> str:
    if seconds <= 0:
        return "Infinite (Permanent)"
    parts = []
    for label, unit_sec in [("d", 86400), ("h", 3600), ("m", 60), ("s", 1)]:
        if seconds >= unit_sec:
            val, seconds = divmod(seconds, unit_sec)
            parts.append(f"{val}{label}")
    return " ".join(parts) or "0s"


def parse_state(raw: str) -> bool | None:
    val = raw.strip().lower()
    if val in {"on", "true", "yes", "enable", "enabled", "add", "1"}:
        return True
    if val in {"off", "false", "no", "disable", "disabled", "remove", "rm", "0"}:
        return False
    return None


class OwnerCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_check(self, ctx: commands.Context) -> bool:
        return ctx.author.id in OWNER_IDS

    @commands.group(name="np", invoke_without_command=True)
    async def np_group(self, ctx: commands.Context):
        embed = CodyEmbed(
            title=f"{EMOJIS['vip']} No-Prefix Control",
            description=(
                f"{EMOJIS['arrow_white']} `.np add <user> <state> <time>`\n"
                f"{EMOJIS['arrow_white']} `np add <user> <state> <time>`\n"
                f"{EMOJIS['arrow_white']} `.np list` — View active VIP users\n\n"
                f"**State:** `on` / `off` (`true`/`false`, `1`/`0`)\n"
                f"**Time:** `0` = Infinite, or `30m`, `2h`, `7d`, `1d12h`"
            ),
            style="gold",
            user=ctx.author,
            footer_text="Owner Only • Prefix Command",
        )
        await ctx.reply(embed=embed, mention_author=False)

    @np_group.command(name="add")
    async def np_add(
        self,
        ctx: commands.Context,
        user: discord.User,
        state: str,
        duration: str = "0",
    ):
        parsed_state = parse_state(state)
        if parsed_state is None:
            return await ctx.reply(
                embed=CodyEmbed.error(
                    "Invalid state. Use `on` / `off` (or `true`/`false`, `1`/`0`).",
                    ctx.author,
                ),
                mention_author=False,
            )

        seconds = parse_duration(duration)
        if seconds is None:
            return await ctx.reply(
                embed=CodyEmbed.error(
                    "Invalid time. Use `0` for infinite, or formats like `30m`, `2h`, `7d`.",
                    ctx.author,
                ),
                mention_author=False,
            )

        set_vip_user(user.id, parsed_state, seconds)

        if parsed_state:
            dur_text = format_duration(seconds)
            expiry_line = (
                f"{EMOJIS['clock']} **Expires:** Never (Infinite)"
                if seconds == 0
                else f"{EMOJIS['clock']} **Expires:** <t:{int(time.time() + seconds)}:R>"
            )
            embed = CodyEmbed.success(
                f"{EMOJIS['vip']} **No-Prefix Enabled** for {user.mention} (`{user.id}`)\n"
                f"{EMOJIS['arrow_white']} **Duration:** `{dur_text}`\n"
                f"{expiry_line}",
                ctx.author,
            )
        else:
            embed = CodyEmbed.warn(
                f"{EMOJIS['cross']} **No-Prefix Disabled** for {user.mention} (`{user.id}`).",
                ctx.author,
            )

        await ctx.reply(embed=embed, mention_author=False)

    @np_group.command(name="list")
    async def np_list(self, ctx: commands.Context):
        active_lines = []
        for uid in list(VIP_USERS.keys()):
            active, expiry = get_vip_expiry(uid)
            if not active:
                continue
            exp_text = "Infinite" if expiry is None else f"<t:{int(expiry)}:R>"
            active_lines.append(f"{EMOJIS['bullet']} <@{uid}> (`{uid}`) — {exp_text}")

        desc = "\n".join(active_lines) if active_lines else "No temporary/VIP No-Prefix users right now."
        embed = CodyEmbed(
            title=f"{EMOJIS['vip']} Active No-Prefix Users",
            description=desc,
            style="gold",
            user=ctx.author,
        )
        await ctx.reply(embed=embed, mention_author=False)


async def setup(bot: commands.Bot):
    await bot.add_cog(OwnerCog(bot))
