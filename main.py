import asyncio
import time
from aiohttp import web
import aiosqlite
import discord
from discord import app_commands
from discord.ext import commands
from config import TOKEN, CLIENT_ID, OWNER_IDS, DEFAULT_PREFIX, PORT, EMOJIS, TIERS
from utils.embeds import CodyEmbed


COGS_TO_LOAD = (
    "cogs.welcome_goodbye",
    "cogs.autorole",
    "cogs.embeds_builder",
)


async def get_dynamic_prefix(bot: "CodyBot", message: discord.Message):
    if not message.guild:
        return DEFAULT_PREFIX

    guild_prefix = bot.prefixes.get(message.guild.id, DEFAULT_PREFIX)
    prefixes = [guild_prefix]

    if bot.has_no_prefix(message.author.id):
        prefixes.append("")

    return commands.when_mentioned_or(*prefixes)(bot, message)


class CodyBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        super().__init__(
            command_prefix=get_dynamic_prefix,
            intents=intents,
            help_command=None,
            owner_ids=OWNER_IDS,
            application_id=int(CLIENT_ID) if CLIENT_ID.isdigit() else None,
        )
        self.db_path = "cody.db"
        self.prefixes: dict[int, str] = {}
        self.user_tiers: dict[int, tuple[int, int | None]] = {}
        self.noprefix_users: set[int] = set()
        self.web_runner: web.AppRunner | None = None

    async def init_tables(self):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS guilds (
                    guild_id INTEGER PRIMARY KEY,
                    prefix TEXT NOT NULL
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    tier INTEGER NOT NULL DEFAULT 0,
                    expires_at INTEGER,
                    no_prefix INTEGER NOT NULL DEFAULT 0
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS guild_settings (
                    guild_id INTEGER PRIMARY KEY,
                    welcome_channel INTEGER,
                    welcome_msg TEXT,
                    welcome_enabled INTEGER NOT NULL DEFAULT 0,
                    goodbye_channel INTEGER,
                    goodbye_msg TEXT,
                    goodbye_enabled INTEGER NOT NULL DEFAULT 0,
                    autorole_ids TEXT NOT NULL DEFAULT ''
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS saved_embeds (
                    guild_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    title TEXT,
                    description TEXT,
                    PRIMARY KEY (guild_id, name)
                )
            """)
            await db.commit()

            async with db.execute("SELECT guild_id, prefix FROM guilds") as cur:
                async for gid, prefix in cur:
                    self.prefixes[int(gid)] = prefix

            async with db.execute("SELECT user_id, tier, expires_at, no_prefix FROM users") as cur:
                async for uid, tier, exp, np in cur:
                    uid_int = int(uid)
                    self.user_tiers[uid_int] = (int(tier), exp)
                    if np:
                        self.noprefix_users.add(uid_int)

    def get_guild_prefix(self, guild_id: int | None) -> str:
        if not guild_id:
            return DEFAULT_PREFIX
        return self.prefixes.get(guild_id, DEFAULT_PREFIX)

    async def set_guild_prefix(self, guild_id: int, prefix: str):
        self.prefixes[guild_id] = prefix
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO guilds (guild_id, prefix) VALUES (?, ?) "
                "ON CONFLICT(guild_id) DO UPDATE SET prefix = excluded.prefix",
                (guild_id, prefix),
            )
            await db.commit()

    def get_user_tier(self, user_id: int) -> int:
        tier, expires_at = self.user_tiers.get(user_id, (0, None))
        if expires_at is not None and time.time() > expires_at:
            return 0
        return tier

    def has_no_prefix(self, user_id: int) -> bool:
        return user_id in self.noprefix_users or self.get_user_tier(user_id) >= 2

    async def set_user_premium(
        self,
        user_id: int,
        tier: int,
        days: int | None = None,
        no_prefix: bool | None = None,
    ):
        expires_at = int(time.time() + days * 86400) if days else None
        np_enabled = no_prefix if no_prefix is not None else (tier >= 2)

        self.user_tiers[user_id] = (tier, expires_at)
        if np_enabled:
            self.noprefix_users.add(user_id)
        else:
            self.noprefix_users.discard(user_id)

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO users (user_id, tier, expires_at, no_prefix)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    tier = excluded.tier,
                    expires_at = excluded.expires_at,
                    no_prefix = excluded.no_prefix
                """,
                (user_id, tier, expires_at, 1 if np_enabled else 0),
            )
            await db.commit()

    async def start_health_server(self):
        app = web.Application()

        async def health(_request: web.Request) -> web.Response:
            return web.Response(text="Cody is online", status=200)

        app.router.add_get("/", health)
        app.router.add_get("/health", health)

        self.web_runner = web.AppRunner(app)
        await self.web_runner.setup()
        site = web.TCPSite(self.web_runner, "0.0.0.0", PORT)
        await site.start()

    async def setup_hook(self):
        await self.init_tables()
        await self.start_health_server()
        for cog in COGS_TO_LOAD:
            try:
                await self.load_extension(cog)
                print(f"Loaded cog: {cog}")
            except Exception as exc:
                print(f"Failed to load {cog}: {exc}")
        try:
            await self.tree.sync()
            print("Synced application slash commands.")
        except Exception as exc:
            print(f"Failed to sync slash commands: {exc}")

    async def close(self):
        if self.web_runner:
            await self.web_runner.cleanup()
        await super().close()

    async def on_ready(self):
        print(f"Cody online as {self.user} (ID: {self.user.id}) on PORT {PORT}")

    async def on_command_error(self, ctx: commands.Context, error: commands.CommandError):
        if isinstance(error, commands.CommandNotFound):
            return
        if isinstance(error, commands.CheckFailure):
            await ctx.send(embed=CodyEmbed.error(str(error), ctx.author))
            return
        if isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(
                embed=CodyEmbed.error(f"Missing required argument: `{error.param.name}`", ctx.author)
            )
            return
        if isinstance(error, commands.MissingPermissions):
            await ctx.send(
                embed=CodyEmbed.error("You don't have permission to use this command.", ctx.author)
            )
            return
        raise error


bot = CodyBot()


@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    msg = str(error)
    if isinstance(error, app_commands.MissingPermissions):
        msg = "You need **Manage Messages** permission to use this command."
    if interaction.response.is_done():
        await interaction.followup.send(embed=CodyEmbed.error(msg, interaction.user), ephemeral=True)
    else:
        await interaction.response.send_message(embed=CodyEmbed.error(msg, interaction.user), ephemeral=True)


@bot.tree.command(name="purge", description="Delete a number of recent messages in this channel")
@app_commands.describe(amount="Number of messages to delete (1 to 100)")
@app_commands.checks.has_permissions(manage_messages=True)
async def purge_slash(interaction: discord.Interaction, amount: app_commands.Range[int, 1, 100]):
    if not isinstance(interaction.channel, discord.TextChannel):
        return await interaction.response.send_message(
            embed=CodyEmbed.error("Run this inside a server text channel.", interaction.user),
            ephemeral=True,
        )

    await interaction.response.defer(ephemeral=True)
    deleted = await interaction.channel.purge(limit=amount)
    await interaction.followup.send(
        embed=CodyEmbed.success(f"Purged **{len(deleted)}** messages.", interaction.user),
        ephemeral=True,
    )


@bot.command(name="ping")
async def ping_cmd(ctx: commands.Context):
    ms = round(bot.latency * 1000)
    embed = CodyEmbed(
        title=f"{EMOJIS['announce']} Cody Latency",
        description=f"{EMOJIS['arrow_white']} Gateway Ping: **{ms}ms**",
        user=ctx.author,
    )
    await ctx.send(embed=embed)


@bot.command(name="prefix")
@commands.has_permissions(manage_guild=True)
async def prefix_cmd(ctx: commands.Context, new_prefix: str):
    tier = bot.get_user_tier(ctx.author.id)
    max_len = TIERS[tier]["max_prefix_len"]
    if len(new_prefix) > max_len:
        return await ctx.send(
            embed=CodyEmbed.error(f"Your tier allows up to **{max_len}** characters.", ctx.author)
        )
    await bot.set_guild_prefix(ctx.guild.id, new_prefix)
    await ctx.send(embed=CodyEmbed.success(f"Server prefix set to `{new_prefix}`", ctx.author))


@bot.command(name="settier")
@commands.is_owner()
async def settier_cmd(ctx: commands.Context, user: discord.User, tier: int, days: int | None = None):
    if tier not in TIERS:
        return await ctx.send(embed=CodyEmbed.error("Valid tiers: `0`, `1`, `2`.", ctx.author))
    await bot.set_user_premium(user.id, tier, days)
    dur = f"for **{days} days**" if days else "**permanently**"
    await ctx.send(embed=CodyEmbed.success(f"Set **{user}** to **{TIERS[tier]['name']}** {dur}.", ctx.author))


@bot.command(name="noprefix", aliases=["np"])
@commands.is_owner()
async def noprefix_cmd(ctx: commands.Context, user: discord.User, state: bool):
    tier = bot.get_user_tier(user.id)
    await bot.set_user_premium(user.id, tier, no_prefix=state)
    await ctx.send(
        embed=CodyEmbed.success(f"No-Prefix **{'enabled' if state else 'disabled'}** for **{user}**.", ctx.author)
    )


async def main():
    if not TOKEN:
        raise RuntimeError("DISCORD_TOKEN is missing in environment variables.")
    async with bot:
        await bot.start(TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
            
