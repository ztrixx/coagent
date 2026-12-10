"""Public GitHub operations for the Code Mode pilot, callable from Python in Bash."""
import re

from . import transport

BASE = "https://api.github.com"


def repo_path(repository: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("Expected owner/repository.")
    return f"/repos/{repository}"


def get(path: str):
    response = transport.request(BASE + path, headers={"Accept": "application/vnd.github+json",
                                                       "User-Agent": "coagent-code-mode"})
    if response.status_code != 200:
        response.close()
        raise ValueError(f"GitHub HTTP {response.status_code}")
    return response.json()


def repository(repository: str) -> dict:
    item = get(repo_path(repository))
    return {key: item[key] for key in ("full_name", "default_branch", "html_url")}


def open_issues(repository: str, limit: int = 5) -> list[dict]:
    if not 1 <= limit <= 20:
        raise ValueError("Limit must be between 1 and 20.")
    items = get(repo_path(repository) + f"/issues?state=open&per_page={limit}")
    return [{key: item[key] for key in ("number", "title", "html_url")} for item in items if "pull_request" not in item]
