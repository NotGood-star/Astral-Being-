import asyncio
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Literal, Optional
import discord
from discord import app_commands
from discord.ext import commands

PANEL_CHANNEL_ID = 1577673874919657652
MIN_INVITES_TO_CLAIM = 5


# --- RENDER KEEP-ALIVE WEB SERVER ---
class KeepAliveHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Qt Manager is online.")

    def log_message(self, format, *args):
        return


def start_web_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), KeepAliveHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()


# --- CUSTOM EMOJIS ---
EMOJI_BOT_OWNER = "<:botowner:1577677566943301682>"
EMOJI_TICKET = "<:giveawaytickets0:1577677561331323022>"
EMOJI_SERVER_OWNER = "<:4hiroleowner:1577677568419831975>"
EMOJI_ACCEPTED = "<:Accept97:1577677602913648710>"
EMOJI_DENIED = "<:deniedincorrect1:1577677601139597433>"


def build_claim_panel_embed() -> discord.Embed:
    embed = discord.Embed(
        title=f"{EMOJI_TICKET} Claim Reward",
        description=(
            "Won a giveaway, invite reward, or event prize?\n"
            f"**Minimum Invites Required:** `{MIN_INVITES_TO_CLAIM} Invites`\n"
            "Click the **Claim Reward** button below to open a private reward ticket.\n\n"
            f"{EMOJI_SERVER_OWNER} **Server Owner** • {EMOJI_BOT_OWNER} **Bot Owner**"
        ),
        color=discord.Color.gold(),
    )
    embed.set_footer(text="Qt Manager")
    return embed


async def get_guild_invite_totals(guild: discord.Guild) -> dict[int, int]:
    invites = await guild.invites()
    totals: dict[int, int] = {}
    for inv in invites:
        if inv.inviter:
            totals[inv.inviter.id] = totals.get(inv.inviter.id, 0) + (inv.uses or 0)
    return totals


