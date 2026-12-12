import os
import re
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
    "primary": 0xF1C40F,
    "gold":    0xF1C40F,
    "success": 0xF1C40F,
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
    "game_coin":    "<:Coin:1581115664645488753>",
    "Coin":         "<:Coin:1581115664645488753>",
    "trophy":       "<:Trophy:1581115823626387707>",
    "Trophy":       "<:Trophy:1581115823626387707>",
    "prize":        "<a:EventPing:1581101175405543434>",
    "chat":         "<a:ANIMATEDCHATTING:1581101198277218374>",
    "crown":        "<:Crown:1581116420522123334>",
    "Crown":        "<:Crown:1581116420522123334>",
    "games":        "<a:games:1581103860158701780>",
    "dot":          "<a:dot:1581103854014046218>",
    "unlock":       "<:1927unlocked:1580761985111429180>",
    "giveaway":     "<a:Giveawaya:1580761988471197710>",
    "ticket":       "<a:Tickets:1580761983341428816>",
    "welcome":      "<a:welcome:1580762526109405376>",
    "goodbye":      "<:22236_mochabye:1580762527598641184>",

    # 10 Games emojis
    "roulette":     "<:Pepe_Gun:1581113452032819240>",
    "Pepe_Gun":     "<:Pepe_Gun:1581113452032819240>",
    "mafia":        "<:Mafia:1581114226171453640>",
    "Mafia":        "<:Mafia:1581114226171453640>",
    "chairs":       "<:Pepe_Chair:1581113108531908648>",
    "Pepe_Chair":   "<:Pepe_Chair:1581113108531908648>",
    "fastclick":    "<:Click:1581115133399146557>",
    "Click":        "<:Click:1581115133399146557>",
    "fasttype":     "<:FastTyper:1581115476346536117>",
    "FastTyper":    "<:FastTyper:1581115476346536117>",
    "guessanimal":  "<:Animals:1581115124121342043>",
    "Animals":      "<:Animals:1581115124121342043>",
    "guessname":    "<:Flag:1581115129972662283>",
    "Flag":         "<:Flag:1581115129972662283>",
    "guessnumber":  "<:GTN:1581115127326056560>",
    "GTN":          "<:GTN:1581115127326056560>",
    "hotpotato":    "<:Potato:1581114228993957928>",
    "Potato":       "<:Potato:1581114228993957928>",
    "scramble":     "<:Scramble:1581116163109421106>",
    "Scramble":     "<:Scramble:1581116163109421106>",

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

_COLON_EMOJI_RE = re.compile(r"(?<!<)(?<!a):([A-Za-z0-9_~]+):(?!\d+>)")


def resolve_emojis(text: str) -> str:
    if not text or ":" not in text:
        return text
    return _COLON_EMOJI_RE.sub(lambda m: EMOJIS.get(m.group(1), m.group(0)), text)
    
