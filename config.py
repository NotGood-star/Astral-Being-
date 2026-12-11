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
    "primary": 0x5865F2,
    "success": 0x00D166,
    "error":   0xED4245,
    "warn":    0xFEE75C,
    "premium": 0xF47FFF,
}

EMOJIS = {
    # Directional arrows
    "arrow_up":    "<:arrow_up:1079007272828678194>",
    "arrow_right": "<:arrow_right:1555493779635568713>",
    "arrow_left":  "<:arrow_left:1079007274124705902>",
    "arrow_down":  "<:arrow_down:1565993833592786945>",

    # Core brand & status emojis
    "arrow_yellow": "<:yellowarrow:1579876542513942700>",
    "arrow_white":  "<a:Arrow_White:1580758514320674976>",
    "tick":         "<a:greenver:1580239447411392614>",
    "cross":        "<a:Animated_Cross:1580758787587973264>",
    "owner":        "<:co_owner:1567575273656811532>",
    "vip":          "<a:VIP:1545981765359763587>",
    "premium":      "<a:blackboost:1579879346846572701>",
    "announce":     "<:announce:1579876528207036456>",

    # Module emojis
    "coins":        "<a:coins:1580761981626097746>",
    "unlock":       "<:1927unlocked:1580761985111429180>",
    "giveaway":     "<a:Giveawaya:1580761988471197710>",
    "ticket":       "<a:Tickets:1580761983341428816>",
    "welcome":      "<a:welcome:1580762526109405376>",
    "goodbye":      "<:22236_mochabye:1580762527598641184>",

    # Clean aliases
    "ok":      "<a:greenver:1580239447411392614>",
    "err":     "<a:Animated_Cross:1580758787587973264>",
    "bullet":  "<:yellowarrow:1579876542513942700>",
    "pointer": "<a:Arrow_White:1580758514320674976>",
    "plus":    "<a:VIP:1545981765359763587>",
    "pro":     "<a:blackboost:1579879346846572701>",
    "orbies":  "<a:coins:1580761981626097746>",
}

TIERS = {
    0: {"name": "Free",      "badge": EMOJIS["bullet"], "no_prefix": False, "max_prefix_len": 3},
    1: {"name": "Cody Plus", "badge": EMOJIS["plus"],   "no_prefix": False, "max_prefix_len": 5},
    2: {"name": "Cody Pro",  "badge": EMOJIS["pro"],    "no_prefix": True,  "max_prefix_len": 10},
}
