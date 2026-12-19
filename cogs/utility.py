from collections import defaultdict
import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS, OWNER_IDS
from utils.embeds import CodyEmbed
from utils.prefix import CUSTOM_PREFIX, NORMAL_PREFIX, allows_noprefix


def _is_admin_or_owner(member: discord.Member) -> bool:
    return (
        member.id in OWNER_IDS
        or member.guild_permissions.manage_guild
        or member.guild_permissions.administrator
    )


def _build_home_embed(user: discord.abc.User) -> CodyEmbed:
    vip_note = (
        f"{EMOJIS['tick']} **VIP No-Prefix:** Active (`help`, `si`, `i`, etc.)"
        if allows_noprefix(user.id)
        else f"{EMOJIS['bullet']} **VIP No-Prefix:** Locked"
    )
    embed = CodyEmbed(
        title=f"{EMOJIS['crown']} Cody — Help Menu",
        description=(
            f"Welcome {user.mention}! Select a category from the dropdown below.\n\n"
            f"**Prefixes**\n"
            f"{EMOJIS['arrow_white']} Normal: `{NORMAL_PREFIX}` (e.g. `/help`)\n"
            f"{EMOJIS['arrow_white']} Custom: `{CUSTOM_PREFIX}` (e.g. `.help`)\n"
            f"{EMOJIS['arrow_white']} {vip_note}\n"
        ),
        style="gold",
        user=user,
        footer_text="Cody • Use the dropdown to browse commands",
    )
    embed.add_field(
        name=f"{EMOJIS['bot_badge']} Utility",
        value=(
            f"{EMOJIS['bullet']} `help`, `si`, `i`, `lbi`, `lbm`\n"
            f"{EMOJIS['bullet']} `userinfo`, `avatar`\n"
            f"{EMOJIS['bullet']} `rmi`, `ri`, `rsi`, `rmm`, `rm`, `rsm`"
        ),
        inline=True,
    )
    embed.add_field(
        name=f"{EMOJIS['games']} Games",
        value=f"{EMOJIS['bullet']} Coming soon",
        inline=True,
    )
    embed.add_field(
        name=f"{EMOJIS['pepe']} Fun",
        value=f"{EMOJIS['bullet']} Coming soon",
        inline=True,
    )
    return embed


def _build_category_embed(category: str, user: discord.abc.User) -> CodyEmbed:
    if category == "home":
        return _build_home_embed(user)

    if category == "utility":
        return CodyEmbed(
            title=f"{EMOJIS['bot_badge']} Utility Commands",
            description=(
                f"{EMOJIS['arrow_white']} **`help`** — Opens the interactive help menu\n"
                f"{EMOJIS['arrow_white']} **`si` / `serverinfo`** — Server info & stats\n"
                f"{EMOJIS['arrow_white']} **`i` / `/invite`** — Check invite count\n"
                f"{EMOJIS['arrow_white']} **`lbi`** — Invite leaderboard\n"
                f"{EMOJIS['arrow_white']} **`lbm`** — Message leaderboard\n"
                f"{EMOJIS['arrow_white']} **`userinfo`** — Member details & roles\n"
                f"{EMOJIS['arrow_white']} **`avatar`** — Full-size user avatar\n\n"
                f"**Reset Commands**\n"
                f"{EMOJIS['bullet']} **`rmi`** / **`rmm`** — Reset your own invites / messages\n"
                f"{EMOJIS['bullet']} **`ri @user`** / **`rm @user`** — *(Admin)* Reset a user's invites / messages\n"
                f"{EMOJIS['bullet']} **`rsi`** / **`rsm`** — *(Admin)* Reset all server invites / messages"
            ),
            style="gold",
            user=user,
            footer_text="Cody • Utility",
        )

    if category == "games":
        return CodyEmbed(
            title=f"{EMOJIS['games']} Games Commands",
            description=(
                f"{EMOJIS['clock']} No games added yet.\n"
                f"{EMOJIS['bullet']} We'll add them one by one cleanly."
            ),
            style="gold",
            user=user,
            footer_text="Cody • Games",
        )

    return CodyEmbed(
        title=f"{EMOJIS['pepe']} Fun Commands",
        description=(
            f"{EMOJIS['clock']} Fun commands coming soon.\n"
            f"{EMOJIS['bullet']} Stay tuned!"
        ),
        style="gold",
        user=user,
        footer_text="Cody • Fun",
    )


