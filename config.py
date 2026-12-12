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
    "success": 0xF1C40F,  # Golden
    "error":   0xED4245,
    "warn":    0xF39C12,
    "premium": 0xFFD700,
}

EMOJIS = {
    # Directional arrows
    "arrow_up":     "<:arrow_up:1079007272828678194>",
    "arrow_right":  "<:arrow_right:1555493779635568713>",
    "arrow_left":   "<:arrow_left:1079007274124705902>",
    "arrow_down":   "<:arrow_down:1565993833592786945>",
    "arrow_blue":   "<:Arrow_Blue:000000000000000000>",
    "arrow_yellow": "<:Arrow_Yellow:1579876542513942700>",
    "arrow":        "<:ARROW:000000000000000000>",

    # Core brand & status emojis
    "arrow_white":  "<a:Arrow_White:1580758514320674976>",
    "tick":         "<a:tick:1580986065362362469>",
    "greenver":     "<a:greenver:1580239447411392614>",
    "cross":        "<a:Animated_Cross:1580758787587973264>",
    "owner":        "<:co_owner:1567575273656811532>",
    "bot_owner":    "<:whitecrown:000000000000000000>",
    "rules":        "<:IND_dbook:000000000000000000>",
    "vip":          "<a:lovelybear:1579879846069403764>",
    "clown":        "<:Face_to_Clown~1:000000000000000000>",
    "premium":      "<a:blackboost:1579879346846572701>",
    "announce":     "<:announce:1579876528207036456>",

    # Social & relationship emojis
    "marry":        "<a:lifeline_teasing_rashu:1580239455481106564>",
    "divorce":      "<:broken_heart:1580212781292982406>",
    "crush":        "<a:miruscatlove:1580570211604635818>",

    # Module & Game emojis
    "coins":        "<a:coins:1580761981626097746>",
    "game_coin":    "<a:a_1fa99:1580882200390402159>",
    "prize":        "<a:EventPing:1581101175405543434>",
    "chat":         "<a:ANIMATEDCHATTING:1581101198277218374>",
    "crown":        "<:crown_1:1571412886620868719>",
    "unlock":       "<:1927unlocked:1580761985111429180>",
    "giveaway":     "<a:Giveawaya:1580761988471197710>",
    "ticket":       "<a:Tickets:1580761983341428816>",
    "welcome":      "<a:welcome:1580762526109405376>",
    "goodbye":      "<:22236_mochabye:1580762527598641184>",

    # 10 Games emojis
    "roulette":     "<a:a_1f52b:1580881981867163779>",
    "mafia":        "<a:a_1f575:1580881992529219594>",
    "chairs":       "<a:a_1fa91:1580882196732846120>",
    "fastclick":    "<a:a_26a1:1580882279721603182>",
    "fasttype":     "<a:a_2328:1580882214038540288>",
    "guessanimal":  "<a:a_1f981:1580882111915757589>",
    "guessname":    "<a:a_1f3f3:1580881683324870756>",
    "guessnumber":  "<a:a_1f522:1580881963886059600>",
    "hotpotato":    "<a:a_1f954:1580882104764342332>",
    "scramble":     "<a:a_1f500:1580881908185964565>",
    "games":        "<a:games:1581103860158701780>",
    "dot":          "<a:dot:1581103854014046218>",
    
    # Clean aliases
    "ok":      "<a:tick:1580986065362362469>",
    "err":     "<a:Animated_Cross:1580758787587973264>",
    "bullet":  "<:Arrow_Yellow:1579876542513942700>",
    "pointer": "<a:Arrow_White:1580758514320674976>",
    "plus":    "<a:lovelybear:1579879846069403764>",
    "pro":     "<a:blackboost:1579879346846572701>",
    "orbies":  "<a:coins:1580761981626097746>",
}

TIERS = {
    0: {"name": "Free",      "badge": EMOJIS["bullet"], "no_prefix": False, "max_prefix_len": 3},
    1: {"name": "Cody Plus", "badge": EMOJIS["plus"],   "no_prefix": False, "max_prefix_len": 5},
    2: {"name": "Cody Pro",  "badge": EMOJIS["pro"],    "no_prefix": True,  "max_prefix_len": 10},
}
