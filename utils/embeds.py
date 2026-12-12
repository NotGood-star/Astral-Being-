from typing import Optional
import discord
from config import COLORS, EMOJIS, resolve_emojis


class CodyEmbed(discord.Embed):
    """Golden-themed Discord embed wrapper for Cody with automatic custom emoji resolution."""

    def __init__(
        self,
        title: Optional[str] = None,
        description: Optional[str] = None,
        style: str = "primary",
        color: Optional[int] = None,
        user: Optional[discord.abc.User] = None,
        footer_text: Optional[str] = None,
        timestamp: Optional[bool] = False,
        **kwargs,
    ):
        resolved_title = resolve_emojis(title) if title else None
        resolved_description = resolve_emojis(description) if description else None

        embed_color = (
            color
            if color is not None
            else COLORS.get(style, COLORS.get("primary", 0xF1C40F))
        )

        super().__init__(
            title=resolved_title,
            description=resolved_description,
            color=embed_color,
            **kwargs,
        )

        if user is not None:
            avatar_url = user.display_avatar.url if getattr(user, "display_avatar", None) else None
            self.set_author(name=str(user), icon_url=avatar_url)

        if footer_text:
            self.set_footer(text=resolve_emojis(footer_text))

        if timestamp:
            self.timestamp = discord.utils.utcnow()

    def add_field(self, name: str, value: str, inline: bool = True):
        return super().add_field(
            name=resolve_emojis(name),
            value=resolve_emojis(value),
            inline=inline,
        )

    @classmethod
    def primary(
        cls,
        description: str,
        title: Optional[str] = None,
        user: Optional[discord.abc.User] = None,
        footer_text: Optional[str] = None,
    ) -> "CodyEmbed":
        return cls(
            title=title,
            description=description,
            style="primary",
            user=user,
            footer_text=footer_text,
        )

    @classmethod
    def success(
        cls,
        description: str,
        user: Optional[discord.abc.User] = None,
        title: Optional[str] = None,
    ) -> "CodyEmbed":
        tick = EMOJIS.get("tick", "✅")
        resolved_title = title or f"{tick} Success"
        return cls(
            title=resolved_title,
            description=description,
            style="success",
            user=user,
        )

    @classmethod
    def warn(
        cls,
        description: str,
        user: Optional[discord.abc.User] = None,
        title: Optional[str] = None,
    ) -> "CodyEmbed":
        warn_emoji = EMOJIS.get("bullet", "⚠️")
        resolved_title = title or f"{warn_emoji} Notice"
        return cls(
            title=resolved_title,
            description=description,
            style="warn",
            user=user,
        )

    @classmethod
    def error(
        cls,
        description: str,
        user: Optional[discord.abc.User] = None,
        title: Optional[str] = None,
    ) -> "CodyEmbed":
        cross = EMOJIS.get("cross", "❌")
        resolved_title = title or f"{cross} Error"
        return cls(
            title=resolved_title,
            description=description,
            style="error",
            user=user,
        )

    @classmethod
    def premium(
        cls,
        description: str,
        user: Optional[discord.abc.User] = None,
        title: Optional[str] = None,
    ) -> "CodyEmbed":
        crown = EMOJIS.get("crown", "👑")
        resolved_title = title or f"{crown} Premium"
        return cls(
            title=resolved_title,
            description=description,
            style="premium",
            user=user,
                 )
        
