import os
from typing import Dict, Any, Optional


def _normalize_discord_backend_url(raw: Optional[str]) -> Optional[str]:
    """Normalize internal discord_app base URL, or None if unset/blank (invalid until env is provided)."""
    if raw is None or not str(raw).strip():
        return None
    url = str(raw).strip().rstrip("/")
    if url.endswith("/api"):
        url = url[: -len("/api")].rstrip("/")
    return url or None


def parse_discord_ids(raw: Optional[str]) -> frozenset:
    """Comma-separated Discord user IDs to a set of ints; blanks and non-numbers are skipped."""
    return frozenset(int(part.strip()) for part in (raw or "").split(",") if part.strip().isdigit())


DISCORD_APP_SECRET_HEADER = "X-Discord-App-Secret"


class Config:
    """Configuration class for the SCMarket bot"""

    # Discord settings
    DISCORD_API_KEY = os.environ.get("DISCORD_API_KEY")
    # Internal discord_app base URL (server.ts) — serves /channel-setups, /threads
    # and /claim.
    #
    # PINNED to localhost:8081 (was env-driven). The deployed bot's
    # DISCORD_BACKEND_URL pointed at the wrong server (the main API on :8080),
    # so every discord_app-only route returned 404 ("Cannot POST ..."). In
    # Lightsail the bot and backend share one container service and discord_app
    # listens on 8081 (sc-market-cdk lib/lightsail-stack.ts DISCORD_APP_PORT),
    # so it's reachable at localhost:8081. Pinning here fixes it without a live
    # env change (which we can't make from CI). Local docker-compose is unused,
    # so hardcoding localhost is safe.
    # TODO: revert to _normalize_discord_backend_url(os.environ.get(...)) once the
    # deployment's DISCORD_BACKEND_URL env is corrected to http://localhost:8081.
    DISCORD_BACKEND_URL: str = "http://localhost:8081"

    # Shared secret for discord_app (sent as X-Discord-App-Secret on every
    # request to DISCORD_BACKEND_URL). Optional: unset sends no header, so this
    # stays inert until the backend and the bot are both configured with it.
    DISCORD_APP_SECRET = (os.environ.get("DISCORD_APP_SECRET") or "").strip() or None

    # Error reporting (optional)
    BUGSNAG_API_KEY = (os.environ.get("BUGSNAG_API_KEY") or "").strip() or None

    # Discord user IDs allowed to run the admin commands (comma-separated).
    # Unset or empty means nobody is an admin (fail closed).
    ADMIN_DISCORD_IDS = parse_discord_ids(os.environ.get("ADMIN_DISCORD_IDS"))
    
    # AWS SQS settings
    AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY")
    AWS_DEFAULT_REGION = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")
    
    # SQS Queue URLs (from deployed CDK stack)
    DISCORD_QUEUE_URL = os.environ.get('DISCORD_QUEUE_URL', 'https://sqs.us-east-2.amazonaws.com/272095582125/DiscordQueuesStack-discord-queue')
    BACKEND_QUEUE_URL = os.environ.get('BACKEND_QUEUE_URL', 'https://sqs.us-east-2.amazonaws.com/272095582125/DiscordQueuesStack-backend-queue')
    
    # SQS Consumer settings
    SQS_CONSUMER_SETTINGS = {
        'max_messages': int(os.environ.get('SQS_MAX_MESSAGES', '10')),
        'wait_time': int(os.environ.get('SQS_WAIT_TIME', '20')),
        'retry_delay': int(os.environ.get('SQS_RETRY_DELAY', '5'))
    }
    
    # Feature flags
    ENABLE_SQS = os.environ.get('ENABLE_SQS', 'true').lower() == 'true'
    
    @classmethod
    def validate(cls) -> Dict[str, Any]:
        """Validate configuration and return any issues"""
        issues = {}
        
        if not cls.DISCORD_API_KEY:
            issues['DISCORD_API_KEY'] = 'Discord API key is required'

        if not cls.DISCORD_BACKEND_URL:
            issues['DISCORD_BACKEND_URL'] = (
                'DISCORD_BACKEND_URL is required (discord_app base URL, e.g. http://localhost:8081)'
            )

        if cls.ENABLE_SQS:
            if not cls.AWS_ACCESS_KEY_ID or not cls.AWS_SECRET_ACCESS_KEY:
                issues['AWS_CREDENTIALS'] = 'AWS credentials are required when SQS is enabled'

        return issues

    @classmethod
    def discord_backend_headers(cls) -> Dict[str, str]:
        """Headers for every request to DISCORD_BACKEND_URL (the shared secret, when set)."""
        if not cls.DISCORD_APP_SECRET:
            return {}
        return {DISCORD_APP_SECRET_HEADER: cls.DISCORD_APP_SECRET}

    @classmethod
    def discord_backend_base(cls) -> str:
        """Resolved internal backend base URL; raises if unset (after validate(), always defined)."""
        if not cls.DISCORD_BACKEND_URL:
            raise RuntimeError("DISCORD_BACKEND_URL is not set")
        return cls.DISCORD_BACKEND_URL
