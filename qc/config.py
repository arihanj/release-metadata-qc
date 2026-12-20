"""Settings read from .env (python-dotenv). Read at call time so tests can change them."""
import os

from dotenv import load_dotenv

load_dotenv()


def api_key() -> str:
    return os.getenv("ANTHROPIC_API_KEY", "")


def model() -> str:
    return os.getenv("ANTHROPIC_MODEL") or "claude-haiku-5-5"


def demo_mode() -> bool:
    """True unless DEMO_MODE is explicitly false: the quick start must never need a key."""
    return os.getenv("DEMO_MODE", "true").strip().lower() not in {"false", "0", "no", "off"}
