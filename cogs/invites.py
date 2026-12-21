import datetime
import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed

FAKE_ACCOUNT_DAYS = 7


class InvitesCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # Cached invite uses: {guild_id: {invite_code: uses}}
        self.invite_cache: dict[int, dict[str, int]] = {}
        # Who invited whom: {guild_id: {member_id: inviter_id}}
        self.inviter_map: dict[int, dict[int, int]] = {}
        # Members who have previously joined & left: {guild_id: set(member_id)}
        self.ever_left: dict[int, set[int]] = {}
        # Stats per inviter: {guild_id: {user_id: {joined, real, fake, rejoin, leaved}}}
        self.stats: dict[int, dict[int, dict[str, int]]] = {}

    def _get_user_stats(self, guild_id: int, user_id: int) -> dict[str, int]:
        guild_stats = self.stats.setdefault(guild_id, {})
        if user_id not in guild_stats:
            guild_stats[user_id] = {
                "joined": 0,
                "real": 0,
                "fake": 0,
                "rejoin": 0,
                "leaved": 0,
            }
        return guild_stats[user_id]

    async def _cache_guild_invites(self, guild: discord.Guild) -> None:
        try:
            invites = await guild.invites()
            self.invite_cache[guild.id] = {inv.code: (inv.uses or 0) for inv in invites}
        except (discord.Forbidden, discord.HTTPException):
            pass

    @commands.Cog.listener()
    async def on_ready(self):
        for guild in self.bot.guilds:
            await self._cache_guild_invites(guild)

    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild):
        await self._cache_guild_invites(guild)

    @commands.Cog.listener()
    async def on_invite_create(self, invite: discord.Invite):
        if invite.guild:
            self.invite_cache.setdefault(invite.guild.id, {})[invite.code] = invite.uses or 0

    @commands.Cog.listener()
    async def on_invite_delete(self, invite: discord.Invite):
        if invite.guild and invite.guild.id in self.invite_cache:
            self.invite_cache[invite.guild.id].pop(invite.code, None)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        guild = member.guild
        old_invites = self.invite_cache.get(guild.id, {})
        try:
            new_invites = await guild.invites()
        except (discord.Forbidden, discord.HTTPException):
            return

        used_inviter = None
        for inv in new_invites:
            old_uses = old_invites.get(inv.code, 0)
            if (inv.uses or 0) > old_uses:
                used_inviter = inv.inviter
                break

        self.invite_cache[guild.id] = {inv.code: (inv.uses or 0) for inv in new_invites}

        if not used_inviter:
            return

        s = self._get_user_stats(guild.id, used_inviter.id)
        s["joined"] += 1
        self.inviter_map.setdefault(guild.id, {})[member.id] = used_inviter.id

        account_age = discord.utils.utcnow() - member.created_at
        is_fake = account_age < datetime.timedelta(days=FAKE_ACCOUNT_DAYS)
        is_rejoin = member.id in self.ever_left.get(guild.id, set())

        if is_fake:
            s["fake"] += 1
        elif is_rejoin:
            s["rejoin"] += 1
        else:
            s["real"] += 1

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        guild_id = member.guild.id
        self.ever_left.setdefault(guild_id, set()).add(member.id)

        inviter_id = self.inviter_map.get(guild_id, {}).pop(member.id, None)
        if inviter_id:
            s = self._get_user_stats(guild_id, inviter_id)
            s["leaved"] += 1

    def _build_invite_embed(self, target: discord.Member, author: discord.abc.User) -> CodyEmbed:
        s = self._get_user_stats(target.guild.id, target.id)
        joined = s["joined"]
        real = s["real"]
        fake = s["fake"]
        rejoin = s["rejoin"]
        leaved = s["leaved"]
        total = max(0, real + rejoin - leaved)

        desc = (
            f"> {EMOJIS.get('arrow_white', '»')} **Joined:** `{joined}`\n"
            f"> {EMOJIS.get('arrow_white', '»')} **Real:** `{real}`\n"
            f"> {EMOJIS.get('arrow_white', '»')} **Fake:** `{fake}`\n"
            f"> {EMOJIS.get('arrow_white', '»')} **Rejoin:** `{rejoin}`\n"
            f"> {EMOJIS.get('arrow_white', '»')} **Leaved:** `{leaved}`\n"
            f"> {EMOJIS.get('bullet', '•')} **Total:** `{total}`"
        )

        embed = CodyEmbed(
            title=f"{EMOJIS.get('bot_badge', '📨')} Invites — {target.display_name}",
            description=desc,
            style="gold",
            user=author,
            footer_text="Cody • Live Invite Tracker",
        )
        embed.set_thumbnail(url=target.display_avatar.url)
        return embed

    # ---------------- .i / i / .invites ---------------- #

    @commands.command(name="i", aliases=["invite", "invites"], help="Show invite stats for a member.")
    @commands.guild_only()
    async def invite_prefix(self, ctx: commands.Context, member: discord.Member | None = None):
        target = member or ctx.author
        await ctx.reply(embed=self._build_invite_embed(target, ctx.author), mention_author=False)

    # ---------------- /invite ---------------- #

    @app_commands.command(name="invite", description="Show invite stats (Joined, Real, Fake, Rejoin, Leaved, Total)")
    @app_commands.guild_only()
    async def invite_slash(self, interaction: discord.Interaction, member: discord.Member | None = None):
        target = member or interaction.user
        await interaction.response.send_message(embed=self._build_invite_embed(target, interaction.user))


async def setup(bot: commands.Bot):
    await bot.add_cog(InvitesCog(bot))
