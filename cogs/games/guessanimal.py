import asyncio
import random
import discord
from config import EMOJIS
from utils.embeds import CodyEmbed
from .base import GamesManager

ANIMALS = [
    ("penguin", ["I wear a tuxedo every day", "I am a flightless bird from the Southern Hemisphere", "I love sliding on Antarctic ice"]),
    ("chameleon", ["I can move my eyes in two directions at once", "My tongue is longer than my body", "I change skin color to match my mood"]),
    ("octopus", ["I have three hearts and blue blood", "I have eight flexible arms", "I squirt ink to escape predators"]),
    ("cheetah", ["I cannot roar, I chirp instead", "I have black tear marks under my eyes", "I am the fastest land animal"]),
    ("platypus", ["I am a mammal that lays eggs", "I have a duck bill and a beaver tail", "I am native to eastern Australia"]),
]


async def run_guessanimal(manager: GamesManager, channel: discord.TextChannel, players: list[discord.Member]):
    animal, hints = random.choice(ANIMALS)
    player_ids = {p.id for p in players}
    winner: discord.Member | None = None
    points_map = [75, 55, 35]
    awarded = 35

    def check(m: discord.Message) -> bool:
        return (
            m.channel.id == channel.id
            and m.author.id in player_ids
            and animal in m.content.lower()
        )

    for idx, hint in enumerate(hints):
        await channel.send(
            embed=CodyEmbed(
                style="gold",
                title=f"{EMOJIS['guessanimal']} Guess the Animal — Hint {idx + 1}/3",
                description=f"{EMOJIS['arrow_white']} {hint}",
            )
        )
        try:
            msg = await manager.bot.wait_for("message", timeout=10, check=check)
            winner = msg.author
            awarded = points_map[idx]
            break
        except asyncio.TimeoutError:
            continue

    reward = manager.award_coins([winner], awarded) if winner else f"{EMOJIS['chat']} Nobody guessed it! The animal was **{animal.title()}**."
    await channel.send(
        embed=CodyEmbed(
            style="gold",
            title=f"{EMOJIS['guessanimal']} Guess the Animal Result",
            description=f"{EMOJIS['arrow_white']} Answer: **{animal.title()}**\n{EMOJIS['tick']} {reward}",
        )
    )


def register(manager: GamesManager):
    manager.register_game(
        key="guessanimal",
        name="Guess the Animal",
        emoji=EMOJIS["guessanimal"],
        min_players=2,
        desc="Three hints get easier and easier — guess the animal early for more points.",
        runner=run_guessanimal,
    )
  
