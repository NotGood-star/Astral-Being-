import random
import discord
from discord import app_commands
from discord.ext import commands
from config import EMOJIS
from utils.embeds import CodyEmbed

EIGHT_BALL_ANSWERS = [
    "Yes, definitely.",
    "Without a doubt.",
    "Signs point to yes.",
    "Ask again later.",
    "Better not tell you now.",
    "Concentrate and ask again.",
    "Don't count on it.",
    "My sources say no.",
    "Very doubtful.",
]

ROASTS = [
    "You bring everyone so much joy... when you leave the voice channel.",
    "I'd agree with you, but then we'd both be wrong.",
    "You have the Wi-Fi signal strength of a potato in a basement.",
    "If laziness were an Olympic sport, you'd come in fourth so you wouldn't have to walk up to the podium.",
    "You're the reason shampoo bottles have instructions.",
    "Your secrets are always safe with me—I never even listen when you talk.",
]

JOKES = [
    "Why do programmers prefer dark mode? Because light attracts bugs.",
    "I told my computer I needed a break, and now it won't stop sending me Kit-Kat ads.",
    "Why was the JavaScript developer sad? Because he didn't Node how to Express himself.",
    "Parallel lines have so much in common. It's a shame they'll never meet.",
    "I tried to catch fog yesterday. Mist.",
]


class MarryProposalView(discord.ui.View):
    def __init__(self, cog: "Fun", proposer: discord.Member, target: discord.Member):
        super().__init__(timeout=60)
        self.cog = cog
        self.proposer = proposer
        self.target = target
        self.decided = False

    @discord.ui.button(label="Accept", style=discord.ButtonStyle.success)
    async def accept_btn(self, interaction: discord.Interaction, _button: discord.ui.Button):
        if interaction.user.id != self.target.id:
            return await interaction.response.send_message(
                embed=CodyEmbed.error(f"Only {self.target.mention} can respond to this proposal!", interaction.user),
                ephemeral=True,
            )
        if self.decided:
            return
        self.decided = True
        self.stop()

        self.cog.marriages[self.proposer.id] = self.target.id
        self.cog.marriages[self.target.id] = self.proposer.id

        embed = CodyEmbed(
            style="gold",
            title=f"{EMOJIS['marry']} Just Married!",
            description=(
                f"{EMOJIS['arrow_white']} {self.proposer.mention} {EMOJIS['marry']} {self.target.mention} are now officially married!"
            ),
            user=self.proposer,
        )
        await interaction.response.edit_message(embed=embed, view=None)

    @discord.ui.button(label="Decline", style=discord.ButtonStyle.danger)
    async def decline_btn(self, interaction: discord.Interaction, _button: discord.ui.Button):
        if interaction.user.id != self.target.id:
            return await interaction.response.send_message(
                embed=CodyEmbed.error(f"Only {self.target.mention} can respond to this proposal!", interaction.user),
                ephemeral=True,
            )
        if self.decided:
            return
        self.decided = True
        self.stop()

        embed = CodyEmbed(
            style="gold",
            title=f"{EMOJIS['divorce']} Proposal Declined",
            description=(
                f"{EMOJIS['arrow_white']} {self.target.mention} declined {self.proposer.mention}'s proposal."
            ),
            user=self.target,
        )
        await interaction.response.edit_message(embed=embed, view=None)


