"""GitHub API client — fetches public profile, repos, and READMEs (no auth needed)."""

import base64
import httpx
from config import settings

HEADERS = {"Accept": "application/vnd.github.v3+json"}


async def get_user_profile(username: str) -> dict:
    """Fetch public profile metadata for a user."""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.get(f"{settings.GITHUB_API_BASE}/users/{username}", headers=HEADERS)
            r.raise_for_status()
            return r.json()
    except Exception:
        return {}


async def get_user_repos(username: str) -> list[dict]:
    """Fetch all public repos (up to 100, sorted by most recent)."""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.get(
                f"{settings.GITHUB_API_BASE}/users/{username}/repos",
                headers=HEADERS,
                params={"per_page": 100, "type": "owner", "sort": "updated"},
            )
            r.raise_for_status()
            return r.json()
    except Exception:
        return []


async def get_readme(repo_full_name: str) -> str | None:
    """Fetch and base64-decode a repo's README. Returns None if missing (404)."""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.get(f"{settings.GITHUB_API_BASE}/repos/{repo_full_name}/readme", headers=HEADERS)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            data = r.json()
            if data.get("encoding") == "base64" and data.get("content"):
                return base64.b64decode(data["content"]).decode("utf-8", errors="ignore")
            return data.get("content", "")
    except Exception:
        return None
