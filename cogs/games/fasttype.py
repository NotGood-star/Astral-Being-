import asyncio
import random
import discord
from config import EMOJIS
from utils.embeds import CodyEmbed
from .base import GamesManager

FAST_SENTENCES = [
    "Cody brings the party to every Discord channel",
    "Fast fingers win the golden trophy tonight",
    "Never look back when the timer starts ticking",
    "Champions type clean without making a single typo",
    "Victory belongs to the quickest player in chat",
]


async def run_fasttype(manager: GamesManager, channel: discord.TextChannel, players: list[discord.Member]):
    sentence = random.choice(FAST_SENTENCES)
    anti_paste = sentence.replace(" ", " \u200b")
    player_ids = {p.id for p in players}

    await channel.send(
        embed=CodyEmbed(
            style="gold",
            title=f"{EMOJIS['fasttype']} Fast Type",
            description=(
                f"{EMOJIS['arrow_white']} Type this exact sentence in chat (no copy-paste!):\n\n"
                f"**{anti_paste}**"
            ),
        )
    )

    def check(m: discord.Message) -> bool:
        return (
            m.channel.id == channel.id
            and m.author.id in player_ids
            and "\u200b" not in m.content
            and m.content.strip() == sentence
        )

    try:
        win_msg = await manager.bot.wait_for("message", timeout=25, check=check)
        reward = manager.award_coins([win_msg.author], 50)
    except asyncio.TimeoutError:
        reward = f"{EMOJIS['chat']} Time's up! Nobody typed it in time."

    await channel.send(
        embed=CodyEmbed(
            style="gold",
            title=f"{EMOJIS['fasttype']} Fast Type Result",
            description=f"{EMOJIS['tick']} {reward}",
        )
    )


def register(manager: GamesManager):
    manager.register_game(
        key="fasttype",
        name="Fast Type",
        emoji=EMOJIS["fasttype"],
        min_players=2,
        desc="Type the sentence exactly as shown, faster than everyone else. No copy-paste!",
        runner=run_fasttype,
    )
  
