import pytest
from fastapi import HTTPException

from app.repository import parse_github_url


def test_parse_github_url_accepts_https_repository() -> None:
    assert parse_github_url("https://github.com/openai/openai-python") == ("openai", "openai-python")


@pytest.mark.parametrize("value", ["http://github.com/openai/openai-python", "https://example.com/openai/openai-python", "https://github.com/openai"])
def test_parse_github_url_rejects_invalid_urls(value: str) -> None:
    with pytest.raises(HTTPException):
        parse_github_url(value)
