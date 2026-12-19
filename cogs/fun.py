import random
import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed


class ProposalView(discord.ui.View):
    def __init__(self, cog: "FunCog", proposer: discord.Member, target: discord.Member, kind: str = "marry"):
        super().__init__(timeout=60)
        self.cog = cog
        self.proposer = proposer
        self.target = target
        self.kind = kind
        self.resolved = False

    def _disable_all(self):
        for child in self.children:
            child.disabled = True

    @discord.ui.button(label="Accept", style=discord.ButtonStyle.success)
    async def accept(self, interaction: discord.Interaction, _button: discord.ui.Button):
        if interaction.user.id != self.target.id:
            return await interaction.response.send_message(
                embed=CodyEmbed.error(f"Only {self.target.mention} can respond to this proposal.", interaction.user),
                ephemeral=True,
            )
        if self.resolved:
            return await interaction.response.defer()
        self.resolved = True
        self._disable_all()

        guild_id = interaction.guild.id
        marriages = self.cog.marriages.setdefault(guild_id, {})
        marriages[self.proposer.id] = self.target.id
        marriages[self.target.id] = self.proposer.id

        embed = CodyEmbed(
            title=f"{EMOJIS['couple']} Congratulations!",
            description=(
                f"{EMOJIS['i_love_u']} {self.target.mention} accepted {self.proposer.mention}'s proposal!\n"
                f"{EMOJIS['love_pack']} You are now **married**!"
            ),
            style="gold",
            user=self.proposer,
        )
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="Decline", style=discord.ButtonStyle.danger)
    async def decline(self, interaction: discord.Interaction, _button: discord.ui.Button):
        if interaction.user.id != self.target.id:
            return await interaction.response.send_message(
                embed=CodyEmbed.error(f"Only {self.target.mention} can respond to this proposal.", interaction.user),
                ephemeral=True,
            )
        if self.resolved:
            return await interaction.response.defer()
        self.resolved = True
        self._disable_all()

        embed = CodyEmbed(
            title=f"{EMOJIS['cross']} Proposal Declined",
            description=f"{self.target.mention} declined {self.proposer.mention}'s proposal.",
            style="error",
            user=self.proposer,
        )
        await interaction.response.edit_message(embed=embed, view=self)

    async def on_timeout(self):
        if not self.resolved:
            self._disable_all()


class FunCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # Zero-database in-memory storage per guild
        # crushes: {guild_id: {user_id: crush_user_id}}
        self.crushes: dict[int, dict[int, int]] = {}
        # marriages: {guild_id: {user_id: partner_user_id}}
        self.marriages: dict[int, dict[int, int]] = {}

    def _loveship_embed(self, u1: discord.abc.User, u2: discord.abc.User, requester: discord.abc.User) -> CodyEmbed:
        # Deterministic percentage per pair so it feels consistent
        seed = min(u1.id, u2.id) + max(u1.id, u2.id)
        pct = random.Random(seed).randint(1, 100)
        filled = round(pct / 10)
        bar = "█" * filled + "░" * (10 - filled)

        if pct >= 85:
            verdict = "Soulmates!"
        elif pct >= 60:
            verdict = "Great Match!"
        elif pct >= 35:
            verdict = "Could Work!"
        else:
            verdict = "Just Friends..."

        return CodyEmbed(
            title=f"{EMOJIS['ship']} LoveShip",
            description=(
                f"{u1.mention} {EMOJIS['heart_camo']} {u2.mention}\n\n"
                f"**Compatibility:** **`{pct}%`**\n"
                f"`[{bar}]` — **{verdict}**"
            ),
            style="gold",
            user=requester,
            footer_text="Cody • Fun",
        )

    # ---------------- Crush ---------------- #

    @commands.group(name="crush", invoke_without_command=True)
    @commands.guild_only()
    async def crush_group(self, ctx: commands.Context):
        crush_id = self.crushes.get(ctx.guild.id, {}).get(ctx.author.id)
        if crush_id:
            desc = f"{EMOJIS['heart_camo']} Your current crush is <@{crush_id}>."
        else:
            desc = f"{EMOJIS['bullet']} You don't have a crush set.\nUse `.crush add @user` or `.crush remove`."
        await ctx.reply(
            embed=CodyEmbed(title=f"{EMOJIS['love_pack']} Crush", description=desc, style="gold", user=ctx.author),
            mention_author=False,
        )

    @crush_group.command(name="add")
    @commands.guild_only()
    async def crush_add(self, ctx: commands.Context, member: discord.Member):
        if member.id == ctx.author.id:
            return await ctx.reply(embed=CodyEmbed.error("You can't set yourself as your crush.", ctx.author), mention_author=False)
        self.crushes.setdefault(ctx.guild.id, {})[ctx.author.id] = member.id
        await ctx.reply(
            embed=CodyEmbed.success(f"{EMOJIS['heart_camo']} Set your crush to {member.mention}!", ctx.author),
            mention_author=False,
        )

    @crush_group.command(name="remove", aliases=["rm", "clear"])
    @commands.guild_only()
    async def crush_remove(self, ctx: commands.Context):
        removed = self.crushes.setdefault(ctx.guild.id, {}).pop(ctx.author.id, None)
        if not removed:
            return await ctx.reply(embed=CodyEmbed.warn("You don't have a crush set.", ctx.author), mention_author=False)
        await ctx.reply(
            embed=CodyEmbed.success(f"Removed <@{removed}> from your crush.", ctx.author),
            mention_author=False,
        )

    @app_commands.command(name="crush", description="Add or remove your crush")
    @app_commands.guild_only()
    @app_commands.choices(action=[
        app_commands.Choice(name="add", value="add"),
        app_commands.Choice(name="remove", value="remove"),
    ])
    async def crush_slash(self, interaction: discord.Interaction, action: str, member: discord.Member | None = None):
        guild_crushes = self.crushes.setdefault(interaction.guild.id, {})
        if action == "add":
            if not member:
                return await interaction.response.send_message(embed=CodyEmbed.error("Please select a member.", interaction.user), ephemeral=True)
            if member.id == interaction.user.id:
                return await interaction.response.send_message(embed=CodyEmbed.error("You can't set yourself as your crush.", interaction.user), ephemeral=True)
            guild_crushes[interaction.user.id] = member.id
            return await interaction.response.send_message(embed=CodyEmbed.success(f"{EMOJIS['heart_camo']} Set your crush to {member.mention}!", interaction.user))

        removed = guild_crushes.pop(interaction.user.id, None)
        if not removed:
            return await interaction.response.send_message(embed=CodyEmbed.warn("You don't have a crush set.", interaction.user))
        await interaction.response.send_message(embed=CodyEmbed.success(f"Removed <@{removed}> from your crush.", interaction.user))

    # ---------------- Propose & Marry ---------------- #

    async def _send_proposal(self, guild: discord.Guild, author: discord.Member, target: discord.Member, respond_fn):
        if target.id == author.id:
            return await respond_fn(embed=CodyEmbed.error("You can't marry yourself!", author))
        if target.bot:
            return await respond_fn(embed=CodyEmbed.error("You can't marry a bot!", author))

        marriages = self.marriages.setdefault(guild.id, {})
        if author.id in marriages:
            return await respond_fn(embed=CodyEmbed.warn(f"You are already married to <@{marriages[author.id]}>!", author))
        if target.id in marriages:
            return await respond_fn(embed=CodyEmbed.warn(f"{target.mention} is already married to <@{marriages[target.id]}>!", author))

        embed = CodyEmbed(
            title=f"{EMOJIS['i_love_u']} Marriage Proposal",
            description=f"{author.mention} has proposed to {target.mention}!\nDo you accept?",
            style="gold",
            user=author,
        )
        await respond_fn(embed=embed, view=ProposalView(self, author, target))

    @commands.command(name="propose")
    @commands.guild_only()
    async def propose_prefix(self, ctx: commands.Context, member: discord.Member):
        await self._send_proposal(ctx.guild, ctx.author, member, lambda **kw: ctx.reply(mention_author=False, **kw))

    @commands.command(name="marry")
    @commands.guild_only()
    async def marry_prefix(self, ctx: commands.Context, member: discord.Member):
        await self._send_proposal(ctx.guild, ctx.author, member, lambda **kw: ctx.reply(mention_author=False, **kw))

    @app_commands.command(name="propose", description="Propose to a member")
    @app_commands.guild_only()
    async def propose_slash(self, interaction: discord.Interaction, member: discord.Member):
        await self._send_proposal(interaction.guild, interaction.user, member, lambda **kw: interaction.response.send_message(**kw))

    @app_commands.command(name="marry", description="Marry a member")
    @app_commands.guild_only()
    async def marry_slash(self, interaction: discord.Interaction, member: discord.Member):
        await self._send_proposal(interaction.guild, interaction.user, member, lambda **kw: interaction.response.send_message(**kw))

    # ---------------- Divorce ---------------- #

    @commands.command(name="divorce")
    @commands.guild_only()
    async def divorce_prefix(self, ctx: commands.Context):
        marriages = self.marriages.setdefault(ctx.guild.id, {})
        partner_id = marriages.pop(ctx.author.id, None)
        if not partner_id:
            return await ctx.reply(embed=CodyEmbed.warn("You are not married to anyone.", ctx.author), mention_author=False)
        marriages.pop(partner_id, None)
        await ctx.reply(embed=CodyEmbed.success(f"You divorced <@{partner_id}>.", ctx.author), mention_author=False)

    @app_commands.command(name="divorce", description="Divorce your current partner")
    @app_commands.guild_only()
    async def divorce_slash(self, interaction: discord.Interaction):
        marriages = self.marriages.setdefault(interaction.guild.id, {})
        partner_id = marriages.pop(interaction.user.id, None)
        if not partner_id:
            return await interaction.response.send_message(embed=CodyEmbed.warn("You are not married to anyone.", interaction.user))
        marriages.pop(partner_id, None)
        await interaction.response.send_message(embed=CodyEmbed.success(f"You divorced <@{partner_id}>.", interaction.user))

    # ---------------- LoveShip ---------------- #

    @commands.command(name="loveship", aliases=["ship"])
    @commands.guild_only()
    async def loveship_prefix(self, ctx: commands.Context, user1: discord.Member, user2: discord.Member | None = None):
        target1 = ctx.author if user2 is None else user1
        target2 = user1 if user2 is None else user2
        await ctx.reply(embed=self._loveship_embed(target1, target2, ctx.author), mention_author=False)

    @app_commands.command(name="loveship", description="Check love compatibility between two members")
    @app_commands.guild_only()
    async def loveship_slash(self, interaction: discord.Interaction, user1: discord.Member, user2: discord.Member | None = None):
        target1 = interaction.user if user2 is None else user1
        target2 = user1 if user2 is None else user2
        await interaction.response.send_message(embed=self._loveship_embed(target1, target2, interaction.user))


async def setup(bot: commands.Bot):
    await bot.add_cog(FunCog(bot))
