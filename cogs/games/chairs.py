import asyncio
import random
import discord
from config import EMOJIS
from utils.embeds import CodyEmbed
from .base import GamesManager


class GrabChairView(discord.ui.View):
    def __init__(self, alive: list[discord.Member], seats: int):
        super().__init__(timeout=10)
        self.alive_ids = {m.id for m in alive}
        self.seats = seats
        self.seated: list[discord.Member] = []

    @discord.ui.button(label="Grab Chair!", style=discord.ButtonStyle.success)
    async def grab(self, interaction: discord.Interaction, _button: discord.ui.Button):
        if interaction.user.id not in self.alive_ids:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("You are not in this round!", interaction.user),
                ephemeral=True,
            )
        if any(m.id == interaction.user.id for m in self.seated):
            return await interaction.response.send_message(
                embed=CodyEmbed.warn("You already grabbed a chair!", interaction.user),
                ephemeral=True,
            )
        if len(self.seated) >= self.seats:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("All chairs are taken!", interaction.user),
                ephemeral=True,
            )
        self.seated.append(interaction.user)
        await interaction.response.send_message(
            embed=CodyEmbed.success(f"Seat **#{len(self.seated)}/{self.seats}** secured!", interaction.user),
            ephemeral=True,
        )
        if len(self.seated) >= self.seats:
            self.stop()


async def run_chairs(manager: GamesManager, channel: discord.TextChannel, players: list[discord.Member]):
    alive = list(players)
    while len(alive) > 1:
        seats = len(alive) - 1
        await channel.send(
            embed=CodyEmbed(
                style="gold",
                title=f"{EMOJIS['chairs']} Musical Chairs",
                description=f"{EMOJIS['arrow_white']} Music is playing... (`{seats}` chairs available)",
            )
        )
        await asyncio.sleep(random.uniform(2.5, 5.5))
        view = GrabChairView(alive, seats)
        msg = await channel.send(
            embed=CodyEmbed(
                style="gold",
                title=f"{EMOJIS['chairs']} MUSIC STOPPED!",
                description=f"{EMOJIS['arrow_white']} Grab one of the **{seats}** chairs now!",
            ),
            view=view,
        )
        await view.wait()
        await msg.edit(view=None)

        seated_ids = {m.id for m in view.seated}
        if not seated_ids:
            eliminated = random.choice(alive)
            alive.remove(eliminated)
        else:
            not_seated = [m for m in alive if m.id not in seated_ids]
            eliminated = not_seated[0] if not_seated else alive[-1]
            alive = [m for m in alive if m.id != eliminated.id]

        await channel.send(embed=CodyEmbed.warn(f"{eliminated.mention} missed a chair and is out!"))
        await asyncio.sleep(1.2)

    reward = manager.award_coins(alive, 55)
    await channel.send(
        embed=CodyEmbed(
            style="gold",
            title=f"{EMOJIS['chairs']} Musical Chairs Winner!",
            description=f"{EMOJIS['tick']} {reward}",
        )
    )


def register(manager: GamesManager):
    manager.register_game(
        key="chairs",
        name="Musical Chairs",
        emoji=EMOJIS["chairs"],
        min_players=3,
        desc="Music plays, then stops — grab a chair! There's always one chair too few.",
        runner=run_chairs,
    )
      
