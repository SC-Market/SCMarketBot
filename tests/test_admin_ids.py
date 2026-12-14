"""ADMIN_DISCORD_IDS: who may run the admin commands (no hardcoded IDs)."""
import pytest

from util.config import parse_discord_ids


@pytest.mark.parametrize("raw", [None, "", "  ", ",", "abc"])
def test_unset_or_blank_means_no_admins(raw):
    assert parse_discord_ids(raw) == frozenset()


def test_parses_comma_separated_ids():
    assert parse_discord_ids("111111111111111111, 222222222222222222") == frozenset(
        {111111111111111111, 222222222222222222}
    )


def test_skips_entries_that_are_not_ids():
    assert parse_discord_ids("111111111111111111,not-an-id, ,-5") == frozenset({111111111111111111})


@pytest.mark.asyncio
async def test_only_configured_ids_pass_the_admin_check():
    """The removed "bot owner" branch compared users with the application ID."""
    from types import SimpleNamespace
    from unittest.mock import patch

    from cogs.admin import Admin
    from util.config import Config

    bot = SimpleNamespace(application_id=999)
    with patch.object(Config, "ADMIN_DISCORD_IDS", frozenset({111})):
        cog = Admin(bot)

    def interaction(user_id):
        return SimpleNamespace(user=SimpleNamespace(id=user_id, name="u"))

    assert await cog._check_permissions(interaction(111)) is True
    assert await cog._check_permissions(interaction(999)) is False
    assert await cog._check_permissions(interaction(222)) is False
