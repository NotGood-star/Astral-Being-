import asyncio
import discord
from discord import app_commands
from discord.ext import commands
import yt_dlp

from config import EMOJIS
from utils.embeds import CodyEmbed

YTDL_OPTIONS = {
    "format": "bestaudio/best",
    "noplaylist": True,
    "quiet": True,
    "no_warnings": True,
    "default_search": "ytsearch1",
    "source_address": "0.0.0.0",
    "extractor_args": {
        "youtube": {
            "player_client": ["default", "web_embedded"],
        }
    },
}

FFMPEG_OPTIONS = {
    "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
    "options": "-vn",
}

ytdl = yt_dlp.YoutubeDL(YTDL_OPTIONS)


def _extract_info(query: str) -> dict:
    # Direct URL: try it directly first; text search: SoundCloud first to avoid Render YouTube IP blocks
    is_url = query.startswith("http://") or query.startswith("https://")
    candidates = [query] if is_url else [f"scsearch1:{query}", f"ytsearch1:{query}"]

    last_error = None
    for candidate in candidates:
        try:
            info = ytdl.extract_info(candidate, download=False)
            if "entries" in info:
                entries = [e for e in info["entries"] if e]
                if not entries:
                    continue
                info = entries[0]
            return {
                "title": info.get("title", "Unknown Track"),
                "url": info["url"],
                "webpage_url": info.get("webpage_url", ""),
                "duration": info.get("duration", 0),
                "thumbnail": info.get("thumbnail"),
            }
        except Exception as e:
            last_error = e
            continue

    raise last_error or RuntimeError("Could not find a playable stream for that query.")


def _fmt_duration(seconds: int | None) -> str:
    if not seconds:
        return "Live"
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


class MusicCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # {guild_id: [track_dict, ...]}
        self.queues: dict[int, list[dict]] = {}
        # {guild_id: current_track_dict}
        self.now_playing: dict[int, dict] = {}

    def _play_next(self, guild: discord.Guild):
        vc = guild.voice_client
        if not vc or not vc.is_connected():
            return

        queue = self.queues.get(guild.id, [])
        if not queue:
            self.now_playing.pop(guild.id, None)
            return

        track = queue.pop(0)
        self.now_playing[guild.id] = track
        source = discord.FFmpegPCMAudio(track["url"], **FFMPEG_OPTIONS)
        vc.play(
            source,
            after=lambda err: print(f"[Music] Player error: {err}") if err else self._play_next(guild),
        )

    async def _ensure_voice(self, guild: discord.Guild, member: discord.Member) -> discord.VoiceClient | str:
        if not member.voice or not member.voice.channel:
            return "You need to be in a voice channel first."
        channel = member.voice.channel
        vc = guild.voice_client
        if not vc:
            vc = await channel.connect()
        elif vc.channel != channel:
            await vc.move_to(channel)
        return vc

    async def _handle_play(self, guild: discord.Guild, user: discord.Member, query: str) -> CodyEmbed:
        vc = await self._ensure_voice(guild, user)
        if isinstance(vc, str):
            return CodyEmbed.error(vc, user)

        loop = asyncio.get_running_loop()
        track = await loop.run_in_executor(None, _extract_info, query)
        track["requester"] = user.mention

        dot = EMOJIS.get("mod_dot", "•")
        if vc.is_playing() or vc.is_paused():
            self.queues.setdefault(guild.id, []).append(track)
            embed = CodyEmbed(
                title=f"{dot} Added to Queue",
                description=(
                    f"> {dot} **Track:** [{track['title']}]({track['webpage_url']})\n"
                    f"> {dot} **Duration:** `{_fmt_duration(track['duration'])}`\n"
                    f"> {dot} **Requested by:** {user.mention}\n"
                    f"> {dot} **Position:** `#{len(self.queues[guild.id])}`"
                ),
                style="gold",
                user=user,
                footer_text="Cody • Music",
            )
        else:
            self.queues.setdefault(guild.id, []).append(track)
            self._play_next(guild)
            embed = CodyEmbed(
                title=f"{dot} Now Playing",
                description=(
                    f"> {dot} **Track:** [{track['title']}]({track['webpage_url']})\n"
                    f"> {dot} **Duration:** `{_fmt_duration(track['duration'])}`\n"
                    f"> {dot} **Requested by:** {user.mention}"
                ),
                style="gold",
                user=user,
                footer_text="Cody • Music",
            )

        if track.get("thumbnail"):
            embed.set_thumbnail(url=track["thumbnail"])
        return embed

    # ---------------- PLAY ---------------- #

    @commands.command(name="play", aliases=["p"], help="Play a song by name or URL.")
    @commands.guild_only()
    async def play_prefix(self, ctx: commands.Context, *, query: str):
        async with ctx.typing():
            embed = await self._handle_play(ctx.guild, ctx.author, query)
        await ctx.reply(embed=embed, mention_author=False)

    @app_commands.command(name="play", description="Play a song by name or URL")
    @app_commands.guild_only()
    async def play_slash(self, interaction: discord.Interaction, query: str):
        await interaction.response.defer()
        embed = await self._handle_play(interaction.guild, interaction.user, query)
        await interaction.followup.send(embed=embed)

    # ---------------- SKIP ---------------- #

    @commands.command(name="skip", aliases=["s"], help="Skip the current song.")
    @commands.guild_only()
    async def skip_prefix(self, ctx: commands.Context):
        vc = ctx.guild.voice_client
        if not vc or not vc.is_playing():
            return await ctx.reply(embed=CodyEmbed.warn("Nothing is playing right now.", ctx.author), mention_author=False)
        vc.stop()
        await ctx.reply(embed=CodyEmbed.success("Skipped the current track.", ctx.author), mention_author=False)

    @app_commands.command(name="skip", description="Skip the current song")
    @app_commands.guild_only()
    async def skip_slash(self, interaction: discord.Interaction):
        vc = interaction.guild.voice_client
        if not vc or not vc.is_playing():
            return await interaction.response.send_message(embed=CodyEmbed.warn("Nothing is playing right now.", interaction.user))
        vc.stop()
        await interaction.response.send_message(embed=CodyEmbed.success("Skipped the current track.", interaction.user))

    # ---------------- PAUSE / RESUME ---------------- #

    @commands.command(name="pause", help="Pause the current song.")
    @commands.guild_only()
    async def pause_prefix(self, ctx: commands.Context):
        vc = ctx.guild.voice_client
        if not vc or not vc.is_playing():
            return await ctx.reply(embed=CodyEmbed.warn("Nothing is playing right now.", ctx.author), mention_author=False)
        vc.pause()
        await ctx.reply(embed=CodyEmbed.success("Paused playback.", ctx.author), mention_author=False)

    @commands.command(name="resume", help="Resume the paused song.")
    @commands.guild_only()
    async def resume_prefix(self, ctx: commands.Context):
        vc = ctx.guild.voice_client
        if not vc or not vc.is_paused():
            return await ctx.reply(embed=CodyEmbed.warn("Playback is not paused.", ctx.author), mention_author=False)
        vc.resume()
        await ctx.reply(embed=CodyEmbed.success("Resumed playback.", ctx.author), mention_author=False)

    # ---------------- STOP / LEAVE ---------------- #

    @commands.command(name="stop", aliases=["leave", "dc"], help="Stop music and disconnect from voice.")
    @commands.guild_only()
    async def stop_prefix(self, ctx: commands.Context):
        vc = ctx.guild.voice_client
        self.queues.pop(ctx.guild.id, None)
        self.now_playing.pop(ctx.guild.id, None)
        if vc and vc.is_connected():
            await vc.disconnect()
            return await ctx.reply(embed=CodyEmbed.success("Stopped music and left voice.", ctx.author), mention_author=False)
        await ctx.reply(embed=CodyEmbed.warn("I'm not in a voice channel.", ctx.author), mention_author=False)

    @app_commands.command(name="stop", description="Stop music and disconnect from voice")
    @app_commands.guild_only()
    async def stop_slash(self, interaction: discord.Interaction):
        vc = interaction.guild.voice_client
        self.queues.pop(interaction.guild.id, None)
        self.now_playing.pop(interaction.guild.id, None)
        if vc and vc.is_connected():
            await vc.disconnect()
            return await interaction.response.send_message(embed=CodyEmbed.success("Stopped music and left voice.", interaction.user))
        await interaction.response.send_message(embed=CodyEmbed.warn("I'm not in a voice channel.", interaction.user))

    # ---------------- QUEUE ---------------- #

    @commands.command(name="queue", aliases=["q"], help="Show the current music queue.")
    @commands.guild_only()
    async def queue_prefix(self, ctx: commands.Context):
        dot = EMOJIS.get("mod_dot", "•")
        current = self.now_playing.get(ctx.guild.id)
        queue = self.queues.get(ctx.guild.id, [])

        if not current and not queue:
            return await ctx.reply(embed=CodyEmbed.warn("The queue is empty.", ctx.author), mention_author=False)

        lines = []
        if current:
            lines.append(f"**Now Playing:** [{current['title']}]({current['webpage_url']}) (`{_fmt_duration(current['duration'])}`)\n")
        for idx, track in enumerate(queue[:10], start=1):
            lines.append(f"> {dot} `{idx}.` [{track['title']}]({track['webpage_url']}) (`{_fmt_duration(track['duration'])}`)")
        if len(queue) > 10:
            lines.append(f"\n*...and {len(queue) - 10} more track(s).*")

        embed = CodyEmbed(
            title=f"{dot} Music Queue",
            description="\n".join(lines),
            style="gold",
            user=ctx.author,
            footer_text="Cody • Music",
        )
        await ctx.reply(embed=embed, mention_author=False)


async def setup(bot: commands.Bot):
    await bot.add_cog(MusicCog(bot))
