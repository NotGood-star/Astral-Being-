import discord
from config import DEFAULT_PREFIX, OWNER_IDS, TIERS

NORMAL_PREFIX = "/"
CUSTOM_PREFIX = "."

GUILD_CUSTOM_PREFIXES: dict[int, str] = {}


def is_owner(user_id: int) -> bool:
    return user_id in OWNER_IDS


def get_guild_prefix(guild_id: int | None) -> str:
    if guild_id is None:
        return NORMAL_PREFIX
    return GUILD_CUSTOM_PREFIXES.get(guild_id, CUSTOM_PREFIX)


def get_tier_config(tier: int = 0) -> dict:
    return TIERS.get(tier, TIERS[0])


async def get_bot_prefixes(_bot, message: discord.Message) -> list[str]:
    guild_id = message.guild.id if message.guild else None
    prefixes = [NORMAL_PREFIX, get_guild_prefix(guild_id), DEFAULT_PREFIX]
    seen: list[str] = []
    for p in prefixes:
        if p and p not in seen:
            seen.append(p)
    return seen
