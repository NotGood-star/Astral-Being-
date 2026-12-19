import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN", "")
CLIENT_ID = os.getenv("CLIENT_ID", "")
DEFAULT_PREFIX = os.getenv("DEFAULT_PREFIX", "!")
PORT = int(os.getenv("PORT", "10000"))

OWNER_IDS: set[int] = {
    int(uid.strip())
    for uid in os.getenv("OWNER_IDS", "").split(",")
    if uid.strip().isdigit()
}

COLORS = {
    "primary": 0xF1C40F,  # Golden
    "gold":    0xF1C40F,
    "success": 0xF1C40F,
    "error":   0xED4245,
    "warn":    0xF39C12,
    "premium": 0xFFD700,
}

# Exact IDs from your latest Discord Developer Portal upload (84056 - 84090)
APP_EMOJI_IDS: dict[str, int] = {
    # Page 2 (84056 - 84065)
    "84056": 1583815299348697191,
    "84057": 1583815302205145108,
    "84058": 1583815306508509326,
    "84059": 1583815309507174573,
    "84060": 1583815312762085386,
    "84061": 1583815315731779725,
    "84062": 1583815318147702844,
    "84063": 1583815320525734130,
    "84064": 1583815323075874876,
    "84065": 1583815326053826570,
    # Page 1 (84066 - 84090)
    "84066": 1583815329405210726,
    "84067": 1583815424640946286,
    "84068": 1583815427577086043,
    "84069": 1583815429686558802,
    "84070": 1583815432777900062,
    "84071": 1583815435328159865,
    "84072": 1583815437869916200,
    "84073": 1583815440314933309,
    "84074": 1583815444543053864,
    "84075": 1583815447424405727,
    "84076": 1583815452151382166,
    "84077": 1583815456584769636,
    "84078": 1583815459424313494,
    "84079": 1583815461898821723,
    "84080": 1583815468987191439,
    "84081": 1583815472191770687,
    "84082": 1583815474532192357,
    "84083": 1583815476818084122,
    "84084": 1583815479120625796,
    "84085": 1583815482333462580,
    "84086": 1583815485844230226,
    "84087": 1583815488629252196,
    "84088": 1583815493695967263,
    "84089": 1583815496682311720,
    "84090": 1583815506572484668,
}[span_3](start_span)[span_3](end_span)[span_4](start_span)[span_4](end_span)[span_5](start_span)[span_5](end_span)

def _fmt(name: str, eid: int) -> str:
    return f"<:{name}:{eid}>"

# Semantic keys mapped to your uploaded IDs (auto-refreshed with real portal names on boot)
EMOJIS: dict[str, str] = {
    # Status & UI
    "tick":         _fmt("84090", APP_EMOJI_IDS["84090"]),
    "shield_ok":    _fmt("84089", APP_EMOJI_IDS["84089"]),
    "cross":        _fmt("84088", APP_EMOJI_IDS["84088"]),
    "cross_circle": _fmt("84087", APP_EMOJI_IDS["84087"]),
    "warn":         _fmt("84086", APP_EMOJI_IDS["84086"]),
    "chevron":      _fmt("84085", APP_EMOJI_IDS["84085"]),
    "arrow_white":  _fmt("84084", APP_EMOJI_IDS["84084"]),
    "arrow_pink":   _fmt("84083", APP_EMOJI_IDS["84083"]),

    # Rewards, roles & badges
    "crown_dark":   _fmt("84082", APP_EMOJI_IDS["84082"]),
    "code_crown":   _fmt("84081", APP_EMOJI_IDS["84081"]),
    "crown_blue":   _fmt("84080", APP_EMOJI_IDS["84080"]),
    "link":         _fmt("84079", APP_EMOJI_IDS["84079"]),
    "chevron_down": _fmt("84078", APP_EMOJI_IDS["84078"]),
    "bot_badge":    _fmt("84077", APP_EMOJI_IDS["84077"]),
    "code_brackets":_fmt("84076", APP_EMOJI_IDS["84076"]),
    "heart_camo":   _fmt("84075", APP_EMOJI_IDS["84075"]),
    "love_pack":    _fmt("84074", APP_EMOJI_IDS["84074"]),
    "i_love_u":     _fmt("84073", APP_EMOJI_IDS["84073"]),
    "couple":       _fmt("84072", APP_EMOJI_IDS["84072"]),
    "vip":          _fmt("84071", APP_EMOJI_IDS["84071"]),
    "crown_gold":   _fmt("84070", APP_EMOJI_IDS["84070"]),
    "ship":         _fmt("84069", APP_EMOJI_IDS["84069"]),
    "pepe":         _fmt("84068", APP_EMOJI_IDS["84068"]),
    "quill":        _fmt("84067", APP_EMOJI_IDS["84067"]),
    "trophy":       _fmt("84066", APP_EMOJI_IDS["84066"]),

    # Games & server utility
    "panda":        _fmt("84065", APP_EMOJI_IDS["84065"]),
    "ban":          _fmt("84064", APP_EMOJI_IDS["84064"]),
    "ghost":        _fmt("84063", APP_EMOJI_IDS["84063"]),
    "mute":         _fmt("84062", APP_EMOJI_IDS["84062"]),
    "clock":        _fmt("84061", APP_EMOJI_IDS["84061"]),
    "event":        _fmt("84060", APP_EMOJI_IDS["84060"]),
    "tickets":      _fmt("84059", APP_EMOJI_IDS["84059"]),
    "prism":        _fmt("84058", APP_EMOJI_IDS["84058"]),
    "controller":   _fmt("84057", APP_EMOJI_IDS["84057"]),
    "cat_wave":     _fmt("84056", APP_EMOJI_IDS["84056"]),

    # Clean aliases for embeds/cogs
    "ok":           _fmt("84090", APP_EMOJI_IDS["84090"]),
    "err":          _fmt("84088", APP_EMOJI_IDS["84088"]),
    "bullet":       _fmt("84085", APP_EMOJI_IDS["84085"]),
    "crown":        _fmt("84070", APP_EMOJI_IDS["84070"]),
    "games":        _fmt("84057", APP_EMOJI_IDS["84057"]),
}

TIERS = {
    0: {"name": "Free",      "badge": EMOJIS["bullet"],     "no_prefix": False, "max_prefix_len": 3},
    1: {"name": "Cody Plus", "badge": EMOJIS["crown_blue"], "no_prefix": False, "max_prefix_len": 5},
    2: {"name": "Cody Pro",  "badge": EMOJIS["crown_gold"], "no_prefix": True,  "max_prefix_len": 10},
}
