import time
from typing import Iterable
import discord
from config import DEFAULT_PREFIX, OWNER_IDS, TIERS

NORMAL_PREFIX = "/"
CUSTOM_PREFIX = "."
NOPREFIX_TOKEN = ""

# Zero-database runtime storage: {user_id: expires_at_unix_timestamp_or_None_for_infinite}
VIP_USERS: dict[int, float | None] = {}
GUILD_CUSTOM_PREFIXES: dict[int, str] = {}


def is_owner(user_id: int) -> bool:
    return user_id in OWNER_IDS


def set_vip_user(user_id: int, state: bool, duration_seconds: int = 0) -> None:
    """Enable or disable VIP No-Prefix for a user. duration_seconds=0 means infinite."""
    if not state:
        VIP_USERS.pop(user_id, None)
        return
    if duration_seconds <= 0:
        VIP_USERS[user_id] = None  # Infinite
    else:
        VIP_USERS[user_id] = time.time() + duration_seconds


def get_vip_expiry(user_id: int) -> tuple[bool, float | None]:
    """Returns (is_active, expires_at). expires_at is None if infinite."""
    if user_id in OWNER_IDS:
        return True, None
    if user_id not in VIP_USERS:
        return False, None
    expiry = VIP_USERS[user_id]
    if expiry is not None and time.time() >= expiry:
        VIP_USERS.pop(user_id, None)
        return False, None
    return True, expiry


def is_vip_user(user_id: int) -> bool:
    active, _ = get_vip_expiry(user_id)
    return active


def get_guild_prefix(guild_id: int | None) -> str:
    if guild_id is None:
        return NORMAL_PREFIX
    return GUILD_CUSTOM_PREFIXES.get(guild_id, CUSTOM_PREFIX)


def get_tier_config(tier: int = 0) -> dict:
    return TIERS.get(tier, TIERS[0])


def allows_noprefix(user_id: int, tier: int = 0) -> bool:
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
    guild_id = message.guild.id if message.guild else None
    prefixes = [NORMAL_PREFIX, get_guild_prefix(guild_id)]

    if allows_noprefix(message.author.id):
        prefixes.append(NOPREFIX_TOKEN)

    seen: list[str] = []
    for p in prefixes:
        if p not in seen:
            seen.append(p)
    return seen
