 import asyncio
import traceback
import discord
from discord.ext import commands
from aiohttp import web

from config import EMOJIS, PORT, TOKEN
from utils.embeds import CodyEmbed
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
            "cogs.fun",
            "cogs.moderation",
            "cogs.music",
        ):
            await self.load_extension(ext)
            print(f"[Cogs] Loaded {ext}")

        synced_cmds = await self.tree.sync()
        print(f"[Slash] Synced {len(synced_cmds)} slash command(s).")

    async def on_ready(self):
        print(f"[Ready] Logged in as {self.user} ({self.user.id})")

    async def on_command_error(self, ctx: commands.Context, error: commands.CommandError):
        if isinstance(error, commands.CommandNotFound):
            return

        if isinstance(error, commands.MissingRequiredArgument):
            cmd = ctx.command
            prefix = ctx.clean_prefix or "."

            sig_parts = []
            for name, param in cmd.clean_params.items():
                if param.default is param.empty:
                    sig_parts.append(f"<{name}>")
                else:
                    sig_parts.append(
                        f"[{name}={param.default}]" if param.default is not None else f"[{name}]"
                    )
            signature = " ".join(sig_parts)

            aliases = ", ".join(f"`{a}`" for a in cmd.aliases) if cmd.aliases else "None"
            desc_text = cmd.help or cmd.short_doc or "Execute this command."

            usage_desc = (
                "```yml\n"
                "<..> <required> | [..] [optional]\n"
                "```\n"
                f"> **`{prefix}{cmd.qualified_name} {signature}`**\n\n"
                f"{EMOJIS.get('arrow_white', '»')} **Aliases :** {aliases}\n"
                f"{EMOJIS.get('arrow_white', '»')} {desc_text}"
            )

            embed = CodyEmbed(
                title=f"{EMOJIS.get('mod_dot', '•')} Invalid Usage",
                description=usage_desc,
                style="gold",
                user=ctx.author,
                footer_text="Cody • Command Syntax",
            )
            return await ctx.reply(embed=embed, mention_author=False)

        if isinstance(error, commands.MissingPermissions):
            perms = ", ".join(f"`{p.replace('_', ' ').title()}`" for p in error.missing_permissions)
            return await ctx.reply(
                embed=CodyEmbed.error(f"You need {perms} permission(s) to use this command.", ctx.author),
                mention_author=False,
            )

        if isinstance(error, commands.MemberNotFound):
            return await ctx.reply(
                embed=CodyEmbed.error(f"Could not find member **`{error.argument}`**.", ctx.author),
                mention_author=False,
            )

        if isinstance(error, commands.BadArgument):
            return await ctx.reply(
                embed=CodyEmbed.error(f"Invalid argument: {error}", ctx.author),
                mention_author=False,
            )

        print(f"[CMD ERROR] {ctx.command}: {type(error).__name__}: {error}")
        await ctx.reply(
            embed=CodyEmbed.error(f"`{type(error).__name__}`: {error}", ctx.author),
            mention_author=False,
        )


async def main():
    if not TOKEN:
        raise RuntimeError("DISCORD_TOKEN environment variable is not set on Render.")

    await start_health_server()
    bot = CodyBot()
    async with bot:
        await bot.start(TOKEN)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception:
        traceback.print_exc()
        raise
         
