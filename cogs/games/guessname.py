import asyncio
import random
import discord
from config import EMOJIS
from utils.embeds import CodyEmbed
from .base import GamesManager

FLAGS = [
    ("🇯🇵", "japan", "Island nation in East Asia known as the Land of the Rising Sun"),
    ("🇧🇷", "brazil", "Largest country in South America, famous for Carnival and football"),
    ("🇨🇦", "canada", "North American country with a red maple leaf on its flag"),
    ("🇮🇳", "india", "South Asian nation home to the Taj Mahal"),
    ("🇩🇪", "germany", "European nation famous for Berlin, Bavaria, and the Autobahn"),
    ("🇦🇺", "australia", "Country and continent home to kangaroos and koalas"),
    ("🇫🇷", "france", "European country known for the Eiffel Tower and Paris"),
    ("🇰🇷", "south korea", "East Asian country famous for Seoul and K-pop"),
]


async def run_guessname(manager: GamesManager, channel: discord.TextChannel, players: list[discord.Member]):
    flag, country, extra_hint = random.choice(FLAGS)
    player_ids = {p.id for p in players}
    winner: discord.Member | None = None

    def check(m: discord.Message) -> bool:
        return (
            m.channel.id == channel.id
            and m.author.id in player_ids
            and country in m.content.lower()
        )

    await channel.send(
        embed=CodyEmbed(
            style="gold",
            title=f"{EMOJIS['guessname']} Guess the Name",
            description=f"{EMOJIS['arrow_white']} Name this country: {flag}",
        )
    )
    try:
        msg = await manager.bot.wait_for("message", timeout=12, check=check)
        winner = msg.author
    except asyncio.TimeoutError:
        await channel.send(
            embed=CodyEmbed(
                style="gold",
                title=f"{EMOJIS['guessname']} Extra Hint!",
                description=f"{EMOJIS['arrow_yellow']} {extra_hint}",
            )
        )
        try:
            msg = await manager.bot.wait_for("message", timeout=12, check=check)
            winner = msg.author
        except asyncio.TimeoutError:
            pass

    reward = manager.award_coins([winner], 50) if winner else f"{EMOJIS['chat']} Time's up! It was **{country.title()}**."
    await channel.send(
        embed=CodyEmbed(
            style="gold",
            title=f"{EMOJIS['guessname']} Guess the Name Result",
            description=f"{EMOJIS['arrow_white']} {flag} **{country.title()}**\n{EMOJIS['tick']} {reward}",
        )
    )


def register(manager: GamesManager):
    manager.register_game(
        key="guessname",
        name="Guess the Name",
        emoji=EMOJIS["guessname"],
        min_players=2,
        desc="Name the country from its flag. Extra hints appear if nobody knows it.",
        runner=run_guessname,
    )
  
