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
    "game_coin":    "<:Coin:1581115664645488753>",
    "trophy":       "<:Trophy:1581115823626387707>",
    "prize":        "<a:EventPing:1581101175405543434>",
    "chat":         "<a:ANIMATEDCHATTING:1581101198277218374>",
    "crown":        "<:Crown:1581116420522123334>",
    "games":        "<a:games:1581103860158701780>",
    "dot":          "<a:dot:1581103854014046218>",
    "unlock":       "<:1927unlocked:1580761985111429180>",
    "giveaway":     "<a:Giveawaya:1580761988471197710>",
    "ticket":       "<a:Tickets:1580761983341428816>",
    "welcome":      "<a:welcome:1580762526109405376>",
    "goodbye":      "<:22236_mochabye:1580762527598641184>",

    # 10 Games emojis
    "roulette":     "<:Pepe_Gun:1581113452032819240>",
    "mafia":        "<:Mafia:1581114226171453640>",
    "chairs":       "<:Pepe_Chair:1581113108531908648>",
    "fastclick":    "<:Click:1581115133399146557>",
    "fasttype":     "<:FastTyper:1581115476346536117>",
    "guessanimal":  "<:Animals:1581115124121342043>",
    "guessname":    "<:Flag:1581115129972662283>",
    "guessnumber":  "<:GTN:1581115127326056560>",
    "hotpotato":    "<:Potato:1581114228993957928>",
    "scramble":     "<:Scramble:1581116163109421106>",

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
```[span_1](start_span)[span_1](end_span)

---

### 2. `cogs/games/chairs.py`
```python
import asyncio
import random
import discord
from config import EMOJIS
from utils.embeds import CodyEmbed
from .base import GamesManager


class GrabChairView(discord.ui.View):
    def __init__(self, remaining_ids: set[int], seats_available: int):
        super().__init__(timeout=10)
        self.remaining_ids = remaining_ids
        self.seats_available = seats_available
        self.claimed_ids: list[int] = []
        self.closed = False

    @discord.ui.button(label="Grab a Chair!", style=discord.ButtonStyle.success)
    async def grab_chair(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.closed:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("The music round already ended!", interaction.user),
                ephemeral=True,
            )
        if interaction.user.id not in self.remaining_ids:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("You aren't in this round!", interaction.user),
                ephemeral=True,
            )
        if interaction.user.id in self.claimed_ids:
            return await interaction.response.send_message(
                embed=CodyEmbed.warn("You already grabbed a chair!", interaction.user),
                ephemeral=True,
            )
        if len(self.claimed_ids) >= self.seats_available:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("All chairs are already taken!", interaction.user),
                ephemeral=True,
            )

        self.claimed_ids.append(interaction.user.id)
        left = self.seats_available - len(self.claimed_ids)
        await interaction.response.send_message(
            embed=CodyEmbed.success(
                f"{EMOJIS['chairs']} You grabbed a chair! (**{left}** left)",
                interaction.user,
            ),
            ephemeral=True,
        )
        if len(self.claimed_ids) >= self.seats_available:
            self.closed = True
            self.stop()


async def run_chairs(manager: GamesManager, channel: discord.TextChannel, players: list[discord.Member]):
    alive = list(players)
    round_num = 0

    while len(alive) > 1:
        round_num += 1
        seats = len(alive) - 1
        alive_ids = {m.id for m in alive}
        member_map = {m.id: m for m in alive}

        await channel.send(
            embed=CodyEmbed(
                style="gold",
                title=f"{EMOJIS['chairs']} Musical Chairs — Round {round_num}",
                description=(
                    f"{EMOJIS['dot']} Music is playing for **{len(alive)}** players...\n"
                    f"{EMOJIS['dot']} There will be **{seats}** chair(s) when the music stops!"
                ),
            )
        )
        await asyncio.sleep(random.uniform(2.5, 4.5))

        view = GrabChairView(alive_ids, seats)
        stop_msg = await channel.send(
            embed=CodyEmbed(
                style="gold",
                title=f"{EMOJIS['chairs']} MUSIC STOPPED! Grab a Chair!",
                description=(
                    f"{EMOJIS['arrow_right']} Click **Grab a Chair!** now!\n"
                    f"{EMOJIS['dot']} Available chairs: **{seats}**"
                ),
            ),
            view=view,
        )

        while not view.closed and not view.is_finished():
            await asyncio.sleep(0.25)
            if view.is_finished():
                break

        view.closed = True
        for child in view.children:
            if isinstance(child, discord.ui.Button):
                child.disabled = True
        try:
            await stop_msg.edit(view=view)
        except discord.HTTPException:
            pass

        unclaimed_ids = [uid for uid in alive_ids if uid not in view.claimed_ids]
        if unclaimed_ids:
            eliminated_id = random.choice(unclaimed_ids)
        else:
            eliminated_id = alive[-1].id

        eliminated_member = member_map[eliminated_id]
        alive = [m for m in alive if m.id != eliminated_id]

        await channel.send(
            embed=CodyEmbed(
                style="warn",
                title=f"{EMOJIS['chairs']} Round {round_num} Elimination",
                description=(
                    f"{EMOJIS['cross']} {eliminated_member.mention} didn't get a chair in time and is out!\n"
                    f"{EMOJIS['dot']} Remaining players: **{len(alive)}**"
                ),
            )
        )
        await asyncio.sleep(2.0)

    winner = alive[0]
    reward = 25
    manager.award_coins(winner.id, reward)
    await channel.send(
        embed=CodyEmbed(
            style="gold",
            title=f"{EMOJIS['trophy']} Musical Chairs Winner!",
            description=(
                f"{EMOJIS['crown']} {winner.mention} won **Musical Chairs**!\n"
                f"{EMOJIS['prize']} Earned **+{reward}** {EMOJIS['game_coin']} coins!"
            ),
            user=winner,
        )
    )


def register(manager: GamesManager):
    manager.register_game(
        key="chairs",
        name="Musical Chairs",
        emoji=EMOJIS["chairs"],
        min_players=3,
        description="Music plays, then stops — grab a chair! There's always one chair too few.",
        runner=run_chairs,
    )
```[span_2](start_span)[span_2](end_span)

---

### If `Pepe_Chair`, `GTN`, or `FastTyper` Still Shows as Plain Text
When a custom app emoji in `EMOJIS` has the right `<:Name:ID>` tag from the Developer Portal but still shows as raw text in Discord, it is almost always one of two things[span_3](start_span)[span_3](end_span):
1. **A game file or `base.py` has its own fallback dict/string** (for example `game_emojis = {"chairs": ":Pepe_Chair:"}`) that overrides or ignores `EMOJIS["chairs"]`.
2. **Discord's client cache or app emoji permission scope** hasn't refreshed after upload—restarting Discord (`Ctrl+R` or closing/reopening mobile) and re-running `/games` or `!games` after Render redeploys forces the fresh embed to render.

If you want me to check `cogs/games/base.py`, `cogs/games/guessnumber.py`, or `cogs/games/fasttype.py` too, paste any of them here and I'll inspect them right away.
