import asyncio
import random
import discord
from config import EMOJIS
from utils.embeds import CodyEmbed
from .base import GamesManager


class GrabChairView(discord.ui.View):
    def __init__(self, remaining_ids: set[int], seats_available: int):
        super().__init__(timeout=10)
        self.remaining_ids = remaining_ids
        self.seats_available = seats_available
        self.claimed_ids: list[int] = []
        self.closed = False

    @discord.ui.button(label="Grab a Chair!", style=discord.ButtonStyle.success)
    async def grab_chair(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.closed:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("The music round already ended!", interaction.user),
                ephemeral=True,
            )
        if interaction.user.id not in self.remaining_ids:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("You aren't in this round!", interaction.user),
                ephemeral=True,
            )
        if interaction.user.id in self.claimed_ids:
            return await interaction.response.send_message(
                embed=CodyEmbed.warn("You already grabbed a chair!", interaction.user),
                ephemeral=True,
            )
        if len(self.claimed_ids) >= self.seats_available:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("All chairs are already taken!", interaction.user),
                ephemeral=True,
            )

        self.claimed_ids.append(interaction.user.id)
        left = self.seats_available - len(self.claimed_ids)
        await interaction.response.send_message(
            embed=CodyEmbed.success(
                f"{EMOJIS['chairs']} You grabbed a chair! (**{left}** left)",
                interaction.user,
            ),
            ephemeral=True,
        )
        if len(self.claimed_ids) >= self.seats_available:
            self.closed = True
            self.stop()


async def run_chairs(manager: GamesManager, channel: discord.TextChannel, players: list[discord.Member]):
    alive = list(players)
    round_num = 0

    while len(alive) > 1:
        round_num += 1
        seats = len(alive) - 1
        alive_ids = {m.id for m in alive}
        member_map = {m.id: m for m in alive}

        await channel.send(
            embed=CodyEmbed(
                style="gold",
                title=f"{EMOJIS['chairs']} Musical Chairs — Round {round_num}",
                description=(
                    f"{EMOJIS['dot']} Music is playing for **{len(alive)}** players...\n"
                    f"{EMOJIS['dot']} There will be **{seats}** chair(s) when the music stops!"
                ),
            )
        )
        await asyncio.sleep(random.uniform(2.5, 4.5))

        view = GrabChairView(alive_ids, seats)
        stop_msg = await channel.send(
            embed=CodyEmbed(
                style="gold",
                title=f"{EMOJIS['chairs']} MUSIC STOPPED! Grab a Chair!",
                description=(
                    f"{EMOJIS['arrow_right']} Click **Grab a Chair!** now!\n"
                    f"{EMOJIS['dot']} Available chairs: **{seats}**"
                ),
            ),
            view=view,
        )

        while not view.closed and not view.is_finished():
            await asyncio.sleep(0.25)
            if view.is_finished():
                break

        view.closed = True
        for child in view.children:
            if isinstance(child, discord.ui.Button):
                child.disabled = True
        try:
            await stop_msg.edit(view=view)
        except discord.HTTPException:
            pass

        unclaimed_ids = [uid for uid in alive_ids if uid not in view.claimed_ids]
        if unclaimed_ids:
            eliminated_id = random.choice(unclaimed_ids)
        else:
            eliminated_id = alive[-1].id

        eliminated_member = member_map[eliminated_id]
        alive = [m for m in alive if m.id != eliminated_id]

        await channel.send(
            embed=CodyEmbed(
                style="warn",
                title=f"{EMOJIS['chairs']} Round {round_num} Elimination",
                description=(
                    f"{EMOJIS['cross']} {eliminated_member.mention} didn't get a chair in time and is out!\n"
                    f"{EMOJIS['dot']} Remaining players: **{len(alive)}**"
                ),
            )
        )
        await asyncio.sleep(2.0)

    winner = alive[0]
    reward = 25
    manager.award_coins(winner.id, reward)
    await channel.send(
        embed=CodyEmbed(
            style="gold",
            title=f"{EMOJIS['trophy']} Musical Chairs Winner!",
            description=(
                f"{EMOJIS['crown']} {winner.mention} won **Musical Chairs**!\n"
                f"{EMOJIS['prize']} Earned **+{reward}** {EMOJIS['game_coin']} coins!"
            ),
            user=winner,
        )
    )


def register(manager: GamesManager):
    manager.register_game(
        key="chairs",
        name="Musical Chairs",
        emoji=EMOJIS["chairs"],
        min_players=3,
        description="Music plays, then stops — grab a chair! There's always one chair too few.",
        runner=run_chairs,
        )
            
