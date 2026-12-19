import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed


def _build_serverinfo_embed(guild: discord.Guild, user: discord.abc.User) -> CodyEmbed:
    embed = CodyEmbed(
        title=f"{EMOJIS['crown']} {guild.name}",
        description=f"{EMOJIS['bullet']} **ID:** `{guild.id}`",
        style="gold",
        user=user,
    )
    if guild.icon:
        embed.set_thumbnail(url=guild.icon.url)
    embed.add_field(name=f"{EMOJIS['crown_gold']} Owner", value=guild.owner.mention if guild.owner else "Unknown", inline=True)
    embed.add_field(name=f"{EMOJIS['couple']} Members", value=f"`{guild.member_count}`", inline=True)
    embed.add_field(name=f"{EMOJIS['prism']} Boosts", value=f"Lv.{guild.premium_tier} (`{guild.premium_subscription_count}`)", inline=True)
    embed.add_field(name=f"{EMOJIS['tickets']} Channels", value=f"`{len(guild.text_channels)}` text • `{len(guild.voice_channels)}` voice", inline=True)
    embed.add_field(name=f"{EMOJIS['shield_ok']} Roles", value=f"`{len(guild.roles)}`", inline=True)
    embed.add_field(name=f"{EMOJIS['clock']} Created", value=f"<t:{int(guild.created_at.timestamp())}:R>", inline=True)
    return embed


class ServerInfoCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="serverinfo", aliases=["si"])
    @commands.guild_only()
    async def serverinfo_prefix(self, ctx: commands.Context):
        await ctx.reply(embed=_build_serverinfo_embed(ctx.guild, ctx.author), mention_author=False)

    @app_commands.command(name="serverinfo", description="Show server information")
    @app_commands.guild_only()
    async def serverinfo_slash(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=_build_serverinfo_embed(interaction.guild, interaction.user))


async def setup(bot: commands.Bot):
    await bot.add_cog(ServerInfoCog(bot))
