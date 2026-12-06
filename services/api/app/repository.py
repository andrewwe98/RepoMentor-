from urllib.parse import urlparse

from fastapi import HTTPException, status


def parse_github_url(value: str) -> tuple[str, str]:
    parsed = urlparse(value)
    if parsed.scheme != "https" or parsed.netloc.lower() not in {"github.com", "www.github.com"}:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Use an HTTPS GitHub repository URL")
    pieces = [part for part in parsed.path.split("/") if part]
    if len(pieces) != 2:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Repository URL must be https://github.com/owner/repository")
    owner, name = pieces
    if name.endswith(".git"):
        name = name[:-4]
    if not owner or not name:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Repository URL is invalid")
    return owner, name
