import asyncio
import random
import discord
from config import EMOJIS
from utils.embeds import CodyEmbed
from .base import GamesManager


async def run_guessnumber(manager: GamesManager, channel: discord.TextChannel, players: list[discord.Member]):
    secret = random.randint(1, 100)
    player_ids = {p.id for p in players}

    await channel.send(
        embed=CodyEmbed(
            style="gold",
            title=f"{EMOJIS['guessnumber']} Guess the Number",
            description=f"{EMOJIS['arrow_white']} I picked a number between **1 and 100**. Type your guesses in chat!",
        )
    )

    def check(m: discord.Message) -> bool:
        return m.channel.id == channel.id and m.author.id in player_ids and m.content.strip().isdigit()

    end_t = asyncio.get_running_loop().time() + 30
    winner: discord.Member | None = None
    while True:
        rem = end_t - asyncio.get_running_loop().time()
        if rem <= 0:
            break
        try:
            msg = await manager.bot.wait_for("message", timeout=rem, check=check)
            guess = int(msg.content.strip())
            if guess == secret:
                winner = msg.author
                break
            hint = "Higher!" if guess < secret else "Lower!"
            await channel.send(f"{EMOJIS['arrow_yellow']} {msg.author.mention}: **{hint}**", delete_after=4)
        except asyncio.TimeoutError:
            break

    reward = manager.award_coins([winner], 50) if winner else f"{EMOJIS['chat']} Time's up! The number was **{secret}**."
    await channel.send(
        embed=CodyEmbed(
            style="gold",
            title=f"{EMOJIS['guessnumber']} Guess the Number Result",
            description=f"{EMOJIS['tick']} {reward}",
        )
    )


def register(manager: GamesManager):
    manager.register_game(
        key="guessnumber",
        name="Guess the Number",
        emoji=EMOJIS["guessnumber"],
        min_players=2,
        desc="I pick a number from 1 to 100 — type your guesses in chat. First to find it wins!",
        runner=run_guessnumber,
    )
  
