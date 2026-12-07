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
