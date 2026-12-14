"""DISCORD_APP_SECRET: sent as X-Discord-App-Secret on every discord_app request, inert when unset."""
import pathlib
import re
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from util import channel_setups, fetch
from util.config import DISCORD_APP_SECRET_HEADER, Config

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_header_name():
    assert DISCORD_APP_SECRET_HEADER == "X-Discord-App-Secret"


def test_no_header_when_unset():
    with patch.object(Config, "DISCORD_APP_SECRET", None):
        assert Config.discord_backend_headers() == {}


def test_header_when_set():
    with patch.object(Config, "DISCORD_APP_SECRET", "s3cret"):
        assert Config.discord_backend_headers() == {"X-Discord-App-Secret": "s3cret"}


class _Resp:
    ok = True
    status = 200

    async def json(self, content_type=None):
        return {"ok": True}

    async def text(self):
        return ""


class _Ctx:
    async def __aenter__(self):
        return _Resp()

    async def __aexit__(self, *exc):
        return False


def _session():
    session = MagicMock()
    for method in ("get", "post", "request"):
        getattr(session, method).return_value = _Ctx()
    return session


@pytest.mark.asyncio
@pytest.mark.parametrize("secret,expected", [("s3cret", {"X-Discord-App-Secret": "s3cret"}), (None, {})])
async def test_internal_fetch_and_post_send_it(secret, expected):
    session = _session()
    with patch.object(Config, "DISCORD_APP_SECRET", secret):
        await fetch.internal_fetch("/threads/user/1/assigned", session=session)
        await fetch.internal_post("/threads/order/status", json={}, session=session)
    assert session.get.call_args.kwargs["headers"] == expected
    assert session.post.call_args.kwargs["headers"] == expected


@pytest.mark.asyncio
async def test_channel_setups_sends_it():
    session = _session()
    client = MagicMock()
    client.__aenter__ = AsyncMock(return_value=session)
    client.__aexit__ = AsyncMock(return_value=False)
    with patch.object(Config, "DISCORD_APP_SECRET", "s3cret"), patch.object(
        channel_setups.aiohttp, "ClientSession", return_value=client
    ):
        status, _ = await channel_setups.request("GET", "/1")
    assert status == 200
    assert session.request.call_args.kwargs["headers"] == {"X-Discord-App-Secret": "s3cret"}


def test_every_discord_app_request_passes_the_headers():
    """Each request built on DISCORD_BACKEND_URL also passes discord_backend_headers()."""
    missing = []
    for path in [ROOT / "main.py", *ROOT.glob("util/*.py"), *ROOT.glob("cogs/*.py")]:
        if path.name == "config.py":
            continue
        source = path.read_text()
        uses = len(re.findall(r"discord_backend_base\(\)\}|\{DISCORD_BACKEND_URL\}", source))
        sent = source.count("headers=Config.discord_backend_headers()")
        if uses > sent:
            missing.append(f"{path.relative_to(ROOT)}: {uses} requests, {sent} with the header")
    assert not missing, missing
