import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed


class Utility(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # (guild_id, user_id) -> reason (in-memory)
        self.afk_users: dict[tuple[int, int], str] = {}

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        key = (message.guild.id, message.author.id)
        if key in self.afk_users:
            self.afk_users.pop(key, None)
            await message.channel.send(
                embed=CodyEmbed.success(
                    f"Welcome back {message.author.mention}! Your AFK status was removed.",
                    message.author,
                ),
                delete_after=6,
            )

        for mention in message.mentions:
            m_key = (message.guild.id, mention.id)
            if m_key in self.afk_users:
                reason = self.afk_users[m_key]
                await message.channel.send(
                    embed=CodyEmbed.warn(f"**{mention.display_name}** is AFK: `{reason}`", message.author),
                    delete_after=8,
                )
                break

    def _help_embed(self, author: discord.abc.User, guild: discord.Guild | None) -> CodyEmbed:
        prefix = self.bot.get_guild_prefix(guild.id if guild else None)

        slash_cmds = sorted({f"`/{cmd.name}`" for cmd in self.bot.tree.get_commands()})
        prefix_cmds = sorted({f"`{prefix}{cmd.name}`" for cmd in self.bot.commands if not cmd.hidden})

        slash_text = ", ".join(slash_cmds) if slash_cmds else "None"
        prefix_text = ", ".join(prefix_cmds) if prefix_cmds else "None"

        return CodyEmbed(
            style="gold",
            title=f"{EMOJIS['announce']} Cody Command List",
            description=(
                f"{EMOJIS['arrow_white']} **Server Prefix:** `{prefix}`\n"
                f"{EMOJIS['arrow_yellow']} **Slash Commands ({len(slash_cmds)}):**\n{slash_text}\n\n"
                f"{EMOJIS['arrow_white']} **Prefix Commands ({len(prefix_cmds)}):**\n{prefix_text}"
            ),
            user=author,
        )

    def _userinfo_embed(self, author: discord.abc.User, target: discord.Member) -> CodyEmbed:
        created = int(target.created_at.timestamp())
        joined = int(target.joined_at.timestamp()) if target.joined_at else None
        roles = [r.mention for r in reversed(target.roles) if not r.is_default()][:10]

        lines = [
            f"{EMOJIS['arrow_white']} **ID:** `{target.id}`",
            f"{EMOJIS['arrow_white']} **Account Created:** <t:{created}:R>",
        ]
        if joined:
            lines.append(f"{EMOJIS['arrow_white']} **Joined Server:** <t:{joined}:R>")
        lines.append(f"{EMOJIS['arrow_yellow']} **Top Roles:** {', '.join(roles) if roles else 'None'}")

        embed = CodyEmbed(
            style="gold",
            title=f"{EMOJIS['bullet']} User Info — {target.display_name}",
            description="\n".join(lines),
            user=author,
        )
        embed.set_thumbnail(url=target.display_avatar.url)
        return embed

    def _serverinfo_embed(self, author: discord.abc.User, guild: discord.Guild) -> CodyEmbed:
        created = int(guild.created_at.timestamp())
        embed = CodyEmbed(
            style="gold",
            title=f"{EMOJIS['bullet']} Server Info — {guild.name}",
            description=(
                f"{EMOJIS['arrow_white']} **Owner:** {guild.owner.mention if guild.owner else 'Unknown'}\n"
                f"{EMOJIS['arrow_white']} **Created:** <t:{created}:R>\n"
                f"{EMOJIS['arrow_white']} **Members:** `{guild.member_count}`\n"
                f"{EMOJIS['arrow_white']} **Channels:** `{len(guild.channels)}`\n"
                f"{EMOJIS['arrow_white']} **Roles:** `{len(guild.roles)}`\n"
                f"{EMOJIS['arrow_yellow']} **Boosts:** `{guild.premium_subscription_count}` (Level `{guild.premium_tier}`)"
            ),
            user=author,
        )
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        return embed

    def _avatar_embed(self, author: discord.abc.User, target: discord.abc.User) -> CodyEmbed:
        embed = CodyEmbed(
            style="gold",
            title=f"{EMOJIS['bullet']} {target.display_name}'s Avatar",
            description=f"{EMOJIS['arrow_white']} [Open Original Image]({target.display_avatar.url})",
            user=author,
        )
        embed.set_image(url=target.display_avatar.url)
        return embed

    def _membercount_embed(self, author: discord.abc.User, guild: discord.Guild) -> CodyEmbed:
        total = guild.member_count or len(guild.members)
        bots = sum(1 for m in guild.members if m.bot)
        humans = max(0, total - bots)
        return CodyEmbed(
            style="gold",
            title=f"{EMOJIS['bullet']} Member Count — {guild.name}",
            description=(
                f"{EMOJIS['arrow_white']} **Total:** `{total}`\n"
                f"{EMOJIS['arrow_white']} **Humans:** `{humans}`\n"
                f"{EMOJIS['arrow_yellow']} **Bots:** `{bots}`"
            ),
            user=author,
        )

    # --- Slash Commands (/) ---

    @app_commands.command(name="help", description="Show all available slash and prefix commands")
    async def help_slash(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=self._help_embed(interaction.user, interaction.guild))

    @app_commands.command(name="userinfo", description="View information about a server member")
    @app_commands.describe(member="Target member (defaults to you)")
    async def userinfo_slash(self, interaction: discord.Interaction, member: discord.Member | None = None):
        if not interaction.guild or not isinstance(interaction.user, discord.Member):
            return await interaction.response.send_message(
                embed=CodyEmbed.error("Run this inside a server.", interaction.user),
                ephemeral=True,
            )
        await interaction.response.send_message(embed=self._userinfo_embed(interaction.user, member or interaction.user))

    @app_commands.command(name="serverinfo", description="View statistics for this server")
    async def serverinfo_slash(self, interaction: discord.Interaction):
        if not interaction.guild:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("Run this inside a server.", interaction.user),
                ephemeral=True,
            )
        await interaction.response.send_message(embed=self._serverinfo_embed(interaction.user, interaction.guild))

    @app_commands.command(name="avatar", description="Display a user's avatar")
    @app_commands.describe(user="Target user (defaults to you)")
    async def avatar_slash(self, interaction: discord.Interaction, user: discord.User | None = None):
        await interaction.response.send_message(embed=self._avatar_embed(interaction.user, user or interaction.user))

    @app_commands.command(name="membercount", description="Show server member breakdown")
    async def membercount_slash(self, interaction: discord.Interaction):
        if not interaction.guild:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("Run this inside a server.", interaction.user),
                ephemeral=True,
            )
        await interaction.response.send_message(embed=self._membercount_embed(interaction.user, interaction.guild))

    @app_commands.command(name="afk", description="Set your AFK status in this server")
    @app_commands.describe(reason="Optional AFK message")
    async def afk_slash(self, interaction: discord.Interaction, reason: str = "AFK"):
        if not interaction.guild:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("Run this inside a server.", interaction.user),
                ephemeral=True,
            )
        self.afk_users[(interaction.guild.id, interaction.user.id)] = reason
        await interaction.response.send_message(
            embed=CodyEmbed.success(f"You are now AFK: `{reason}`", interaction.user)
        )

    @app_commands.command(name="poll", description="Create a quick Yes/No reaction poll")
    @app_commands.describe(question="Poll question")
    async def poll_slash(self, interaction: discord.Interaction, question: str):
        embed = CodyEmbed(
            style="gold",
            title=f"{EMOJIS['announce']} Poll",
            description=(
                f"{EMOJIS['arrow_white']} **{question}**\n\n"
                f"{EMOJIS['tick']} Yes\n"
                f"{EMOJIS['cross']} No"
            ),
            user=interaction.user,
        )
        await interaction.response.send_message(embed=embed)
        msg = await interaction.original_response()
        await msg.add_reaction(EMOJIS["tick"])
        await msg.add_reaction(EMOJIS["cross"])

    # --- Prefix Commands (!) ---

    @commands.command(name="help", aliases=["h", "cmds"])
    async def help_prefix(self, ctx: commands.Context):
        await ctx.send(embed=self._help_embed(ctx.author, ctx.guild))

    @commands.command(name="userinfo", aliases=["ui", "whois"])
    @commands.guild_only()
    async def userinfo_prefix(self, ctx: commands.Context, member: discord.Member | None = None):
        await ctx.send(embed=self._userinfo_embed(ctx.author, member or ctx.author))

    @commands.command(name="serverinfo", aliases=["si"])
    @commands.guild_only()
    async def serverinfo_prefix(self, ctx: commands.Context):
        await ctx.send(embed=self._serverinfo_embed(ctx.author, ctx.guild))

    @commands.command(name="avatar", aliases=["av", "pfp"])
    async def avatar_prefix(self, ctx: commands.Context, user: discord.User | None = None):
        await ctx.send(embed=self._avatar_embed(ctx.author, user or ctx.author))

    @commands.command(name="membercount", aliases=["mc"])
    @commands.guild_only()
    async def membercount_prefix(self, ctx: commands.Context):
        await ctx.send(embed=self._membercount_embed(ctx.author, ctx.guild))

    @commands.command(name="afk")
    @commands.guild_only()
    async def afk_prefix(self, ctx: commands.Context, *, reason: str = "AFK"):
        self.afk_users[(ctx.guild.id, ctx.author.id)] = reason
        await ctx.send(embed=CodyEmbed.success(f"You are now AFK: `{reason}`", ctx.author))

    @commands.command(name="poll")
    async def poll_prefix(self, ctx: commands.Context, *, question: str):
        embed = CodyEmbed(
            style="gold",
            title=f"{EMOJIS['announce']} Poll",
            description=(
                f"{EMOJIS['arrow_white']} **{question}**\n\n"
                f"{EMOJIS['tick']} Yes\n"
                f"{EMOJIS['cross']} No"
            ),
            user=ctx.author,
        )
        msg = await ctx.send(embed=embed)
        await msg.add_reaction(EMOJIS["tick"])
        await msg.add_reaction(EMOJIS["cross"])


async def setup(bot):
    await bot.add_cog(Utility(bot))
      