# --- TICKET ACTION VIEW (ACCEPT / DENY / CLOSE) ---
class RewardTicketActionView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    def _is_staff(self, member: discord.Member) -> bool:
        perms = member.guild_permissions
        return perms.administrator or perms.manage_channels

    def _get_claimant_mention(self, channel: discord.TextChannel) -> str:
        if channel.name.startswith("reward-"):
            raw_id = channel.name.removeprefix("reward-")
            if raw_id.isdigit():
                return f"<@{raw_id}>"
        return "Claimant"

    @discord.ui.button(
        label="Accept",
        style=discord.ButtonStyle.success,
        custom_id="qt_accept_reward_ticket",
        emoji=discord.PartialEmoji.from_str(EMOJI_ACCEPTED),
    )
    async def accept_claim(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self._is_staff(interaction.user):
            deny_embed = discord.Embed(
                title=f"{EMOJI_DENIED} Staff Only",
                description="Only staff members can accept or deny reward claims.",
                color=discord.Color.red(),
            )
            deny_embed.set_footer(text="Qt Manager")
            return await interaction.response.send_message(embed=deny_embed, ephemeral=True)

        for item in self.children:
            if isinstance(item, discord.ui.Button) and item.custom_id in {
                "qt_accept_reward_ticket",
                "qt_deny_reward_ticket",
            }:
                item.disabled = True

        claimant = self._get_claimant_mention(interaction.channel)
        embed = discord.Embed(
            title=f"{EMOJI_ACCEPTED} Reward Claim Accepted",
            description=(
                f"{claimant}, your reward claim has been **approved**!\n\n"
                f"{EMOJI_SERVER_OWNER} **Reviewed By:** {interaction.user.mention}"
            ),
            color=discord.Color.green(),
        )
        embed.set_footer(text="Qt Manager")

        await interaction.message.edit(view=self)
        await interaction.response.send_message(content=claimant, embed=embed)

    @discord.ui.button(
        label="Deny",
        style=discord.ButtonStyle.secondary,
        custom_id="qt_deny_reward_ticket",
        emoji=discord.PartialEmoji.from_str(EMOJI_DENIED),
    )
    async def deny_claim(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not self._is_staff(interaction.user):
            deny_embed = discord.Embed(
                title=f"{EMOJI_DENIED} Staff Only",
                description="Only staff members can accept or deny reward claims.",
                color=discord.Color.red(),
            )
            deny_embed.set_footer(text="Qt Manager")
            return await interaction.response.send_message(embed=deny_embed, ephemeral=True)

        for item in self.children:
            if isinstance(item, discord.ui.Button) and item.custom_id in {
                "qt_accept_reward_ticket",
                "qt_deny_reward_ticket",
            }:
                item.disabled = True

        claimant = self._get_claimant_mention(interaction.channel)
        embed = discord.Embed(
            title=f"{EMOJI_DENIED} Reward Claim Denied",
            description=(
                f"{claimant}, your reward claim has been **denied**.\n\n"
                f"{EMOJI_SERVER_OWNER} **Reviewed By:** {interaction.user.mention}"
            ),
            color=discord.Color.red(),
        )
        embed.set_footer(text="Qt Manager")

        await interaction.message.edit(view=self)
        await interaction.response.send_message(content=claimant, embed=embed)

    @discord.ui.button(
        label="Close Ticket",
        style=discord.ButtonStyle.danger,
        custom_id="qt_close_reward_ticket",
        emoji=discord.PartialEmoji.from_str(EMOJI_DENIED),
    )
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title=f"{EMOJI_DENIED} Closing Reward Ticket",
            description="This ticket channel will be deleted in 5 seconds.",
            color=discord.Color.red(),
        )
        embed.set_footer(text="Qt Manager")
        await interaction.response.send_message(embed=embed)
        await asyncio.sleep(5)
        await interaction.channel.delete(reason="Reward ticket closed")


# --- CLAIM REWARD PANEL VIEW ---
class ClaimRewardPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Claim Reward",
        style=discord.ButtonStyle.success,
        custom_id="qt_claim_reward_btn",
        emoji=discord.PartialEmoji.from_str(EMOJI_TICKET),
    )
    async def claim_reward(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user

        try:
            totals = await get_guild_invite_totals(guild)
            invite_count = totals.get(user.id, 0)
        except discord.Forbidden:
            perm_embed = discord.Embed(
                title=f"{EMOJI_DENIED} Missing Invite Permission",
                description="Qt Manager needs **Manage Server** permission to check invite counts.",
                color=discord.Color.red(),
            )
            perm_embed.set_footer(text="Qt Manager")
            return await interaction.response.send_message(embed=perm_embed, ephemeral=True)

        if invite_count < MIN_INVITES_TO_CLAIM:
            req_embed = discord.Embed(
                title=f"{EMOJI_DENIED} Not Enough Invites",
                description=(
                    f"You need at least **{MIN_INVITES_TO_CLAIM} invites** to claim a reward.\n"
                    f"Your current invites: **{invite_count}/{MIN_INVITES_TO_CLAIM}**"
                ),
                color=discord.Color.red(),
            )
            req_embed.set_footer(text="Qt Manager")
            return await interaction.response.send_message(embed=req_embed, ephemeral=True)

        existing = discord.utils.get(guild.text_channels, name=f"reward-{user.id}")
        if existing:
            embed = discord.Embed(
                title=f"{EMOJI_DENIED} Ticket Already Open",
                description=f"You already have an open reward ticket: {existing.mention}",
                color=discord.Color.orange(),
            )
            embed.set_footer(text="Qt Manager")
            return await interaction.response.send_message(embed=embed, ephemeral=True)

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True,
                attach_files=True,
            ),
            guild.me: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                manage_channels=True,
                read_message_history=True,
            ),
        }

        category = interaction.channel.category
        ticket_channel = await guild.create_text_channel(
            name=f"reward-{user.id}",
            category=category,
            overwrites=overwrites,
            reason=f"Reward claim ticket opened by {user} ({invite_count} invites)",
        )

        welcome_embed = discord.Embed(
            title=f"{EMOJI_TICKET} Reward Claim Ticket",
            description=(
                f"Welcome {user.mention}!\n"
                f"Verified Invites: **{invite_count}/{MIN_INVITES_TO_CLAIM}+**\n\n"
                "Please share proof or details of your reward below, and staff will assist you shortly.\n"
                f"{EMOJI_SERVER_OWNER} Server Owner & {EMOJI_BOT_OWNER} Bot Owner team will review your claim."
            ),
            color=discord.Color.gold(),
        )
        welcome_embed.set_footer(text="Qt Manager")
        await ticket_channel.send(
            content=user.mention,
            embed=welcome_embed,
            view=RewardTicketActionView(),
        )

        confirm_embed = discord.Embed(
            title=f"{EMOJI_ACCEPTED} Reward Ticket Created",
            description=f"Your reward ticket is ready: {ticket_channel.mention}",
            color=discord.Color.green(),
        )
        confirm_embed.set_footer(text="Qt Manager")
        await interaction.response.send_message(embed=confirm_embed, ephemeral=True)