class HelpSelect(discord.ui.Select):
    def __init__(self, author_id: int):
        self.author_id = author_id
        options = [
            discord.SelectOption(
                label="Overview",
                value="home",
                description="Bot prefixes and module summary",
                emoji=discord.PartialEmoji.from_str(EMOJIS["crown"]),
            ),
            discord.SelectOption(
                label="Utility",
                value="utility",
                description="Server, user, invites & message commands",
                emoji=discord.PartialEmoji.from_str(EMOJIS["bot_badge"]),
            ),
            discord.SelectOption(
                label="Games",
                value="games",
                description="Multiplayer & mini-games",
                emoji=discord.PartialEmoji.from_str(EMOJIS["games"]),
            ),
            discord.SelectOption(
                label="Fun",
                value="fun",
                description="Casual & social commands",
                emoji=discord.PartialEmoji.from_str(EMOJIS["pepe"]),
            ),
        ]
        super().__init__(
            placeholder="Choose a command category...",
            min_values=1,
            max_values=1,
            options=options,
        )

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.author_id:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("Only the person who ran `help` can use this menu.", interaction.user),
                ephemeral=True,
            )
        embed = _build_category_embed(self.values[0], interaction.user)
        await interaction.response.edit_message(embed=embed, view=self.view)


class HelpView(discord.ui.View):
    def __init__(self, author_id: int, timeout: float = 120):
        super().__init__(timeout=timeout)
        self.add_item(HelpSelect(author_id))

    async def on_timeout(self):
        for child in self.children:
            child.disabled = True


class UtilityCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.messages: dict[int, dict[int, int]] = defaultdict(lambda: defaultdict(int))
        self.invites: dict[int, dict[int, int]] = defaultdict(lambda: defaultdict(int))
        self._invite_cache: dict[int, dict[str, int]] = {}

    @commands.Cog.listener()
    async def on_ready(self):
        for guild in self.bot.guilds:
            await self._cache_guild_invites(guild)

    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild):
        await self._cache_guild_invites(guild)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        self.messages[message.guild.id][message.author.id] += 1

    @commands.Cog.listener()
    async def on_invite_create(self, invite: discord.Invite):
        if invite.guild:
            self._invite_cache.setdefault(invite.guild.id, {})[invite.code] = invite.uses or 0

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        guild = member.guild
        old_cache = self._invite_cache.get(guild.id, {})
        try:
            new_invites = await guild.invites()
        except discord.Forbidden:
            return

        used_inviter = None
        new_cache: dict[str, int] = {}
        for inv in new_invites:
            uses = inv.uses or 0
            new_cache[inv.code] = uses
            if uses > old_cache.get(inv.code, 0) and inv.inviter:
                used_inviter = inv.inviter

        self._invite_cache[guild.id] = new_cache
        if used_inviter:
            self.invites[guild.id][used_inviter.id] += 1

    async def _cache_guild_invites(self, guild: discord.Guild):
        try:
            invs = await guild.invites()
            self._invite_cache[guild.id] = {inv.code: (inv.uses or 0) for inv in invs}
            for inv in invs:
                if inv.inviter and inv.uses:
                    current = self.invites[guild.id].get(inv.inviter.id, 0)
                    if current == 0:
                        self.invites[guild.id][inv.inviter.id] = inv.uses
        except discord.Forbidden:
            pass

    def _serverinfo_embed(self, guild: discord.Guild, requester: discord.abc.User) -> CodyEmbed:
        embed = CodyEmbed(
            title=f"{EMOJIS['crown']} {guild.name}",
            description=f"{EMOJIS['bullet']} **ID:** `{guild.id}`",
            style="gold",
            user=requester,
            footer_text="Cody • Server Info",
        )
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        embed.add_field(name=f"{EMOJIS['crown_gold']} Owner", value=f"{guild.owner.mention if guild.owner else 'Unknown'}", inline=True)
        embed.add_field(name=f"{EMOJIS['couple']} Members", value=f"`{guild.member_count}`", inline=True)
        embed.add_field(name=f"{EMOJIS['prism']} Boosts", value=f"Level `{guild.premium_tier}` (`{guild.premium_subscription_count}` boosts)", inline=True)
        embed.add_field(name=f"{EMOJIS['tickets']} Channels", value=f"`{len(guild.text_channels)}` text • `{len(guild.voice_channels)}` voice", inline=True)
        embed.add_field(name=f"{EMOJIS['shield_ok']} Roles", value=f"`{len(guild.roles)}`", inline=True)
        embed.add_field(name=f"{EMOJIS['clock']} Created", value=f"<t:{int(guild.created_at.timestamp())}:R>", inline=True)
        return embed

    def _invite_embed(self, guild: discord.Guild, target: discord.abc.User, requester: discord.abc.User) -> CodyEmbed:
        count = self.invites[guild.id].get(target.id, 0)
        return CodyEmbed(
            title=f"{EMOJIS['link']} Invites — {target.display_name}",
            description=f"{target.mention} currently has **`{count}`** invite(s) in **{guild.name}**.",
            style="gold",
            user=requester,
            footer_text="Cody • Invite Tracker",
        )

    def _leaderboard_embed(self, guild: discord.Guild, kind: str, requester: discord.abc.User) -> CodyEmbed:
        data = self.invites[guild.id] if kind == "invites" else self.messages[guild.id]
        sorted_items = sorted(data.items(), key=lambda x: x[1], reverse=True)[:10]

        if not sorted_items:
            desc = f"{EMOJIS['clock']} No {kind} recorded yet."
        else:
            lines = [
                f"{EMOJIS['trophy'] if rank == 1 else EMOJIS['bullet']} **`#{rank}`** <@{uid}> — **`{count}`** {kind}"
                for rank, (uid, count) in enumerate(sorted_items, start=1)
            ]
            desc = "\n".join(lines)

        title_icon = EMOJIS["link"] if kind == "invites" else EMOJIS["bot_badge"]
        return CodyEmbed(
            title=f"{title_icon} {guild.name} — {kind.title()} Leaderboard",
            description=desc,
            style="gold",
            user=requester,
            footer_text="Cody • Top 10",
        )

    def _userinfo_embed(self, member: discord.Member, requester: discord.abc.User) -> CodyEmbed:
        roles = [r.mention for r in reversed(member.roles[1:])]
        role_text = ", ".join(roles[:8]) if roles else "None"
        if len(roles) > 8:
            role_text += f" +{len(roles) - 8} more"

        embed = CodyEmbed(
            title=f"{EMOJIS['bot_badge']} {member}",
            description=f"{EMOJIS['bullet']} **ID:** `{member.id}`",
            style="gold",
            user=requester,
            footer_text="Cody • User Info",
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name=f"{EMOJIS['clock']} Account Created", value=f"<t:{int(member.created_at.timestamp())}:R>", inline=True)
        embed.add_field(name=f"{EMOJIS['arrow_white']} Joined Server", value=f"<t:{int(member.joined_at.timestamp())}:R>" if member.joined_at else "Unknown", inline=True)
        embed.add_field(name=f"{EMOJIS['crown_gold']} Top Role", value=member.top_role.mention, inline=True)
        embed.add_field(name=f"{EMOJIS['shield_ok']} Roles ({len(roles)})", value=role_text, inline=False)
        return embed

    def _avatar_embed(self, user: discord.abc.User, requester: discord.abc.User) -> CodyEmbed:
        url = user.display_avatar.url
        embed = CodyEmbed(
            title=f"{EMOJIS['prism']} {user.display_name}'s Avatar",
            description=f"[Download Avatar]({url})",
            style="gold",
            user=requester,
            footer_text="Cody • Avatar",
        )
        embed.set_image(url=url)
        return embed

    @commands.command(name="help", aliases=["h"])
    async def help_prefix(self, ctx: commands.Context):
        await ctx.reply(embed=_build_home_embed(ctx.author), view=HelpView(ctx.author.id), mention_author=False)

    @app_commands.command(name="help", description="Show Cody's interactive help menu")
    async def help_slash(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=_build_home_embed(interaction.user), view=HelpView(interaction.user.id))

    @commands.command(name="serverinfo", aliases=["si"])
    @commands.guild_only()
    async def serverinfo_prefix(self, ctx: commands.Context):
        await ctx.reply(embed=self._serverinfo_embed(ctx.guild, ctx.author), mention_author=False)

    @app_commands.command(name="serverinfo", description="Show information about this server")
    @app_commands.guild_only()
    async def serverinfo_slash(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=self._serverinfo_embed(interaction.guild, interaction.user))

    @commands.command(name="invites", aliases=["i", "invite"])
    @commands.guild_only()
    async def invites_prefix(self, ctx: commands.Context, member: discord.Member | None = None):
        await ctx.reply(embed=self._invite_embed(ctx.guild, member or ctx.author, ctx.author), mention_author=False)

    @app_commands.command(name="invite", description="Check invite count for yourself or a member")
    @app_commands.guild_only()
    async def invite_slash(self, interaction: discord.Interaction, member: discord.Member | None = None):
        await interaction.response.send_message(embed=self._invite_embed(interaction.guild, member or interaction.user, interaction.user))

    @commands.command(name="lbi")
    @commands.guild_only()
    async def lbi_prefix(self, ctx: commands.Context):
        await ctx.reply(embed=self._leaderboard_embed(ctx.guild, "invites", ctx.author), mention_author=False)

    @commands.command(name="lbm")
    @commands.guild_only()
    async def lbm_prefix(self, ctx: commands.Context):
        await ctx.reply(embed=self._leaderboard_embed(ctx.guild, "messages", ctx.author), mention_author=False)

    @commands.group(name="leaderboard", aliases=["lb"], invoke_without_command=True)
    @commands.guild_only()
    async def leaderboard_group(self, ctx: commands.Context):
        await ctx.reply(embed=CodyEmbed.warn("Use `leaderboard invites` (`lbi`) or `leaderboard message` (`lbm`).", ctx.author), mention_author=False)

    @leaderboard_group.command(name="invites", aliases=["invite", "i"])
    @commands.guild_only()
    async def leaderboard_invites(self, ctx: commands.Context):
        await ctx.reply(embed=self._leaderboard_embed(ctx.guild, "invites", ctx.author), mention_author=False)

    @leaderboard_group.command(name="message", aliases=["messages", "m"])
    @commands.guild_only()
    async def leaderboard_messages(self, ctx: commands.Context):
        await ctx.reply(embed=self._leaderboard_embed(ctx.guild, "messages", ctx.author), mention_author=False)

    @app_commands.command(name="lbi", description="Show the server invite leaderboard")
    @app_commands.guild_only()
    async def lbi_slash(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=self._leaderboard_embed(interaction.guild, "invites", interaction.user))

    @app_commands.command(name="lbm", description="Show the server message leaderboard")
    @app_commands.guild_only()
    async def lbm_slash(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=self._leaderboard_embed(interaction.guild, "messages", interaction.user))

    @commands.command(name="userinfo", aliases=["ui"])
    @commands.guild_only()
    async def userinfo_prefix(self, ctx: commands.Context, member: discord.Member | None = None):
        await ctx.reply(embed=self._userinfo_embed(member or ctx.author, ctx.author), mention_author=False)

    @app_commands.command(name="userinfo", description="Show information about a member")
    @app_commands.guild_only()
    async def userinfo_slash(self, interaction: discord.Interaction, member: discord.Member | None = None):
        await interaction.response.send_message(embed=self._userinfo_embed(member or interaction.user, interaction.user))

    @commands.command(name="avatar", aliases=["av"])
    async def avatar_prefix(self, ctx: commands.Context, user: discord.User | None = None):
        await ctx.reply(embed=self._avatar_embed(user or ctx.author, ctx.author), mention_author=False)

    @app_commands.command(name="avatar", description="Show a user's avatar")
    async def avatar_slash(self, interaction: discord.Interaction, user: discord.User | None = None):
        await interaction.response.send_message(embed=self._avatar_embed(user or interaction.user, interaction.user))

    @commands.command(name="rmi")
    @commands.guild_only()
    async def rmi_prefix(self, ctx: commands.Context):
        self.invites[ctx.guild.id].pop(ctx.author.id, None)
        await ctx.reply(embed=CodyEmbed.success("Reset your invite count to **`0`**.", ctx.author), mention_author=False)

    @commands.command(name="ri")
    @commands.guild_only()
    async def ri_prefix(self, ctx: commands.Context, member: discord.Member):
        if not _is_admin_or_owner(ctx.author):
            return await ctx.reply(embed=CodyEmbed.error("You need `Manage Server` permission to do that.", ctx.author), mention_author=False)
        self.invites[ctx.guild.id].pop(member.id, None)
        await ctx.reply(embed=CodyEmbed.success(f"Reset {member.mention}'s invite count to **`0`**.", ctx.author), mention_author=False)

    @commands.command(name="rsi")
    @commands.guild_only()
    async def rsi_prefix(self, ctx: commands.Context):
        if not _is_admin_or_owner(ctx.author):
            return await ctx.reply(embed=CodyEmbed.error("You need `Manage Server` permission to do that.", ctx.author), mention_author=False)
        self.invites[ctx.guild.id].clear()
        await ctx.reply(embed=CodyEmbed.success(f"Reset all invite counts in **{ctx.guild.name}**.", ctx.author), mention_author=False)

    @commands.command(name="rmm")
    @commands.guild_only()
    async def rmm_prefix(self, ctx: commands.Context):
        self.messages[ctx.guild.id].pop(ctx.author.id, None)
        await ctx.reply(embed=CodyEmbed.success("Reset your message count to **`0`**.", ctx.author), mention_author=False)

    @commands.command(name="rm")
    @commands.guild_only()
    async def rm_prefix(self, ctx: commands.Context, member: discord.Member):
        if not _is_admin_or_owner(ctx.author):
            return await ctx.reply(embed=CodyEmbed.error("You need `Manage Server` permission to do that.", ctx.author), mention_author=False)
        self.messages[ctx.guild.id].pop(member.id, None)
        await ctx.reply(embed=CodyEmbed.success(f"Reset {member.mention}'s message count to **`0`**.", ctx.author), mention_author=False)

    @commands.command(name="rsm")
    @commands.guild_only()
    async def rsm_prefix(self, ctx: commands.Context):
        if not _is_admin_or_owner(ctx.author):
            return await ctx.reply(embed=CodyEmbed.error("You need `Manage Server` permission to do that.", ctx.author), mention_author=False)
        self.messages[ctx.guild.id].clear()
        await ctx.reply(embed=CodyEmbed.success(f"Re
