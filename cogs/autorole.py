import aiosqlite
import discord
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed

AUTOROLE_LIMITS = {0: 1, 1: 3, 2: 10}


class Autorole(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def _get_roles(self, guild_id: int) -> list[int]:
        async with aiosqlite.connect(self.bot.db_path) as db:
            async with db.execute(
                "SELECT autorole_ids FROM guild_settings WHERE guild_id = ?",
                (guild_id,),
            ) as cur:
                row = await cur.fetchone()
        if not row or not row[0]:
            return []
        return [int(x) for x in row[0].split(",") if x.strip().isdigit()]

    async def _save_roles(self, guild_id: int, role_ids: list[int]):
        raw = ",".join(str(x) for x in role_ids)
        async with aiosqlite.connect(self.bot.db_path) as db:
            await db.execute(
                """
                INSERT INTO guild_settings (guild_id, autorole_ids)
                VALUES (?, ?)
                ON CONFLICT(guild_id) DO UPDATE SET autorole_ids = excluded.autorole_ids
                """,
                (guild_id, raw),
            )
            await db.commit()

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        for rid in await self._get_roles(member.guild.id):
            role = member.guild.get_role(rid)
            if role:
                try:
                    await member.add_roles(role, reason="Cody Autorole")
                except discord.Forbidden:
                    pass

    @commands.command(name="autorole-add")
    @commands.guild_only()
    @commands.has_permissions(manage_roles=True)
    async def autorole_add(self, ctx: commands.Context, role: discord.Role):
        tier = self.bot.get_user_tier(ctx.author.id)
        limit = AUTOROLE_LIMITS.get(tier, 1)
        roles = await self._get_roles(ctx.guild.id)

        if role.id in roles:
            return await ctx.send(embed=CodyEmbed.warn(f"{role.mention} is already an autorole.", ctx.author))
        if len(roles) >= limit:
            return await ctx.send(
                embed=CodyEmbed.error(f"Your tier allows up to **{limit}** autoroles.", ctx.author)
            )

        roles.append(role.id)
        await self._save_roles(ctx.guild.id, roles)
        await ctx.send(embed=CodyEmbed.success(f"Added {role.mention} to autoroles.", ctx.author))

    @commands.command(name="autorole-remove")
    @commands.guild_only()
    @commands.has_permissions(manage_roles=True)
    async def autorole_remove(self, ctx: commands.Context, role: discord.Role):
        roles = await self._get_roles(ctx.guild.id)
        if role.id not in roles:
            return await ctx.send(embed=CodyEmbed.warn(f"{role.mention} is not an autorole.", ctx.author))
        roles.remove(role.id)
        await self._save_roles(ctx.guild.id, roles)
        await ctx.send(embed=CodyEmbed.success(f"Removed {role.mention} from autoroles.", ctx.author))

    @commands.command(name="autorole-list")
    @commands.guild_only()
    async def autorole_list(self, ctx: commands.Context):
        roles = await self._get_roles(ctx.guild.id)
        lines = [f"{EMOJIS['unlock']} <@&{rid}>" for rid in roles if ctx.guild.get_role(rid)]
        embed = CodyEmbed(
            style="primary",
            title=f"{EMOJIS['unlock']} Autoroles",
            description="\n".join(lines) if lines else f"{EMOJIS['arrow_yellow']} No autoroles set.",
            user=ctx.author,
        )
        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Autorole(bot))
  
