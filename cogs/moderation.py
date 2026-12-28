import datetime
import discord
from discord import app_commands
from discord.ext import commands

from config import EMOJIS
from utils.embeds import CodyEmbed


def _parse_duration(raw: str) -> datetime.timedelta | None:
    """Parse durations like 10m, 2h, 1d, 30s into a timedelta."""
    s = raw.strip().lower()
    if len(s) < 2 or not s[:-1].isdigit():
        return None
    val = int(s[:-1])
    unit = s[-1]
    if unit == "s":
        return datetime.timedelta(seconds=val)
    if unit == "m":
        return datetime.timedelta(minutes=val)
    if unit == "h":
        return datetime.timedelta(hours=val)
    if unit == "d":
        return datetime.timedelta(days=val)
    return None


class NukeConfirmView(discord.ui.View):
    def __init__(self, author_id: int, channel: discord.TextChannel):
        super().__init__(timeout=30)
        self.author_id = author_id
        self.channel = channel

    @discord.ui.button(label="Confirm Nuke", style=discord.ButtonStyle.danger, emoji="💣")
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.author_id:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("Only the command author can confirm this nuke.", interaction.user),
                ephemeral=True,
            )

        await interaction.response.defer()
        pos = self.channel.position
        category = self.channel.category
        new_channel = await self.channel.clone(reason=f"Nuked by {interaction.user}")
        await new_channel.edit(position=pos, category=category)
        await self.channel.delete(reason=f"Nuked by {interaction.user}")

        dot = EMOJIS.get("mod_dot", "•")
        embed = CodyEmbed(
            title=f"{dot} Channel Nuked",
            description=(
                f"> {dot} **Channel:** {new_channel.mention}\n"
                f"> {dot} **By:** {interaction.user.mention}\n"
                f"> {dot} All previous messages have been cleared."
            ),
            style="gold",
            user=interaction.user,
            footer_text="Cody • Moderation",
        )
        await new_channel.send(embed=embed)
        self.stop()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.author_id:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("Only the command author can cancel this.", interaction.user),
                ephemeral=True,
            )
        await interaction.response.edit_message(
            embed=CodyEmbed.warn("Channel nuke cancelled.", interaction.user),
            view=None,
        )
        self.stop()


class ModerationCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def _mod_embed(self, title: str, emoji_key: str, target: discord.abc.User, mod: discord.abc.User, reason: str, extra: str | None = None) -> CodyEmbed:
        dot = EMOJIS.get("mod_dot", "•")
        icon = EMOJIS.get(emoji_key, dot)
        desc = (
            f"> {dot} **Target:** {target.mention} (`{target.id}`)\n"
            f"> {dot} **Moderator:** {mod.mention}\n"
        )
        if extra:
            desc += f"> {dot} {extra}\n"
        desc += f"> {dot} **Reason:** {reason}"
        return CodyEmbed(
            title=f"{icon} {title}",
            description=desc,
            style="gold",
            user=mod,
            footer_text="Cody • Moderation",
        )

    # ---------------- BAN ---------------- #

    @commands.command(name="ban", aliases=["hackban"], help="Ban a user from the server.")
    @commands.guild_only()
    @commands.has_permissions(ban_members=True)
    @commands.bot_has_permissions(ban_members=True)
    async def ban_prefix(self, ctx: commands.Context, member: discord.Member, *, reason: str = "No reason provided"):
        await member.ban(reason=f"{ctx.author}: {reason}")
        await ctx.reply(embed=self._mod_embed("Member Banned", "ban", member, ctx.author, reason), mention_author=False)

    @app_commands.command(name="ban", description="Ban a user from the server")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(ban_members=True)
    async def ban_slash(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        await member.ban(reason=f"{interaction.user}: {reason}")
        await interaction.response.send_message(embed=self._mod_embed("Member Banned", "ban", member, interaction.user, reason))

    # ---------------- KICK ---------------- #

    @commands.command(name="kick", help="Kick a member from the server.")
    @commands.guild_only()
    @commands.has_permissions(kick_members=True)
    @commands.bot_has_permissions(kick_members=True)
    async def kick_prefix(self, ctx: commands.Context, member: discord.Member, *, reason: str = "No reason provided"):
        await member.kick(reason=f"{ctx.author}: {reason}")
        await ctx.reply(embed=self._mod_embed("Member Kicked", "kick", member, ctx.author, reason), mention_author=False)

    @app_commands.command(name="kick", description="Kick a member from the server")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(kick_members=True)
    async def kick_slash(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        await member.kick(reason=f"{interaction.user}: {reason}")
        await interaction.response.send_message(embed=self._mod_embed("Member Kicked", "kick", member, interaction.user, reason))

    # ---------------- TIMEOUT / MUTE ---------------- #

    @commands.command(name="timeout", aliases=["mute"], help="Timeout/mute a member (e.g. 10m, 1h, 1d).")
    @commands.guild_only()
    @commands.has_permissions(moderate_members=True)
    @commands.bot_has_permissions(moderate_members=True)
    async def timeout_prefix(self, ctx: commands.Context, member: discord.Member, duration: str = "10m", *, reason: str = "No reason provided"):
        delta = _parse_duration(duration)
        if not delta:
            return await ctx.reply(
                embed=CodyEmbed.error("Invalid duration. Use formats like `30s`, `10m`, `2h`, `1d`.", ctx.author),
                mention_author=False,
            )
        await member.timeout(delta, reason=f"{ctx.author}: {reason}")
        await ctx.reply(
            embed=self._mod_embed("Member Timed Out", "timeout", member, ctx.author, reason, extra=f"**Duration:** `{duration}`"),
            mention_author=False,
        )

    @app_commands.command(name="timeout", description="Timeout a member (e.g. 10m, 1h, 1d)")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout_slash(self, interaction: discord.Interaction, member: discord.Member, duration: str = "10m", reason: str = "No reason provided"):
        delta = _parse_duration(duration)
        if not delta:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("Invalid duration. Use formats like `30s`, `10m`, `2h`, `1d`.", interaction.user),
                ephemeral=True,
            )
        await member.timeout(delta, reason=f"{interaction.user}: {reason}")
        await interaction.response.send_message(
            embed=self._mod_embed("Member Timed Out", "timeout", member, interaction.user, reason, extra=f"**Duration:** `{duration}`")
        )

    @app_commands.command(name="mute", description="Mute (timeout) a member (e.g. 10m, 1h, 1d)")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(moderate_members=True)
    async def mute_slash(self, interaction: discord.Interaction, member: discord.Member, duration: str = "10m", reason: str = "No reason provided"):
        delta = _parse_duration(duration)
        if not delta:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("Invalid duration. Use formats like `30s`, `10m`, `2h`, `1d`.", interaction.user),
                ephemeral=True,
            )
        await member.timeout(delta, reason=f"{interaction.user}: {reason}")
        await interaction.response.send_message(
            embed=self._mod_embed("Member Muted", "mute", member, interaction.user, reason, extra=f"**Duration:** `{duration}`")
        )

    # ---------------- JAIL / UNJAIL ---------------- #

    async def _get_or_create_jail_role(self, guild: discord.Guild) -> discord.Role:
        role = discord.utils.get(guild.roles, name="Jailed")
        if not role:
            role = await guild.create_role(name="Jailed", reason="Cody auto-created Jailed role")
            for ch in guild.channels:
                try:
                    await ch.set_permissions(role, send_messages=False, speak=False, add_reactions=False)
                except (discord.Forbidden, discord.HTTPException):
                    pass
        return role

    @commands.command(name="jail", help="Assign the Jailed role to a member.")
    @commands.guild_only()
    @commands.has_permissions(manage_roles=True)
    @commands.bot_has_permissions(manage_roles=True)
    async def jail_prefix(self, ctx: commands.Context, member: discord.Member, *, reason: str = "No reason provided"):
        role = await self._get_or_create_jail_role(ctx.guild)
        await member.add_roles(role, reason=f"{ctx.author}: {reason}")
        await ctx.reply(embed=self._mod_embed("Member Jailed", "jail", member, ctx.author, reason), mention_author=False)

    @app_commands.command(name="jail", description="Assign the Jailed role to a member")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(manage_roles=True)
    async def jail_slash(self, interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
        role = await self._get_or_create_jail_role(interaction.guild)
        await member.add_roles(role, reason=f"{interaction.user}: {reason}")
        await interaction.response.send_message(embed=self._mod_embed("Member Jailed", "jail", member, interaction.user, reason))

    @commands.command(name="unjail", help="Remove the Jailed role from a member.")
    @commands.guild_only()
    @commands.has_permissions(manage_roles=True)
    @commands.bot_has_permissions(manage_roles=True)
    async def unjail_prefix(self, ctx: commands.Context, member: discord.Member, *, reason: str = "Released"):
        role = discord.utils.get(ctx.guild.roles, name="Jailed")
        if not role or role not in member.roles:
            return await ctx.reply(embed=CodyEmbed.warn(f"{member.mention} is not jailed.", ctx.author), mention_author=False)
        await member.remove_roles(role, reason=f"{ctx.author}: {reason}")
        await ctx.reply(embed=self._mod_embed("Member Unjailed", "mod_dot", member, ctx.author, reason), mention_author=False)

    @app_commands.command(name="unjail", description="Remove the Jailed role from a member")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(manage_roles=True)
    async def unjail_slash(self, interaction: discord.Interaction, member: discord.Member, reason: str = "Released"):
        role = discord.utils.get(interaction.guild.roles, name="Jailed")
        if not role or role not in member.roles:
            return await interaction.response.send_message(embed=CodyEmbed.warn(f"{member.mention} is not jailed.", interaction.user))
        await member.remove_roles(role, reason=f"{interaction.user}: {reason}")
        await interaction.response.send_message(embed=self._mod_embed("Member Unjailed", "mod_dot", member, interaction.user, reason))

    # ---------------- NUKE ---------------- #

    @commands.command(name="nuke", help="Clone and delete the current channel to wipe all messages.")
    @commands.guild_only()
    @commands.has_permissions(manage_channels=True)
    @commands.bot_has_permissions(manage_channels=True)
    async def nuke_prefix(self, ctx: commands.Context):
        embed = CodyEmbed.warn(
            f"Are you sure you want to **nuke** {ctx.channel.mention}?\n"
            f"This will delete **all messages** and recreate the channel.",
            ctx.author,
        )
        await ctx.reply(embed=embed, view=NukeConfirmView(ctx.author.id, ctx.channel), mention_author=False)

    @app_commands.command(name="nuke", description="Clone and delete the current channel to wipe all messages")
    @app_commands.guild_only()
    @app_commands.checks.has_permissions(manage_channels=True)
    async def nuke_slash(self, interaction: discord.Interaction):
        embed = CodyEmbed.warn(
            f"Are you sure you want to **nuke** {interaction.channel.mention}?\n"
            f"This will delete **all messages** and recreate the channel.",
            interaction.user,
        )
        await interaction.response.send_message(
            embed=embed,
            view=NukeConfirmView(interaction.user.id, interaction.channel),
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(ModerationCog(bot))
