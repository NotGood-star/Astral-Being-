from collections import defaultdict
import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS, OWNER_IDS
from utils.embeds import CodyEmbed


def _can_reset(member: discord.Member) -> bool:
    return (
        member.id in OWNER_IDS
        or member.guild_permissions.manage_guild
        or member.guild_permissions.administrator
    )


class MessagesCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.counts: dict[int, dict[int, int]] = defaultdict(lambda: defaultdict(int))

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        self.counts[message.guild.id][message.author.id] += 1

    def _msg_embed(self, guild: discord.Guild, target: discord.abc.User, requester: discord.abc.User) -> CodyEmbed:
        n = self.counts[guild.id].get(target.id, 0)
        return CodyEmbed(
            title=f"{EMOJIS['bot_badge']} Messages",
            description=f"{target.mention} has sent **`{n}`** message(s) in **{guild.name}**.",
            style="gold",
            user=requester,
            footer_text="Cody • Message Tracker",
        )

    def _lb_embed(self, guild: discord.Guild, user: discord.abc.User) -> CodyEmbed:
        top = sorted(self.counts[guild.id].items(), key=lambda x: x[1], reverse=True)[:10]
        desc = "\n".join(
            f"{EMOJIS['trophy'] if i == 1 else EMOJIS['bullet']} **`#{i}`** <@{uid}> — **`{n}`** messages"
            for i, (uid, n) in enumerate(top, start=1)
        ) or f"{EMOJIS['clock']} No messages tracked yet."
        return CodyEmbed(
            title=f"{EMOJIS['bot_badge']} {guild.name} — Message Leaderboard",
            description=desc,
            style="gold",
            user=user,
            footer_text="Cody • Top 10",
        )

    # ---------------- Message Check ---------------- #

    @commands.command(name="messages", aliases=["m", "msg"])
    @commands.guild_only()
    async def messages_prefix(self, ctx: commands.Context, member: discord.Member | None = None):
        target = member or ctx.author
        await ctx.reply(embed=self._msg_embed(ctx.guild, target, ctx.author), mention_author=False)

    @app_commands.command(name="messages", description="Check message count for yourself or a member")
    @app_commands.guild_only()
    async def messages_slash(self, interaction: discord.Interaction, member: discord.Member | None = None):
        target = member or interaction.user
        await interaction.response.send_message(embed=self._msg_embed(interaction.guild, target, interaction.user))

    # ---------------- Leaderboard ---------------- #

    @commands.command(name="lbm")
    @commands.guild_only()
    async def lbm_prefix(self, ctx: commands.Context):
        await ctx.reply(embed=self._lb_embed(ctx.guild, ctx.author), mention_author=False)

    @app_commands.command(name="lbm", description="Show the server message leaderboard")
    @app_commands.guild_only()
    async def lbm_slash(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=self._lb_embed(interaction.guild, interaction.user))

    # ---------------- Resets ---------------- #

    @commands.command(name="rmm")
    @commands.guild_only()
    async def rmm_prefix(self, ctx: commands.Context):
        self.counts[ctx.guild.id].pop(ctx.author.id, None)
        await ctx.reply(embed=CodyEmbed.success("Reset your message count to **`0`**.", ctx.author), mention_author=False)

    @app_commands.command(name="rmm", description="Reset your own message count")
    @app_commands.guild_only()
    async def rmm_slash(self, interaction: discord.Interaction):
        self.counts[interaction.guild.id].pop(interaction.user.id, None)
        await interaction.response.send_message(embed=CodyEmbed.success("Reset your message count to **`0`**.", interaction.user))

    @commands.command(name="rm")
    @commands.guild_only()
    async def rm_prefix(self, ctx: commands.Context, member: discord.Member):
        if not _can_reset(ctx.author):
            return await ctx.reply(embed=CodyEmbed.error("Manage Server permission required.", ctx.author), mention_author=False)
        self.counts[ctx.guild.id].pop(member.id, None)
        await ctx.reply(embed=CodyEmbed.success(f"Reset {member.mention}'s message count to **`0`**.", ctx.author), mention_author=False)

    @app_commands.command(name="rm", description="Reset a member's message count (Admin)")
    @app_commands.guild_only()
    async def rm_slash(self, interaction: discord.Interaction, member: discord.Member):
        if not _can_reset(interaction.user):
            return await interaction.response.send_message(embed=CodyEmbed.error("Manage Server permission required.", interaction.user), ephemeral=True)
        self.counts[interaction.guild.id].pop(member.id, None)
        await interaction.response.send_message(embed=CodyEmbed.success(f"Reset {member.mention}'s message count to **`0`**.", interaction.user))

    @commands.command(name="rsm")
    @commands.guild_only()
    async def rsm_prefix(self, ctx: commands.Context):
        if not _can_reset(ctx.author):
            return await ctx.reply(embed=CodyEmbed.error("Manage Server permission required.", ctx.author), mention_author=False)
        self.counts[ctx.guild.id].clear()
        await ctx.reply(embed=CodyEmbed.success("Reset all server message counts.", ctx.author), mention_author=False)

    @app_commands.command(name="rsm", description="Reset all server message counts (Admin)")
    @app_commands.guild_only()
    async def rsm_slash(self, interaction: discord.Interaction):
        if not _can_reset(interaction.user):
            return await interaction.response.send_message(embed=CodyEmbed.error("Manage Server permission required.", interaction.user), ephemeral=True)
        self.counts[interaction.guild.id].clear()
        await interaction.response.send_message(embed=CodyEmbed.success("Reset all server message counts.", interaction.user))


async def setup(bot: commands.Bot):
    await bot.add_cog(MessagesCog(bot))
