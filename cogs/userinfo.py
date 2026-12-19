import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed


def _userinfo_embed(member: discord.Member, requester: discord.abc.User) -> CodyEmbed:
    roles = [r.mention for r in reversed(member.roles[1:])]
    role_text = ", ".join(roles[:8]) + (f" +{len(roles) - 8}" if len(roles) > 8 else "") if roles else "None"
    embed = CodyEmbed(title=f"{EMOJIS['bot_badge']} {member}", description=f"{EMOJIS['bullet']} **ID:** `{member.id}`", style="gold", user=requester)
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.add_field(name=f"{EMOJIS['clock']} Created", value=f"<t:{int(member.created_at.timestamp())}:R>", inline=True)
    embed.add_field(name=f"{EMOJIS['arrow_white']} Joined", value=f"<t:{int(member.joined_at.timestamp())}:R>" if member.joined_at else "Unknown", inline=True)
    embed.add_field(name=f"{EMOJIS['crown_gold']} Top Role", value=member.top_role.mention, inline=True)
    embed.add_field(name=f"{EMOJIS['shield_ok']} Roles ({len(roles)})", value=role_text, inline=False)
    return embed


def _avatar_embed(user: discord.abc.User, requester: discord.abc.User) -> CodyEmbed:
    url = user.display_avatar.url
    embed = CodyEmbed(title=f"{EMOJIS['prism']} {user.display_name}'s Avatar", description=f"[Download Avatar]({url})", style="gold", user=requester)
    embed.set_image(url=url)
    return embed


class UserInfoCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="userinfo", aliases=["ui"])
    @commands.guild_only()
    async def userinfo_prefix(self, ctx: commands.Context, member: discord.Member | None = None):
        await ctx.reply(embed=_userinfo_embed(member or ctx.author, ctx.author), mention_author=False)

    @app_commands.command(name="userinfo", description="Show member information")
    @app_commands.guild_only()
    async def userinfo_slash(self, interaction: discord.Interaction, member: discord.Member | None = None):
        await interaction.response.send_message(embed=_userinfo_embed(member or interaction.user, interaction.user))

    @commands.command(name="avatar", aliases=["av"])
    async def avatar_prefix(self, ctx: commands.Context, user: discord.User | None = None):
        await ctx.reply(embed=_avatar_embed(user or ctx.author, ctx.author), mention_author=False)

    @app_commands.command(name="avatar", description="Show a user's avatar")
    async def avatar_slash(self, interaction: discord.Interaction, user: discord.User | None = None):
        await interaction.response.send_message(embed=_avatar_embed(user or interaction.user, interaction.user))


async def setup(bot: commands.Bot):
    await bot.add_cog(UserInfoCog(bot))