class Fun(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # In-memory social state (no database)
        self.marriages: dict[int, int] = {}
        self.crushes: dict[int, int] = {}

    # --- Embed Builders ---

    def _eightball_embed(self, author: discord.abc.User, question: str) -> CodyEmbed:
        return CodyEmbed(
            style="gold",
            title=f"{EMOJIS['announce']} Magic 8-Ball",
            description=(
                f"{EMOJIS['arrow_yellow']} **Question:** {question}\n"
                f"{EMOJIS['arrow_white']} **Answer:** **{random.choice(EIGHT_BALL_ANSWERS)}**"
            ),
            user=author,
        )

    def _coinflip_embed(self, author: discord.abc.User) -> CodyEmbed:
        side = random.choice(["Heads", "Tails"])
        return CodyEmbed(
            style="gold",
            title=f"{EMOJIS['coins']} Coin Flip",
            description=f"{EMOJIS['arrow_white']} The coin landed on **{side}**!",
            user=author,
        )

    def _dice_embed(self, author: discord.abc.User, sides: int) -> CodyEmbed:
        clamped = max(2, min(1000, sides))
        roll = random.randint(1, clamped)
        return CodyEmbed(
            style="gold",
            title=f"{EMOJIS['bullet']} Dice Roll (d{clamped})",
            description=f"{EMOJIS['arrow_white']} You rolled **{roll}**!",
            user=author,
        )

    def _ship_embed(self, author: discord.abc.User, user1: discord.Member, user2: discord.Member) -> CodyEmbed:
        score = (user1.id + user2.id) % 101
        filled = score // 10
        bar = "█" * filled + "░" * (10 - filled)
        if score >= 80:
            verdict = "Soulmates!"
        elif score >= 50:
            verdict = "Solid match!"
        elif score >= 25:
            verdict = "Could work with effort."
        else:
            verdict = "Better as just friends."

        return CodyEmbed(
            style="gold",
            title=f"{EMOJIS['vip']} Love Ship",
            description=(
                f"{EMOJIS['arrow_white']} {user1.mention} + {user2.mention}\n"
                f"{EMOJIS['arrow_yellow']} **Score:** `{score}%` `[{bar}]`\n"
                f"{EMOJIS['arrow_white']} **Verdict:** {verdict}"
            ),
            user=author,
        )

    def _rate_embed(self, author: discord.abc.User, thing: str) -> CodyEmbed:
        score = random.randint(0, 100)
        return CodyEmbed(
            style="gold",
            title=f"{EMOJIS['announce']} Cody Rating",
            description=f"{EMOJIS['arrow_white']} I rate **{thing}** a **{score}/100**!",
            user=author,
        )

    def _roast_embed(self, author: discord.abc.User, member: discord.Member) -> CodyEmbed:
        return CodyEmbed(
            style="gold",
            title=f"{EMOJIS['announce']} Roasted",
            description=f"{EMOJIS['arrow_yellow']} {member.mention}, {random.choice(ROASTS)}",
            user=author,
        )

    def _joke_embed(self, author: discord.abc.User) -> CodyEmbed:
        return CodyEmbed(
            style="gold",
            title=f"{EMOJIS['announce']} Cody Joke",
            description=f"{EMOJIS['arrow_white']} {random.choice(JOKES)}",
            user=author,
        )

    def _validate_marry(self, author: discord.Member, target: discord.Member) -> tuple[bool, CodyEmbed | None]:
        if target.bot:
            return False, CodyEmbed.error("You cannot marry a bot.", author)
        if target.id == author.id:
            return False, CodyEmbed.error("You cannot marry yourself.", author)
        if author.id in self.marriages:
            partner_id = self.marriages[author.id]
            return False, CodyEmbed.error(f"You are already married to <@{partner_id}>!", author)
        if target.id in self.marriages:
            partner_id = self.marriages[target.id]
            return False, CodyEmbed.error(f"{target.mention} is already married to <@{partner_id}>!", author)
        return True, None

    def _do_divorce(self, author: discord.Member) -> CodyEmbed:
        partner_id = self.marriages.pop(author.id, None)
        if not partner_id:
            return CodyEmbed.error("You aren't married right now.", author)
        self.marriages.pop(partner_id, None)
        return CodyEmbed(
            style="gold",
            title=f"{EMOJIS['divorce']} Divorced",
            description=(
                f"{EMOJIS['arrow_white']} {author.mention} {EMOJIS['divorce']} <@{partner_id}> are no longer married."
            ),
            user=author,
        )

    def _do_crush(self, author: discord.Member, target: discord.Member) -> CodyEmbed:
        if target.bot:
            return CodyEmbed.error("You cannot set a bot as your crush.", author)
        if target.id == author.id:
            return CodyEmbed.error("You cannot have a crush on yourself.", author)
        self.crushes[author.id] = target.id
        mutual = self.crushes.get(target.id) == author.id
        extra = (
            f"\n{EMOJIS['arrow_yellow']} It's **mutual**! {target.mention} also has a crush on you!"
            if mutual
            else ""
        )
        return CodyEmbed(
            style="gold",
            title=f"{EMOJIS['crush']} Crush Set",
            description=(
                f"{EMOJIS['arrow_white']} {author.mention} {EMOJIS['crush']} {target.mention}{extra}"
            ),
            user=author,
        )

    # --- Slash Commands (/) ---

    @app_commands.command(name="eightball", description="Ask the Magic 8-Ball a question")
    @app_commands.describe(question="Your yes/no question")
    async def eightball_slash(self, interaction: discord.Interaction, question: str):
        await interaction.response.send_message(embed=self._eightball_embed(interaction.user, question))

    @app_commands.command(name="coinflip", description="Flip a coin (Heads or Tails)")
    async def coinflip_slash(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=self._coinflip_embed(interaction.user))

    @app_commands.command(name="dice", description="Roll a die")
    @app_commands.describe(sides="Number of sides (2 to 1000, default 6)")
    async def dice_slash(self, interaction: discord.Interaction, sides: app_commands.Range[int, 2, 1000] = 6):
        await interaction.response.send_message(embed=self._dice_embed(interaction.user, sides))

    @app_commands.command(name="ship", description="Check compatibility between two members")
    @app_commands.describe(user1="First member", user2="Second member (defaults to you)")
    async def ship_slash(
        self,
        interaction: discord.Interaction,
        user1: discord.Member,
        user2: discord.Member | None = None,
    ):
        second = user2 or (interaction.user if isinstance(interaction.user, discord.Member) else user1)
        await interaction.response.send_message(embed=self._ship_embed(interaction.user, user1, second))

    @app_commands.command(name="rate", description="Let Cody rate anything out of 100%")
    @app_commands.describe(thing="What to rate")
    async def rate_slash(self, interaction: discord.Interaction, thing: str):
        await interaction.response.send_message(embed=self._rate_embed(interaction.user, thing))

    @app_commands.command(name="roast", description="Send a playful roast to a member")
    @app_commands.describe(member="Target member")
    async def roast_slash(self, interaction: discord.Interaction, member: discord.Member):
        await interaction.response.send_message(embed=self._roast_embed(interaction.user, member))

    @app_commands.command(name="joke", description="Get a random joke from Cody")
    async def joke_slash(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=self._joke_embed(interaction.user))

    @app_commands.command(name="marry", description="Propose marriage to another member")
    @app_commands.describe(member="Member you want to marry")
    async def marry_slash(self, interaction: discord.Interaction, member: discord.Member):
        if not isinstance(interaction.user, discord.Member):
            return
        ok, err_embed = self._validate_marry(interaction.user, member)
        if not ok:
            return await interaction.response.send_message(embed=err_embed, ephemeral=True)

        proposal_embed = CodyEmbed(
            style="gold",
            title=f"{EMOJIS['marry']} Marriage Proposal",
            description=(
                f"{EMOJIS['arrow_white']} {interaction.user.mention} {EMOJIS['marry']} {member.mention}\n"
                f"{EMOJIS['arrow_yellow']} {member.mention}, do you accept?"
            ),
            user=interaction.user,
        )
        await interaction.response.send_message(
            content=member.mention,
            embed=proposal_embed,
            view=MarryProposalView(self, interaction.user, member),
        )

    @app_commands.command(name="divorce", description="End your current marriage")
    async def divorce_slash(self, interaction: discord.Interaction):
        if not isinstance(interaction.user, discord.Member):
            return
        await interaction.response.send_message(embed=self._do_divorce(interaction.user))

    @app_commands.command(name="crush", description="Set your crush in this server")
    @app_commands.describe(member="Member you have a crush on")
    async def crush_slash(self, interaction: discord.Interaction, member: discord.Member):
        if not isinstance(interaction.user, discord.Member):
            return
        await interaction.response.send_message(embed=self._do_crush(interaction.user, member))

    # --- Prefix Commands (!) ---

    @commands.command(name="8ball", aliases=["eightball"])
    async def eightball_prefix(self, ctx: commands.Context, *, question: str):
        await ctx.send(embed=self._eightball_embed(ctx.author, question))

    @commands.command(name="coinflip", aliases=["cf", "flip"])
    async def coinflip_prefix(self, ctx: commands.Context):
        await ctx.send(embed=self._coinflip_embed(ctx.author))

    @commands.command(name="dice", aliases=["roll"])
    async def dice_prefix(self, ctx: commands.Context, sides: int = 6):
        await ctx.send(embed=self._dice_embed(ctx.author, sides))

    @commands.command(name="ship")
    @commands.guild_only()
    async def ship_prefix(self, ctx: commands.Context, user1: discord.Member, user2: discord.Member | None = None):
        second = user2 or ctx.author
        await ctx.send(embed=self._ship_embed(ctx.author, user1, second))

    @commands.command(name="rate")
    async def rate_prefix(self, ctx: commands.Context, *, thing: str):
        await ctx.send(embed=self._rate_embed(ctx.author, thing))

    @commands.command(name="roast")
    @commands.guild_only()
    async def roast_prefix(self, ctx: commands.Context, member: discord.Member):
        await ctx.send(embed=self._roast_embed(ctx.author, member))

    @commands.command(name="joke")
    async def joke_prefix(self, ctx: commands.Context):
        await ctx.send(embed=self._joke_embed(ctx.author))

    @commands.command(name="marry")
    @commands.guild_only()
    async def marry_prefix(self, ctx: commands.Context, member: discord.Member):
        ok, err_embed = self._validate_marry(ctx.author, member)
        if not ok:
            return await ctx.send(embed=err_embed)

        proposal_embed = CodyEmbed(
            style="gold",
            title=f"{EMOJIS['marry']} Marriage Proposal",
            description=(
                f"{EMOJIS['arrow_white']} {ctx.author.mention} {EMOJIS['marry']} {member.mention}\n"
                f"{EMOJIS['arrow_yellow']} {member.mention}, do you accept?"
            ),
            user=ctx.author,
        )
        await ctx.send(
            content=member.mention,
            embed=proposal_embed,
            view=MarryProposalView(self, ctx.author, member),
        )

    @commands.command(name="divorce")
    @commands.guild_only()
    async def divorce_prefix(self, ctx: commands.Context):
        await ctx.send(embed=self._do_divorce(ctx.author))

    @commands.command(name="crush")
    @commands.guild_only()
    async def crush_prefix(self, ctx: commands.Context, member: discord.Member):
        await ctx.send(embed=self._do_crush(ctx.author, member))


async def setup(bot):
    await bot.add_cog(Fun(bot))
        