# --- BOT CLIENT ---
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True


class QtManagerBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self.panel_posted = False

    async def setup_hook(self):
        self.add_view(ClaimRewardPanelView())
        self.add_view(RewardTicketActionView())
        try:
            synced = await self.tree.sync()
            print(f"Synced {len(synced)} slash commands.")
        except Exception as err:
            print(f"Slash sync error: {err}")

    async def on_ready(self):
        print(f"Logged in as {self.user} (ID: {self.user.id})")
        if self.panel_posted:
            return

        channel = self.get_channel(PANEL_CHANNEL_ID)
        if channel is None:
            try:
                channel = await self.fetch_channel(PANEL_CHANNEL_ID)
            except Exception as err:
                print(f"Could not access channel {PANEL_CHANNEL_ID}: {err}")
                return

        await channel.send(embed=build_claim_panel_embed(), view=ClaimRewardPanelView())
        self.panel_posted = True
        print(f"Posted Claim Reward panel in #{channel.name} ({PANEL_CHANNEL_ID})")


bot = QtManagerBot()


# --- PANEL COMMANDS (!panel & /panel) ---
@bot.command(name="panel")
@commands.has_permissions(manage_guild=True)
async def prefix_panel(ctx: commands.Context, channel: Optional[discord.TextChannel] = None):
    target_channel = channel or ctx.channel
    await target_channel.send(embed=build_claim_panel_embed(), view=ClaimRewardPanelView())
    if target_channel.id != ctx.channel.id:
        done = discord.Embed(
            title=f"{EMOJI_ACCEPTED} Panel Sent",
            description=f"Claim Reward panel posted in {target_channel.mention}.",
            color=discord.Color.green(),
        )
        done.set_footer(text="Qt Manager")
        await ctx.send(embed=done, delete_after=5)


@bot.tree.command(name="panel", description="Post the Claim Reward ticket panel")
@app_commands.describe(channel="Optional channel to post the panel in (defaults to current channel)")
@app_commands.default_permissions(manage_guild=True)
async def slash_panel(interaction: discord.Interaction, channel: Optional[discord.TextChannel] = None):
    target_channel = channel or interaction.channel
    await target_channel.send(embed=build_claim_panel_embed(), view=ClaimRewardPanelView())
    done = discord.Embed(
        title=f"{EMOJI_ACCEPTED} Panel Sent",
        description=f"Claim Reward panel posted in {target_channel.mention}.",
        color=discord.Color.green(),
    )
    done.set_footer(text="Qt Manager")
    await interaction.response.send_message(embed=done, ephemeral=True)


# --- SAY COMMANDS (!say & /say) ---
@bot.command(name="say")
@commands.has_permissions(manage_messages=True)
async def prefix_say(ctx: commands.Context, *, message: str):
    try:
        await ctx.message.delete()
    except discord.HTTPException:
        pass

    embed = discord.Embed(
        description=message,
        color=discord.Color.blurple(),
    )
    embed.set_footer(text="Qt Manager")
    await ctx.send(embed=embed)


@bot.tree.command(name="say", description="Send a message inside an embed")
@app_commands.describe(message="The text to display inside the embed")
@app_commands.default_permissions(manage_messages=True)
async def slash_say(interaction: discord.Interaction, message: str):
    embed = discord.Embed(
        description=message,
        color=discord.Color.blurple(),
    )
    embed.set_footer(text="Qt Manager")
    await interaction.channel.send(embed=embed)

    confirm = discord.Embed(
        title=f"{EMOJI_ACCEPTED} Message Sent",
        description="Your embed message has been posted.",
        color=discord.Color.green(),
    )
    confirm.set_footer(text="Qt Manager")
    await interaction.response.send_message(embed=confirm, ephemeral=True)


# --- INVITE COMMANDS (!invite & /invite) ---
@bot.command(name="invite", aliases=["invites", "inv"])
async def prefix_invite(ctx: commands.Context, member: Optional[discord.Member] = None):
    target = member or ctx.author
    try:
        totals = await get_guild_invite_totals(ctx.guild)
    except discord.Forbidden:
        err = discord.Embed(
            title=f"{EMOJI_DENIED} Missing Permission",
            description="Qt Manager needs **Manage Server** permission to view invite stats.",
            color=discord.Color.red(),
        )
        err.set_footer(text="Qt Manager")
        return await ctx.send(embed=err)

    count = totals.get(target.id, 0)
    embed = discord.Embed(
        title=f"{EMOJI_TICKET} Invite Stats",
        description=(
            f"**User:** {target.mention}\n"
            f"**Total Invites:** `{count}`\n"
            f"**Reward Requirement:** `{count}/{MIN_INVITES_TO_CLAIM}`"
        ),
        color=discord.Color.gold(),
    )
    embed.set_footer(text="Qt Manager")
    await ctx.send(embed=embed)


