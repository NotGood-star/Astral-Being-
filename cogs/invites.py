from collections import defaultdict
import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS, OWNER_IDS
from utils.embeds import CodyEmbed


def _can_reset(member: discord.Member) -> bool:
    return member.id in OWNER_IDS or member.guild_permissions.manage_guild or member.guild_permissions.administrator


class InvitesCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.counts: dict[int, dict[int, int]] = defaultdict(lambda: defaultdict(int))
        self._cache: dict[int, dict[str, int]] = {}

    @commands.Cog.listener()
    async def on_ready(self):
        for guild in self.bot.guilds:
            await self._cache_guild(guild)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        guild = member.guild
        old = self._cache.get(guild.id, {})
        try:
            invites = await guild.invites()
        except discord.Forbidden:
            return
        new_cache: dict[str, int] = {}
        for inv in invites:
            uses = inv.uses or 0
            new_cache[inv.code] = uses
            if uses > old.get(inv.code, 0) and inv.inviter:
                self.counts[guild.id][inv.inviter.id] += 1
        self._cache[guild.id] = new_cache

    async def _cache_guild(self, guild: discord.Guild):
        try:
            invites = await guild.invites()
            self._cache[guild.id] = {inv.code: (inv.uses or 0) for inv in invites}
            for inv in invites:
                if inv.inviter and inv.uses and self.counts[guild.id][inv.inviter.id] == 0:
                    self.counts[guild.id][inv.inviter.id] = inv.uses
        except discord.Forbidden:
            pass

    def _lb_embed(self, guild: discord.Guild, user: discord.abc.User) -> CodyEmbed:
        top = sorted(self.counts[guild.id].items(), key=lambda x: x[1], reverse=True)[:10]
        desc = "\n".join(
            f"{EMOJIS['trophy'] if i == 1 else EMOJIS['bullet']} **`#{i}`** <@{uid}> — **`{n}`** invites"
            for i, (uid, n) in enumerate(top, start=1)
        ) or f"{EMOJIS['clock']} No invites tracked yet."
        return CodyEmbed(title=f"{EMOJIS['link']} {guild.name} — Invite Leaderboard", description=desc, style="gold", user=user)

    @commands.command(name="invites", aliases=["i", "invite"])
    @commands.guild_only()
    async def invite_prefix(self, ctx: commands.Context, member: discord.Member | None = None):
        target = member or ctx.author
        n = self.counts[ctx.guild.id].get(target.id, 0)
        await ctx.reply(embed=CodyEmbed(title=f"{EMOJIS['link']} Invites", description=f"{target.mention} has **`{n}`** invite(s).", style="gold", user=ctx.author), mention_author=False)

    @app_commands.command(name="invite", description="Check invite count")
    @app_commands.guild_only()
    async def invite_slash(self, interaction: discord.Interaction, member: discord.Member | None = None):
        target = member or interaction.user
        n = self.counts[interaction.guild.id].get(target.id, 0)
        await interaction.response.send_message(embed=CodyEmbed(title=f"{EMOJIS['link']} Invites", description=f"{target.mention} has **`{n}`** invite(s).", style="gold", user=interaction.user))

    @commands.command(name="lbi")
    @commands.guild_only()
    async def lbi_prefix(self, ctx: commands.Context):
        await ctx.reply(embed=self._lb_embed(ctx.guild, ctx.author), mention_author=False)

    @app_commands.command(name="lbi", description="Show invite leaderboard")
    @app_commands.guild_only()
    async def lbi_slash(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=self._lb_embed(interaction.guild, interaction.user))

    @commands.command(name="rmi")
    @commands.guild_only()
    async def rmi(self, ctx: commands.Context):
        self.counts[ctx.guild.id].pop(ctx.author.id, None)
        await ctx.reply(embed=CodyEmbed.success("Reset your invite count to **`0`**.", ctx.author), mention_author=False)

    @commands.command(name="ri")
    @commands.guild_only()
    async def ri(self, ctx: commands.Context, member: discord.Member):
        if not _can_reset(ctx.author):
            return await ctx.reply(embed=CodyEmbed.error("Manage Server permission required.", ctx.author), mention_author=False)
        self.counts[ctx.guild.id].pop(member.id, None)
        await ctx.reply(embed=CodyEmbed.success(f"Reset {member.mention}'s invite count to **`0`**.", ctx.author), mention_author=False)

    @commands.command(name="rsi")
    @commands.guild_only()
    async def rsi(self, ctx: commands.Context):
        if not _can_reset(ctx.author):
            return await ctx.reply(embed=CodyEmbed.error("Manage Server permission required.", ctx.author), mention_author=False)
        self.counts[ctx.guild.id].clear()
        await ctx.reply(embed=CodyEmbed.success("Reset all server invite counts.", ctx.author), mention_author=False)


async def setup(bot: commands.Bot):
    await bot.add_cog(InvitesCog(bot))
