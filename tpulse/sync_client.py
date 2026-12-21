"""Synchronous client for the Pulse API."""

from typing import Any, Dict, Optional, TypeVar
from urllib.parse import quote

import httpx

from tpulse import settings

Payload = Dict[str, Any]
_Client = TypeVar("_Client", bound="ClientBase")


def _path_segment(value: str) -> str:
    """Keep an identifier in a single URL path segment."""
    if value in ("", ".", ".."):
        raise ValueError("Expected a non-empty Pulse identifier other than '.' or '..'")
    return quote(value, safe="")


class ClientBase:
    """Manage a single connection pool for Pulse requests."""

    BASE_URL = settings.BASE_URL

    def __init__(
        self,
        base_url: Optional[str] = None,
        *,
        timeout: float = settings.TIMEOUT_SEC,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url or self.BASE_URL,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": settings.USER_AGENT,
            },
            params={"appName": "invest", "origin": "web", "platform": "web"},
            timeout=timeout,
            transport=transport,
        )

    def __enter__(self: _Client) -> _Client:
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()

    def close(self) -> None:
        """Close network connections."""
        self._client.close()

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Optional[Payload]:
        response = self._client.get(path, params=params)
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict) or data.get("status") != "Ok":
            return None
        payload = data.get("payload")
        return payload if isinstance(payload, dict) else None

    def _posts(self, path: str, cursor: Optional[int], params: Dict[str, Any]) -> Optional[Payload]:
        params.setdefault("limit", 30)
        # Pulse starts at the latest posts only when the cursor is omitted.
        if cursor is not None:
            params["cursor"] = cursor
        return self._get(path, params)


class PulseClient(ClientBase):
    """Access profiles and posts through one HTTP client."""

    def get_user_info(self, name: str) -> Optional[Payload]:
        """Get a profile by nickname."""
        return self._get(f"profile/nickname/{_path_segment(name)}")

    def get_posts_by_user_id(
        self, user_id: str, cursor: Optional[int] = None, **kwargs: Any
    ) -> Optional[Payload]:
        """Get a user's posts, optionally continuing from nextCursor."""
        return self._posts(f"profile/{_path_segment(user_id)}/post", cursor, kwargs)

    def get_posts_by_ticker(
        self, ticker: str, cursor: Optional[int] = None, **kwargs: Any
    ) -> Optional[Payload]:
        """Get posts for a ticker, optionally continuing from nextCursor."""
        return self._posts(f"post/instrument/{_path_segment(ticker)}", cursor, kwargs)


class UserClient(PulseClient):
    """Keep the original standalone profile client interface."""

    user_info = PulseClient.get_user_info
    user_posts = PulseClient.get_posts_by_user_id


class PostClient(PulseClient):
    """Keep the original standalone ticker client interface."""

    posts = PulseClient.get_posts_by_ticker
