from typing import Iterable
import discord
from config import DEFAULT_PREFIX, OWNER_IDS, TIERS

NORMAL_PREFIX = "/"
CUSTOM_PREFIX = "."
NOPREFIX_TOKEN = ""

# Zero-database runtime sets (populated in-memory by owner/VIP toggles)
VIP_USER_IDS: set[int] = set()
GUILD_CUSTOM_PREFIXES: dict[int, str] = {}


def is_vip_user(user_id: int) -> bool:
    return user_id in OWNER_IDS or user_id in VIP_USER_IDS


def get_guild_prefix(guild_id: int | None) -> str:
    if guild_id is None:
        return NORMAL_PREFIX
    return GUILD_CUSTOM_PREFIXES.get(guild_id, CUSTOM_PREFIX)


def get_tier_config(tier: int = 0) -> dict:
    return TIERS.get(tier, TIERS[0])


def allows_noprefix(user_id: int, tier: int = 0) -> bool:
    """True for VIP users / owners or tiers with no_prefix enabled."""
    return is_vip_user(user_id) or bool(get_tier_config(tier).get("no_prefix", False))


def extract_command_input(
    content: str,
    *,
    user_id: int = 0,
    guild_id: int | None = None,
    tier: int = 0,
    known_commands: Iterable[str] = (),
    extra_prefixes: Iterable[str] = (),
) -> tuple[str | None, str]:
    """
    Resolve command invocation in priority order:
    1. Normal prefix ('/')
    2. Custom / guild prefix ('.' by default)
    3. VIP No-Prefix (for VIP users/owners, only when first word matches a known command)
    """
    if not content:
        return None, ""

    text = content.lstrip()
    guild_prefix = get_guild_prefix(guild_id)

    candidates = [NORMAL_PREFIX, guild_prefix, DEFAULT_PREFIX, *extra_prefixes]
    for prefix in sorted({p for p in candidates if p}, key=len, reverse=True):
        if text.startswith(prefix):
            remainder = text[len(prefix):].strip()
            if remainder:
                return prefix, remainder

    if allows_noprefix(user_id, tier):
        parts = text.split(maxsplit=1)
        first_word = parts[0].lower()
        command_set = {c.lower() for c in known_commands}
        if first_word in command_set:
            return NOPREFIX_TOKEN, text

    return None, ""


async def get_bot_prefixes(bot, message: discord.Message) -> list[str]:
    """Dynamic prefix list for discord.py commands.Bot if needed."""
    guild_id = message.guild.id if message.guild else None
    prefixes = [NORMAL_PREFIX, get_guild_prefix(guild_id)]

    if allows_noprefix(message.author.id):
        prefixes.append(NOPREFIX_TOKEN)

    # Deduplicate while preserving order
    seen: list[str] = []
    for p in prefixes:
        if p not in seen:
            seen.append(p)
    return seen
