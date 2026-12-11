from datetime import datetime, timezone
import discord
from config import COLORS, EMOJIS


class CodyEmbed(discord.Embed):
    def __init__(
        self,
        style: str = "primary",
        title: str | None = None,
        description: str | None = None,
        user: discord.abc.User | None = None,
    ):
        super().__init__(
            title=title,
            description=description,
            color=COLORS.get(style, COLORS["primary"]),
            timestamp=datetime.now(timezone.utc),
        )
        if user:
            self.set_footer(
                text=f"Cody • {user.display_name}",
                icon_url=user.display_avatar.url,
            )
        else:
            self.set_footer(text="Cody")

    @classmethod
    def success(cls, text: str, user: discord.abc.User | None = None):
        return cls(
            style="success",
            title=f"{EMOJIS['tick']} Success",
            description=f"{EMOJIS['arrow_white']} {text}",
            user=user,
        )

    @classmethod
    def error(cls, text: str, user: discord.abc.User | None = None):
        return cls(
            style="error",
            title=f"{EMOJIS['cross']} Error",
            description=f"{EMOJIS['arrow_yellow']} {text}",
            user=user,
        )

    @classmethod
    def warn(cls, text: str, user: discord.abc.User | None = None):
        return cls(
            style="warn",
            title=f"{EMOJIS['announce']} Notice",
            description=f"{EMOJIS['arrow_yellow']} {text}",
            user=user,
        )

    @classmethod
    def premium(cls, title: str, text: str, user: discord.abc.User | None = None):
        return cls(
            style="premium",
            title=f"{EMOJIS['premium']} {title}",
            description=f"{EMOJIS['arrow_white']} {text}",
            user=user,
        )
      
