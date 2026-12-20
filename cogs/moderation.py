import datetime
import re
import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS, OWNER_IDS
from utils.embeds import CodyEmbed

_TIME_RE = re.compile(r"^(\d+)([smhd])$", re.IGNORECASE)
_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}


def _parse_duration(raw: str | None, default: int = 600) -> int | None:
    if not raw:
        return default
    m = _TIME_RE.match(raw.strip())
    if not m:
        return None
    return int(m.group(1)) * _UNITS[m.group(2).lower()]


def _can_target(actor: discord.Member, target: discord.Member) -> str | None:
    if target.id == actor.id:
        return "You cannot moderate yourself."
    if target.id == actor.guild.owner_id:
        return "You cannot moderate the server owner."
    if actor.id not in OWNER_IDS and actor.id != actor.guild.owner_id:
        if target.top_role >= actor.top_role:
            return "That member has a higher or equal role than you."
    return None


async def _get_or_create_jail_role(guild: discord.Guild) -> discord.Role:
    role = discord.utils.get(guild.roles, name="Jailed")
    if role is None:
        role = await guild.create_role(
            name="Jailed",
            color=discord.Color.dark_gray(),
            reason="Cody auto-created Jailed role",
        )
        for ch in guild.channels:
            try:
                await ch.set_permissions(role, send_messages=False, speak=False, add_reactions=False)
            except discord.Forbidden:
                pass
    return role


class ModerationCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # In-memory backup of removed role IDs: {guild_id: {user_id: [role_ids]}}
        self._jailed_roles: dict[int, dict[int, list[int]]] = {}

    def _action_embed(
        self,
        emoji_key: str,
        action: str,
        target: discord.abc.User,
        mod: discord.abc.User,
        reason: str,
        extra: str | None = None,
    ) -> CodyEmbed:
        lines = [
            f"> {EMOJIS['arrow_white']} **Member:** {target.mention} (`{target.id}`)",
            f"> {EMOJIS['arrow_white']} **Moderator:** {mod.mention}",
        ]
        if extra:
            lines.append(f"> {EMOJIS['clock']} **Duration:** {extra}")
        lines.append(f"> {EMOJIS['bullet']} **Reason:** {reason}")
        return CodyEmbed(
            title=f"{EMOJIS[emoji_key]} {action}",
            description="\n".join(lines),
            style="gold",
            user=mod,
            footer_text="Cody • Moderation",
        )

    # ---------------- Ban ---------------- #

    async def _do_ban(self, guild: discord.Guild, mod: discord.Member, member: discord.Member, reason: str):
        err = _can_target(mod, member)
        if err:
            return CodyEmbed.error(err, mod)
        try:
            await member.ban(reason=f"{mod}: {reason}")
        except discord.Forbidden:
            return CodyEmbed.error("I don't have permission to ban that member.", mod)
        return self._action_embed("ban", "Member Banned", member, mod, reason)

    @commands.command(name="ban")
    @commands.guild_only()
    @commands.has_permissions(ban_members=True)
    async def ban_prefix(self, ctx: commands.Context, member: discord.Member, *, reason: str = "No reason provided"):
        await ctx.reply(embed=await self._do_ban(ctx.guild, ctx.author, member, reason), mention_author=False)

    @app_commands.command(name="ban", description="Ban a member from the server")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(ban_members=True)
    async def ban_slash(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        await interaction.response.send_message(embed=await self._do_ban(interaction.guild, interaction.user, member, reason))

    # ---------------- Kick ---------------- #

    async def _do_kick(self, guild: discord.Guild, mod: discord.Member, member: discord.Member, reason: str):
        err = _can_target(mod, member)
        if err:
            return CodyEmbed.error(err, mod)
        try:
            await member.kick(reason=f"{mod}: {reason}")
        except discord.Forbidden:
            return CodyEmbed.error("I don't have permission to kick that member.", mod)
        return self._action_embed("kick", "Member Kicked", member, mod, reason)

    @commands.command(name="kick")
    @commands.guild_only()
    @commands.has_permissions(kick_members=True)
    async def kick_prefix(self, ctx: commands.Context, member: discord.Member, *, reason: str = "No reason provided"):
        await ctx.reply(embed=await self._do_kick(ctx.guild, ctx.author, member, reason), mention_author=False)

    @app_commands.command(name="kick", description="Kick a member from the server")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(kick_members=True)
    async def kick_slash(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        await interaction.response.send_message(embed=await self._do_kick(interaction.guild, interaction.user, member, reason))

    # ---------------- Mute / Timeout ---------------- #

    async def _do_timeout(
        self,
        emoji_key: str,
        label: str,
        mod: discord.Member,
        member: discord.Member,
        duration: str | None,
        reason: str,
    ):
        err = _can_target(mod, member)
        if err:
            return CodyEmbed.error(err, mod)
        secs = _parse_duration(duration, default=600)
        if secs is None or secs <= 0 or secs > 2419200:
            return CodyEmbed.error("Invalid duration. Use e.g. `30s`, `10m`, `2h`, `7d` (max `28d`).", mod)
        until = discord.utils.utcnow() + datetime.timedelta(seconds=secs)
        try:
            await member.timeout(until, reason=f"{mod}: {reason}")
        except discord.Forbidden:
            return CodyEmbed.error("I don't have permission to timeout/mute that member.", mod)
        return self._action_embed(emoji_key, label, member, mod, reason, extra=duration or "10m")

    @commands.command(name="mute")
    @commands.guild_only()
    @commands.has_permissions(moderate_members=True)
    async def mute_prefix(self, ctx: commands.Context, member: discord.Member, duration: str = "10m", *, reason: str = "No reason provided"):
        await ctx.reply(embed=await self._do_timeout("mute", "Member Muted", ctx.author, member, duration, reason), mention_author=False)

    @app_commands.command(name="mute", description="Mute (timeout) a member")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(moderate_members=True)
    async def mute_slash(self, interaction: discord.Interaction, member: discord.Member, duration: str = "10m", reason: str = "No reason provided"):
        await interaction.response.send_message(embed=await self._do_timeout("mute", "Member Muted", interaction.user, member, duration, reason))

    @commands.command(name="timeout", aliases=["to"])
    @commands.guild_only()
    @commands.has_permissions(moderate_members=True)
    async def timeout_prefix(self, ctx: commands.Context, member: discord.Member, duration: str = "10m", *, reason: str = "No reason provided"):
        await ctx.reply(embed=await self._do_timeout("timeout", "Member Timed Out", ctx.author, member, duration, reason), mention_author=False)

    @app_commands.command(name="timeout", description="Timeout a member for a set duration")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout_slash(self, interaction: discord.Interaction, member: discord.Member, duration: str = "10m", reason: str = "No reason provided"):
        await interaction.response.send_message(embed=await self._do_timeout("timeout", "Member Timed Out", interaction.user, member, duration, reason))

    # ---------------- Jail / Unjail ---------------- #

    async def _do_jail(self, guild: discord.Guild, mod: discord.Member, member: discord.Member, reason: str):
        err = _can_target(mod, member)
        if err:
            return CodyEmbed.error(err, mod)
        try:
            jail_role = await _get_or_create_jail_role(guild)
            if jail_role in member.roles:
                return CodyEmbed.warn(f"{member.mention} is already jailed.", mod)
            removable = [r for r in member.roles[1:] if r.is_assignable()]
            self._jailed_roles.setdefault(guild.id, {})[member.id] = [r.id for r in removable]
            await member.remove_roles(*removable, reason=f"Jailed by {mod}: {reason}")
            await member.add_roles(jail_role, reason=f"Jailed by {mod}: {reason}")
        except discord.Forbidden:
            return CodyEmbed.error("I need `Manage Roles` (and a role above the target) to jail.", mod)
        return self._action_embed("jail", "Member Jailed", member, mod, reason)

    async def _do_unjail(self, guild: discord.Guild, mod: discord.Member, member: discord.Member, reason: str):
        jail_role = discord.utils.get(guild.roles, name="Jailed")
        if not jail_role or jail_role not in member.roles:
            return CodyEmbed.warn(f"{member.mention} is not jailed.", mod)
        try:
            await member.remove_roles(jail_role, reason=f"Unjailed by {mod}: {reason}")
            saved_ids = self._jailed_roles.setdefault(guild.id, {}).pop(member.id, [])
            to_restore = [r for rid in saved_ids if (r := guild.get_role(rid)) and r.is_assignable()]
            if to_restore:
                await member.add_roles(*to_restore, reason=f"Unjailed by {mod}: {reason}")
        except discord.Forbidden:
            return CodyEmbed.error("I don't have permission to unjail that member.", mod)
        return self._action_embed("mod_dot", "Member Unjailed", member, mod, reason)

    @commands.command(name="jail")
    @commands.guild_only()
    @commands.has_permissions(manage_roles=True)
    async def jail_prefix(self, ctx: commands.Context, member: discord.Member, *, reason: str = "No reason provided"):
        await ctx.reply(embed=await self._do_jail(ctx.guild, ctx.author, member, reason), mention_author=False)

    @app_commands.command(name="jail", description="Jail a member and strip their roles")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(manage_roles=True)
    async def jail_slash(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        await interaction.response.send_message(embed=await self._do_jail(interaction.guild, interaction.user, member, reason))

    @commands.command(name="unjail")
    @commands.guild_only()
    @commands.has_permissions(manage_roles=True)
    async def unjail_prefix(self, ctx: commands.Context, member: discord.Member, *, reason: str = "No reason provided"):
        await ctx.reply(embed=await self._do_unjail(ctx.guild, ctx.author, member, reason), mention_author=False)

    @app_commands.command(name="unjail", description="Unjail a member and restore their roles")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(manage_roles=True)
    async def unjail_slash(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        await interaction.response.send_message(embed=await self._do_unjail(interaction.guild, interaction.user, member, reason))


async def setup(bot: commands.Bot):
    await bot.add_cog(ModerationCog(bot))
