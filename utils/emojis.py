import re
from typing import Dict
import discord
from config import APP_EMOJI_IDS, EMOJIS

ID_TO_CANONICAL_KEYS: Dict[int, list[str]] = {
    eid: [key]
    for key, eid in APP_EMOJI_IDS.items()
}

# Attach friendly aliases to IDs that have clear roles
_ALIAS_BY_ID: Dict[int, list[str]] = {
    1583815506572484668: ["tick", "ok"],
    1583815496682311720: ["shield_ok"],
    1583815493695967263: ["cross", "err"],
    1583815488629252196: ["cross_circle"],
    1583815485844230226: ["warn"],
    1583815482333462580: ["chevron", "bullet"],
    1583815479120625796: ["arrow_white"],
    1583815476818084122: ["arrow_pink"],
    1583815474532192357: ["crown_dark"],
    1583815472191770687: ["code_crown"],
    1583815468987191439: ["crown_blue"],
    1583815461898821723: ["link"],
    1583815459424313494: ["chevron_down"],
    1583815456584769636: ["bot_badge"],
    1583815452151382166: ["code_brackets"],
    1583815447424405727: ["heart_camo"],
    1583815444543053864: ["love_pack"],
    1583815440314933309: ["i_love_u"],
    1583815437869916200: ["couple"],
    1583815435328159865: ["vip"],
    1583815432777900062: ["crown_gold", "crown"],
    1583815429686558802: ["ship"],
    1583815427577086043: ["pepe"],
    1583815424640946286: ["quill"],
    1583815329405210726: ["trophy"],
    1583815326053826570: ["panda"],
    1583815323075874876: ["ban"],
    1583815320525734130: ["ghost"],
    1583815318147702844: ["mute"],
    1583815315731779725: ["clock"],
    1583815312762085386: ["event"],
    1583815309507174573: ["tickets"],
    1583815306508509326: ["prism"],
    1583815302205145108: ["controller", "games"],
    1583815299348697191: ["cat_wave"],
    "mod_dot": "<:84510:1584203596294258698>",
    "kick": "<:84504:1584203082328182884>",
    "ban": "<:84505:1584203079861936319>",
    "timeout": "<:84506:1584203076900888686>",
    "mute": "<:84507:1584203074178646086>",
    "jail": "<:84508:1584203071771246672>",
    
}

_COLON_TAG_RE = re.compile(r"(?<!<)(?<!a):([A-Za-z0-9_~]+):(?!\d+>)")


async def sync_app_emojis(bot: discord.Client, emojis_dict: Dict[str, str] = EMOJIS) -> int:
    """Fetch live application emojis from Discord so name + animated flag always match."""
    try:
        fetched = await bot.fetch_application_emojis()
    except Exception:
        return 0

    synced = 0
    for emoji in fetched:
        prefix = "a" if emoji.animated else ""
        formatted = f"<{prefix}:{emoji.name}:{emoji.id}>"
        emojis_dict[str(emoji.id)] = formatted
        emojis_dict[emoji.name] = formatted
        emojis_dict[emoji.name.lower()] = formatted
        for alias in _ALIAS_BY_ID.get(emoji.id, []):
            emojis_dict[alias] = formatted
        synced += 1
    return synced


def resolve_emojis(text: str, emojis_dict: Dict[str, str] = EMOJIS) -> str:
    if not text or ":" not in text:
        return text
    return _COLON_TAG_RE.sub(lambda m: emojis_dict.get(m.group(1), m.group(0)), text)