@bot.tree.command(name="invite", description="Check a member's invite count")
@app_commands.describe(member="Member to check invites for (defaults to you)")
async def slash_invite(interaction: discord.Interaction, member: Optional[discord.Member] = None):
    target = member or interaction.user
    try:
        totals = await get_guild_invite_totals(interaction.guild)
    except discord.Forbidden:
        err = discord.Embed(
            title=f"{EMOJI_DENIED} Missing Permission",
            description="Qt Manager needs **Manage Server** permission to view invite stats.",
            color=discord.Color.red(),
        )
        err.set_footer(text="Qt Manager")
        return await interaction.response.send_message(embed=err, ephemeral=True)

    count = totals.get(target.id, 0)
    embed = discord.Embed(
        title=f"{EMOJI_TICKET} Invite Stats",
        description=(
            f"**User:** {target.mention}\n"
            f"**Total Invites:** `{count}`\n"
            f"**Reward Requirement:** `{count}/{MIN_INVITES_TO_CLAIM}`"
        ),
        color=discord.Color.gold(),
    )
    embed.set_footer(text="Qt Manager")
    await interaction.response.send_message(embed=embed)


# --- INVITE LEADERBOARD COMMANDS (!inv lb & /invlb) ---
async def build_invite_leaderboard_embed(guild: discord.Guild) -> discord.Embed:
    totals = await get_guild_invite_totals(guild)
    sorted_inviters = sorted(totals.items(), key=lambda x: x[1], reverse=True)[:10]

    if not sorted_inviters:
        description = "No invite data found for this server yet."
    else:
        lines = []
        for idx, (user_id, count) in enumerate(sorted_inviters, start=1):
            member = guild.get_member(user_id)
            mention = member.mention if member else f"<@{user_id}>"
            lines.append(f"**#{idx}** {mention} — `{count}` invites")
        description = "\n".join(lines)

    embed = discord.Embed(
        title=f"{EMOJI_SERVER_OWNER} {guild.name} • Invite Leaderboard",
        description=description,
        color=discord.Color.gold(),
    )
    embed.set_footer(text="Qt Manager")
    return embed


@bot.group(name="inv", invoke_without_command=True)
async def inv_group(ctx: commands.Context, member: Optional[discord.Member] = None):
    await prefix_invite(ctx, member)


@inv_group.command(name="lb", aliases=["leaderboard", "top"])
async def inv_lb_subcommand(ctx: commands.Context):
    try:
        embed = await build_invite_leaderboard_embed(ctx.guild)
    except discord.Forbidden:
        err = discord.Embed(
            title=f"{EMOJI_DENIED} Missing Permission",
            description="Qt Manager needs **Manage Server** permission to read the invite leaderboard.",
            color=discord.Color.red(),
        )
        err.set_footer(text="Qt Manager")
        return await ctx.send(embed=err)
    await ctx.send(embed=embed)


@bot.tree.command(name="invlb", description="Show the server's top inviters leaderboard")
async def slash_invlb(interaction: discord.Interaction):
    try:
        embed = await build_invite_leaderboard_embed(interaction.guild)
    except discord.Forbidden:
        err = discord.Embed(
            title=f"{EMOJI_DENIED} Missing Permission",
            description="Qt Manager needs **Manage Server** permission to read the invite leaderboard.",
            color=discord.Color.red(),
        )
        err.set_footer(text="Qt Manager")
        return await interaction.response.send_message(embed=err, ephemeral=True)
    await interaction.response.send_message(embed=embed)


