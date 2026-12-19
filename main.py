import asyncio
import discord
from discord.ext import commands
from aiohttp import web

from config import EMOJIS, PORT, TOKEN
from utils.emojis import sync_app_emojis
from utils.prefix import get_bot_prefixes


async def start_health_server() -> None:
    """Keep-alive HTTP server so Render marks the service as live."""
    async def handle_root(_request: web.Request) -> web.Response:
        return web.Response(text="Cody bot is running.")

    app = web.Application()
    app.router.add_get("/", handle_root)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    print(f"[Web] Listening on port {PORT}")


class CodyBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(
            command_prefix=get_bot_prefixes,
            intents=intents,
            help_command=None,
        )

    async def setup_hook(self):
        synced_emojis = await sync_app_emojis(self, EMOJIS)
        print(f"[Emojis] Synced {synced_emojis} application emojis.")

            for ext in (
            "cogs.help",
            "cogs.owner",
            "cogs.serverinfo",
            "cogs.invites",
            "cogs.messages",
            "cogs.userinfo",
        ):
            await self.load_extension(ext)
            print(f"[Cogs] Loaded {ext}")

        await self.load_extension("cogs.owner")
        print("[Cogs] Loaded cogs.owner")
        
        synced_cmds = await self.tree.sync()
        print(f"[Slash] Synced {len(synced_cmds)} slash command(s).")

    async def on_ready(self):
        print(f"[Ready] Logged in as {self.user} ({self.user.id})")


async def main():
    if not TOKEN:
        raise RuntimeError("DISCORD_TOKEN environment variable is not set on Render.")

    await start_health_server()
    bot = CodyBot()
    async with bot:
        await bot.start(TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
