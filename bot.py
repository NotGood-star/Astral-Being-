import asyncio
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import discord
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

    async def _get_user_invite_count(self, guild: discord.Guild, user_id: int) -> int:
        invites = await guild.invites()
        return sum(
            (inv.uses or 0)
            for inv in invites
            if inv.inviter and inv.inviter.id == user_id
        )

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
            invite_count = await self._get_user_invite_count(guild, user.id)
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
intents.guilds = True
intents.members = True


class QtManagerBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents, help_command=None)
        self.panel_posted = False

    async def setup_hook(self):
        self.add_view(ClaimRewardPanelView())
        self.add_view(RewardTicketActionView())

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

        panel_embed = discord.Embed(
            title=f"{EMOJI_TICKET} Claim Reward",
            description=(
                "Won a giveaway, invite reward, or event prize?\n"
                f"**Minimum Invites Required:** `{MIN_INVITES_TO_CLAIM} Invites`\n"
                "Click the **Claim Reward** button below to open a private reward ticket.\n\n"
                f"{EMOJI_SERVER_OWNER} **Server Owner** • {EMOJI_BOT_OWNER} **Bot Owner**"
            ),
            color=discord.Color.gold(),
        )
        panel_embed.set_footer(text="Qt Manager")

        await channel.send(embed=panel_embed, view=ClaimRewardPanelView())
        self.panel_posted = True
        print(f"Posted Claim Reward panel in #{channel.name} ({PANEL_CHANNEL_ID})")


bot = QtManagerBot()


async def main():
    start_web_server()
    token = os.environ.get("DISCORD_TOKEN") or os.environ.get("TOKEN")
    if not token:
        raise RuntimeError("Missing DISCORD_TOKEN environment variable.")
    async with bot:
        await bot.start(token)


if __name__ == "__main__":
    asyncio.run(main())
                              
