"""Tests for settings that are parsed rather than used verbatim."""

from app.core.config import Settings


def test_cors_origins_are_split_and_normalised():
    settings = Settings(CORS_ORIGINS="https://sportsona.com/, https://www.sportsona.com,")

    assert settings.cors_origins == ["https://sportsona.com", "https://www.sportsona.com"]