# --- PURGE COMMANDS (!purge & /purge) ---
@bot.command(name="purge", aliases=["clear"])
@commands.has_permissions(manage_messages=True)
@commands.bot_has_permissions(manage_messages=True)
async def prefix_purge(
    ctx: commands.Context,
    amount: int,
    target: Optional[str] = None,
):
    if amount < 1 or amount > 100:
        err_embed = discord.Embed(
            title=f"{EMOJI_DENIED} Invalid Number",
            description="Please choose a number between **1** and **100**.",
            color=discord.Color.red(),
        )
        err_embed.set_footer(text="Qt Manager")
        return await ctx.send(embed=err_embed, delete_after=5)

    try:
        await ctx.message.delete()
    except discord.HTTPException:
        pass

    target_user: Optional[discord.Member] = None
    filter_label = "Everyone"

    if target:
        lowered = target.lower().strip()
        if lowered in {"bot", "bots"}:
            filter_label = "Bots"
        else:
            try:
                target_user = await commands.MemberConverter().convert(ctx, target)
                filter_label = target_user.mention
            except commands.BadArgument:
                err_embed = discord.Embed(
                    title=f"{EMOJI_DENIED} Invalid Filter",
                    description="Use `!purge <number>`, `!purge <number> bots`, or `!purge <number> @user`.",
                    color=discord.Color.red(),
                )
                err_embed.set_footer(text="Qt Manager")
                return await ctx.send(embed=err_embed, delete_after=5)

    def check(msg: discord.Message) -> bool:
        if filter_label == "Bots":
            return msg.author.bot
        if target_user is not None:
            return msg.author.id == target_user.id
        return True

    deleted = await ctx.channel.purge(limit=amount, check=check)

    done_embed = discord.Embed(
        title=f"{EMOJI_ACCEPTED} Messages Purged",
        description=(
            f"**Cleared:** `{len(deleted)}` messages\n"
            f"**Filter:** {filter_label}\n"
            f"**Moderator:** {ctx.author.mention}"
        ),
        color=discord.Color.green(),
    )
    done_embed.set_footer(text="Qt Manager")
    await ctx.send(embed=done_embed, delete_after=5)


@prefix_purge.error
async def prefix_purge_error(ctx: commands.Context, error: commands.CommandError):
    if isinstance(error, commands.MissingPermissions):
        msg = "You need **Manage Messages** permission to use `!purge`."
    elif isinstance(error, commands.BotMissingPermissions):
        msg = "Qt Manager needs **Manage Messages** permission to clear messages."
    elif isinstance(error, (commands.MissingRequiredArgument, commands.BadArgument)):
        msg = "Usage: `!purge <1-100> [bots | @user]`"
    else:
        msg = f"`{error}`"

    err_embed = discord.Embed(
        title=f"{EMOJI_DENIED} Purge Error",
        description=msg,
        color=discord.Color.red(),
    )
    err_embed.set_footer(text="Qt Manager")
    await ctx.send(embed=err_embed, delete_after=5)


@bot.tree.command(name="purge", description="Clear messages by Everyone, Bots, or a specific User")
@app_commands.describe(
    amount="Number of messages to scan and delete (1-100)",
    target="Choose Everyone or Bots (ignored if a specific user is selected)",
    user="Optional: Only delete messages sent by this user",
)
@app_commands.default_permissions(manage_messages=True)
async def slash_purge(
    interaction: discord.Interaction,
    amount: app_commands.Range[int, 1, 100],
    target: Literal["Everyone", "Bots"] = "Everyone",
    user: Optional[discord.Member] = None,
):
    if not interaction.guild.me.guild_permissions.manage_messages:
        err_embed = discord.Embed(
            title=f"{EMOJI_DENIED} Missing Permission",
            description="Qt Manager needs **Manage Messages** permission to clear messages.",
            color=discord.Color.red(),
        )
        err_embed.set_footer(text="Qt Manager")
        return await interaction.response.send_message(embed=err_embed, ephemeral=True)

    await interaction.response.defer(ephemeral=True)

    def check(msg: discord.Message) -> bool:
        if user is not None:
            return msg.author.id == user.id
        if target == "Bots":
            return msg.author.bot
        return True

    filter_label = user.mention if user is not None else target
    deleted = await interaction.channel.purge(limit=amount, check=check)

    done_embed = discord.Embed(
        title=f"{EMOJI_ACCEPTED} Messages Purged",
        description=(
            f"**Cleared:** `{len(deleted)}` messages\n"
            f"**Filter:** {filter_label}\n"
            f"**Moderator:** {interaction.user.mention}"
        ),
        color=discord.Color.green(),
    )
    done_embed.set_footer(text="Qt Manager")
    await interaction.followup.send(embed=done_embed, ephemeral=True)


async def main():
    start_web_server()
    token = os.environ.get("DISCORD_TOKEN") or os.environ.get("TOKEN")
    if not token:
        raise RuntimeError("Missing DISCORD_TOKEN environment variable.")
    async with bot:
        await bot.start(token)


if __name__ == "__main__":
    asyncio.run(main())
