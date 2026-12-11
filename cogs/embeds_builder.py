import aiosqlite
import discord
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed


class EmbedsBuilder(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="embed-create")
    @commands.guild_only()
    @commands.has_permissions(manage_messages=True)
    async def embed_create(self, ctx: commands.Context, name: str, *, content: str):
        if "|" in content:
            title, desc = [part.strip() for part in content.split("|", 1)]
        else:
            title, desc = content.strip(), ""

        key = name.lower()
        async with aiosqlite.connect(self.bot.db_path) as db:
            await db.execute(
                """
                INSERT INTO saved_embeds (guild_id, name, title, description)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(guild_id, name) DO UPDATE SET
                    title = excluded.title,
                    description = excluded.description
                """,
                (ctx.guild.id, key, title, desc),
            )
            await db.commit()

        await ctx.send(embed=CodyEmbed.success(f"Saved embed `{key}`.", ctx.author))

    @commands.command(name="embed-send")
    @commands.guild_only()
    @commands.has_permissions(manage_messages=True)
    async def embed_send(self, ctx: commands.Context, name: str, channel: discord.TextChannel | None = None):
        key = name.lower()
        async with aiosqlite.connect(self.bot.db_path) as db:
            async with db.execute(
                "SELECT title, description FROM saved_embeds WHERE guild_id = ? AND name = ?",
                (ctx.guild.id, key),
            ) as cur:
                row = await cur.fetchone()

        if not row:
            return await ctx.send(embed=CodyEmbed.error(f"Embed `{key}` not found.", ctx.author))

        target = channel or ctx.channel
        embed = CodyEmbed(
            style="primary",
            title=row[0] or None,
            description=row[1] or None,
            user=ctx.author,
        )
        await target.send(embed=embed)
        if target != ctx.channel:
            await ctx.send(embed=CodyEmbed.success(f"Sent `{key}` to {target.mention}.", ctx.author))

    @commands.command(name="embed-list")
    @commands.guild_only()
    async def embed_list(self, ctx: commands.Context):
        async with aiosqlite.connect(self.bot.db_path) as db:
            async with db.execute(
                "SELECT name FROM saved_embeds WHERE guild_id = ? ORDER BY name ASC",
                (ctx.guild.id,),
            ) as cur:
                rows = [r[0] for r in await cur.fetchall()]

        embed = CodyEmbed(
            style="primary",
            title=f"{EMOJIS['announce']} Saved Embeds",
            description="\n".join(f"{EMOJIS['arrow_white']} `{n}`" for n in rows)
            if rows
            else f"{EMOJIS['arrow_yellow']} No saved embeds yet.",
            user=ctx.author,
        )
        await ctx.send(embed=embed)

    @commands.command(name="embed-delete")
    @commands.guild_only()
    @commands.has_permissions(manage_messages=True)
    async def embed_delete(self, ctx: commands.Context, name: str):
        key = name.lower()
        async with aiosqlite.connect(self.bot.db_path) as db:
            cur = await db.execute(
                "DELETE FROM saved_embeds WHERE guild_id = ? AND name = ?",
                (ctx.guild.id, key),
            )
            await db.commit()

        if cur.rowcount == 0:
            return await ctx.send(embed=CodyEmbed.error(f"Embed `{key}` not found.", ctx.author))
        await ctx.send(embed=CodyEmbed.success(f"Deleted embed `{key}`.", ctx.author))


async def setup(bot):
    await bot.add_cog(EmbedsBuilder(bot))
  
