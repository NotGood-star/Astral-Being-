import asyncio
import random
import discord
from config import EMOJIS
from utils.embeds import CodyEmbed
from .base import GamesManager


class MafiaTargetSelect(discord.ui.Select):
    def __init__(self, killer: discord.Member, targets: list[discord.Member]):
        self.killer = killer
        self.chosen_id: int | None = None
        options = [discord.SelectOption(label=t.display_name[:80], value=str(t.id)) for t in targets[:25]]
        super().__init__(placeholder="Mafia: pick a night target (10s)...", options=options)

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.killer.id:
            return await interaction.response.send_message(
                embed=CodyEmbed.error("Only the chosen Mafia member can pick the night target!", interaction.user),
                ephemeral=True,
            )
        self.chosen_id = int(self.values[0])
        self.view.stop()
        await interaction.response.defer()


class MafiaTargetView(discord.ui.View):
    def __init__(self, killer: discord.Member, targets: list[discord.Member]):
        super().__init__(timeout=10)
        self.select = MafiaTargetSelect(killer, targets)
        self.add_item(self.select)


async def run_mafia(manager: GamesManager, channel: discord.TextChannel, players: list[discord.Member]):
    alive = list(players)
    mafia_count = max(1, len(alive) // 4)
    mafia_ids = {m.id for m in random.sample(alive, mafia_count)}

    for p in alive:
        role_txt = (
            "**MAFIA** — eliminate the town without getting voted out!"
            if p.id in mafia_ids
            else "**TOWN** — find and vote out the Mafia!"
        )
        try:
            await p.send(
                embed=CodyEmbed(
                    style="gold",
                    title=f"{EMOJIS['mafia']} Your Secret Mafia Role",
                    description=f"{EMOJIS['arrow_white']} You are {role_txt}",
                )
            )
        except discord.Forbidden:
            pass

    await channel.send(
        embed=CodyEmbed(
            style="gold",
            title=f"{EMOJIS['mafia']} Mafia Started!",
            description=f"{EMOJIS['arrow_white']} `{len(alive)}` players • `{mafia_count}` Mafia hidden among you.",
        )
    )

    while True:
        mafia_alive = [p for p in alive if p.id in mafia_ids]
        town_alive = [p for p in alive if p.id not in mafia_ids]
        if not mafia_alive:
            reward = manager.award_coins(town_alive, 75)
            await channel.send(
                embed=CodyEmbed(style="gold", title=f"{EMOJIS['mafia']} Town Wins!", description=reward)
            )
            return
        if len(mafia_alive) >= len(town_alive):
            reward = manager.award_coins(mafia_alive, 90)
            await channel.send(
                embed=CodyEmbed(style="gold", title=f"{EMOJIS['mafia']} Mafia Wins!", description=reward)
            )
            return

        killer = random.choice(mafia_alive)
        view = MafiaTargetView(killer, town_alive)
        night_msg = await channel.send(
            embed=CodyEmbed(
                style="gold",
                title=f"{EMOJIS['mafia']} Night Falls...",
                description=f"{EMOJIS['arrow_white']} Mafia has **10 seconds** to choose a target.",
            ),
            view=view,
        )
        await view.wait()
        await night_msg.edit(view=None)
        victim = (
            next((p for p in town_alive if p.id == view.select.chosen_id), None)
            or random.choice(town_alive)
        )
        alive.remove(victim)

        mafia_alive = [p for p in alive if p.id in mafia_ids]
        town_alive = [p for p in alive if p.id not in mafia_ids]
        if len(mafia_alive) >= len(town_alive):
            reward = manager.award_coins(mafia_alive, 90)
            await channel.send(
                embed=CodyEmbed(
                    style="gold",
                    title=f"{EMOJIS['mafia']} Mafia Wins!",
                    description=f"{victim.mention} was eliminated in the night.\n{reward}",
                )
            )
            return

        alive_ids = {p.id for p in alive}
        votes: dict[int, int] = {}
        await channel.send(
            embed=CodyEmbed(
                style="gold",
                title=f"{EMOJIS['mafia']} Day Discussion & Vote (15s)",
                description=f"{victim.mention} was found eliminated! Mention `@player` in chat to vote them out.",
            )
        )

        def vote_check(m: discord.Message) -> bool:
            return (
                m.channel.id == channel.id
                and m.author.id in alive_ids
                and len(m.mentions) == 1
                and m.mentions[0].id in alive_ids
            )

        end_t = asyncio.get_running_loop().time() + 15
        while True:
            rem = end_t - asyncio.get_running_loop().time()
            if rem <= 0:
                break
            try:
                msg = await manager.bot.wait_for("message", timeout=rem, check=vote_check)
                votes[msg.author.id] = msg.mentions[0].id
            except asyncio.TimeoutError:
                break

        if votes:
            counts: dict[int, int] = {}
            for target_id in votes.values():
                counts[target_id] = counts.get(target_id, 0) + 1
            voted_id = max(counts, key=lambda k: counts[k])
            voted_member = next(p for p in alive if p.id == voted_id)
            alive.remove(voted_member)
            was_mafia = "was **MAFIA**!" if voted_id in mafia_ids else "was **innocent Town**."
            await channel.send(
                embed=CodyEmbed.warn(f"The town voted out {voted_member.mention} — they {was_mafia}")
            )
        else:
            await channel.send(embed=CodyEmbed.warn("No votes cast — nobody was voted out."))


def register(manager: GamesManager):
    manager.register_game(
        key="mafia",
        name="Mafia",
        emoji=EMOJIS["mafia"],
        min_players=5,
        desc="Secret roles, night kills and day votes. Find the Mafia — or hide among the town!",
        runner=run_mafia,
                                                )
  
