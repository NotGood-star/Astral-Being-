import aiosqlite
import discord
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed


class WelcomeGoodbye(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def _render_text(self, template: str | None, member: discord.Member, fallback: str) -> str:
        base = template or fallback
        return (
            base.replace("{user}", member.mention)
            .replace("{username}", member.display_name)
            .replace("{server}", member.guild.name)
        )

    async def _send_welcome(self, member: discord.Member, channel: discord.TextChannel, custom_msg: str | None):
        text = self._render_text(
            custom_msg,
            member,
            f"Welcome {member.mention} to **{member.guild.name}**! Member **#{member.guild.member_count}**.",
        )
        embed = CodyEmbed(
            style="success",
            title=f"{EMOJIS['welcome']} Welcome to {member.guild.name}",
            description=f"{EMOJIS['arrow_white']} {text}",
            user=member,
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        await channel.send(embed=embed)

    async def _send_goodbye(self, member: discord.Member, channel: discord.TextChannel, custom_msg: str | None):
        text = self._render_text(
            custom_msg,
            member,
            f"**{member.display_name}** has left **{member.guild.name}**.",
        )
        embed = CodyEmbed(
            style="warn",
            title=f"{EMOJIS['goodbye']} Goodbye",
            description=f"{EMOJIS['arrow_yellow']} {text}",
            user=member,
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        async with aiosqlite.connect(self.bot.db_path) as db:
            async with db.execute(
                "SELECT welcome_channel, welcome_msg, welcome_enabled FROM guild_settings WHERE guild_id = ?",
                (member.guild.id,),
            ) as cur:
                row = await cur.fetchone()
        if not row or not row[2] or not row[0]:
            return
        ch = member.guild.get_channel(int(row[0]))
        if isinstance(ch, discord.TextChannel):
            await self._send_welcome(member, ch, row[1])

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        async with aiosqlite.connect(self.bot.db_path) as db:
            async with db.execute(
                "SELECT goodbye_channel, goodbye_msg, goodbye_enabled FROM guild_settings WHERE guild_id = ?",
                (member.guild.id,),
            ) as cur:
                row = await cur.fetchone()
        if not row or not row[2] or not row[0]:
            return
        ch = member.guild.get_channel(int(row[0]))
        if isinstance(ch, discord.TextChannel):
            await self._send_goodbye(member, ch, row[1])

    @commands.command(name="welcome-setup")
    @commands.guild_only()
    @commands.has_permissions(manage_guild=True)
    async def welcome_setup(self, ctx: commands.Context, channel: discord.TextChannel, *, message: str | None = None):
        async with aiosqlite.connect(self.bot.db_path) as db:
            await db.execute(
                """
                INSERT INTO guild_settings (guild_id, welcome_channel, welcome_msg, welcome_enabled)
                VALUES (?, ?, COALESCE(?, welcome_msg), 1)
                ON CONFLICT(guild_id) DO UPDATE SET
                    welcome_channel = excluded.welcome_channel,
                    welcome_msg = COALESCE(?, guild_settings.welcome_msg),
                    welcome_enabled = 1
                """,
                (ctx.guild.id, channel.id, message, message),
            )
            await db.commit()
        await ctx.send(embed=CodyEmbed.success(f"Welcome set to {channel.mention} and enabled.", ctx.author))

    @commands.command(name="welcome-toggle")
    @commands.guild_only()
    @commands.has_permissions(manage_guild=True)
    async def welcome_toggle(self, ctx: commands.Context, state: str):
        enabled = 1 if state.lower() in ("on", "true", "enable", "1") else 0
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO guild_settings (guild_id, welcome_enabled)
                VALUES (?, ?)
                ON CONFLICT(guild_id) DO UPDATE SET welcome_enabled = excluded.welcome_enabled
                """,
                (ctx.guild.id, enabled),
            )
            await db.commit()
        await ctx.send(embed=CodyEmbed.success(f"Welcome **{'enabled' if enabled else 'disabled'}**.", ctx.author))

    @commands.command(name="welcome-test")
    @commands.guild_only()
    @commands.has_permissions(manage_guild=True)
    async def welcome_test(self, ctx: commands.Context):
        async with aiosqlite.connect(self.bot.db_path) as db:
            async with db.execute(
                "SELECT welcome_channel, welcome_msg FROM guild_settings WHERE guild_id = ?",
                (ctx.guild.id,),
            ) as cur:
                row = await cur.fetchone()
        ch = ctx.guild.get_channel(int(row[0])) if row and row[0] else ctx.channel
        if isinstance(ch, discord.TextChannel):
            await self._send_welcome(ctx.author, ch, row[1] if row else None)

    @commands.command(name="goodbye-setup")
    @commands.guild_only()
    @commands.has_permissions(manage_guild=True)
    async def goodbye_setup(self, ctx: commands.Context, channel: discord.TextChannel, *, message: str | None = None):
        async with aiosqlite.connect(self.bot.db_path) as db:
            await db.execute(
                """
                INSERT INTO guild_settings (guild_id, goodbye_channel, goodbye_msg, goodbye_enabled)
                VALUES (?, ?, COALESCE(?, goodbye_msg), 1)
                ON CONFLICT(guild_id) DO UPDATE SET
                    goodbye_channel = excluded.goodbye_channel,
                    goodbye_msg = COALESCE(?, guild_settings.goodbye_msg),
                    goodbye_enabled = 1
                """,
                (ctx.guild.id, channel.id, message, message),
            )
            await db.commit()
        await ctx.send(embed=CodyEmbed.success(f"Goodbye set to {channel.mention} and enabled.", ctx.author))

    @commands.command(name="goodbye-toggle")
    @commands.guild_only()
    @commands.has_permissions(manage_guild=True)
    async def goodbye_toggle(self, ctx: commands.Context, state: str):
        enabled = 1 if state.lower() in ("on", "true", "enable", "1") else 0
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO guild_settings (guild_id, goodbye_enabled)
                VALUES (?, ?)
                ON CONFLICT(guild_id) DO UPDATE SET goodbye_enabled = excluded.goodbye_enabled
                """,
                (ctx.guild.id, enabled),
            )
            await db.commit()
        await ctx.send(embed=CodyEmbed.success(f"Goodbye **{'enabled' if enabled else 'disabled'}**.", ctx.author))

    @commands.command(name="goodbye-test")
    @commands.guild_only()
    @commands.has_permissions(manage_guild=True)
    async def goodbye_test(self, ctx: commands.Context):
        async with aiosqlite.connect(self.bot.db_path) as db:
            async with db.execute(
                "SELECT goodbye_channel, goodbye_msg FROM guild_settings WHERE guild_id = ?",
                (ctx.guild.id,),
            ) as cur:
                row = await cur.fetchone()
        ch = ctx.guild.get_channel(int(row[0])) if row and row[0] else ctx.channel
        if isinstance(ch, discord.TextChannel):
            await self._send_goodbye(ctx.author, ch, row[1] if row else None)


async def setup(bot):
    await bot.add_cog(WelcomeGoodbye(bot))
              
