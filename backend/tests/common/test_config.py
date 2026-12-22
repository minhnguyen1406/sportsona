"""Tests for settings that are parsed rather than used verbatim."""

from app.core.config import Settings


def test_cors_origins_are_split_and_normalised():
    settings = Settings(CORS_ORIGINS="https://sportsona.com/, https://www.sportsona.com,")

    assert settings.cors_origins == ["https://sportsona.com", "https://www.sportsona.com"]


def test_database_url_escapes_the_password():
    settings = Settings(POSTGRES_PASSWORD="p@ss/word")

    assert ":p%40ss%2Fword@" in settings.DATABASE_URL
