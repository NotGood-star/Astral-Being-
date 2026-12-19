import time
import discord
from config import DEFAULT_PREFIX, OWNER_IDS, TIERS

NORMAL_PREFIX = "/"
CUSTOM_PREFIX = "."

# Zero-database runtime storage for owner-managed VIP entries: {user_id: expires_at_or_None}
VIP_USERS: dict[int, float | None] = {}
GUILD_CUSTOM_PREFIXES: dict[int, str] = {}


def is_owner(user_id: int) -> bool:
    return user_id in OWNER_IDS


def set_vip_user(user_id: int, state: bool, duration_seconds: int = 0) -> None:
    """Enable or disable VIP status for a user. duration_seconds=0 means infinite."""
    if not state:
        VIP_USERS.pop(user_id, None)
        return
    VIP_USERS[user_id] = None if duration_seconds <= 0 else (time.time() + duration_seconds)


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
