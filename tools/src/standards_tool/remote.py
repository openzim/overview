"""Read-only lookups on GitHub, PyPI and npm, cached for the duration of a run."""

from __future__ import annotations

import datetime
import json
import os
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from functools import cache
from typing import Any

from packaging.version import InvalidVersion, Version

USER_AGENT = "openzim-standards-tool"


def _github_token() -> str | None:
    token = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    if token:
        return token
    try:
        return subprocess.run(
            ["gh", "auth", "token"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except OSError, subprocess.CalledProcessError:
        return None


@cache
def _token() -> str | None:
    return _github_token()


def _get_json(url: str, *, github: bool = False) -> Any:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if github:
        headers["Accept"] = "application/vnd.github+json"
        if token := _token():
            headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())


@cache
def github(path: str) -> Any:
    """GET https://api.github.com/<path>, None on 404"""
    try:
        return _get_json(f"https://api.github.com/{path}", github=True)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def repo_info(repo: str) -> dict[str, Any]:
    return github(f"repos/openzim/{repo}") or {}


def latest_release(repo: str) -> dict[str, Any] | None:
    return github(f"repos/openzim/{repo}/releases/latest")


def open_issues_titles(repo: str) -> list[str]:
    issues: list[dict[str, Any]] = (
        github(f"repos/openzim/{repo}/issues?state=open&per_page=100") or []
    )
    return [i["title"] for i in issues if "pull_request" not in i]


@dataclass
class Release:
    version: Version
    date: datetime.date


def _parse_version(value: str) -> Version | None:
    try:
        return Version(value)
    except InvalidVersion:
        return None


@cache
def pypi_releases(package: str) -> list[Release]:
    """non-yanked, non-prerelease releases of a PyPI package, oldest first"""
    try:
        data = _get_json(f"https://pypi.org/pypi/{package}/json")
    except urllib.error.HTTPError:
        return []
    releases: list[Release] = []
    for value, files in data.get("releases", {}).items():
        version = _parse_version(value)
        live = [f for f in files if not f.get("yanked")]
        if not version or version.is_prerelease or not live:
            continue
        uploaded = min(f["upload_time"] for f in live)
        releases.append(Release(version, datetime.date.fromisoformat(uploaded[:10])))
    return sorted(releases, key=lambda r: r.version)


@cache
def npm_releases(package: str) -> list[Release]:
    """non-prerelease releases of an npm package, oldest first"""
    try:
        data = _get_json(
            f"https://registry.npmjs.org/{urllib.parse.quote(package, safe='@')}"
        )
    except urllib.error.HTTPError:
        return []
    releases: list[Release] = []
    for value, published in data.get("time", {}).items():
        version = _parse_version(value)
        if not version or version.is_prerelease:
            continue
        releases.append(Release(version, datetime.date.fromisoformat(published[:10])))
    return sorted(releases, key=lambda r: r.version)


def major(version: Version) -> tuple[int, int]:
    """semver "major" line: 0.x versions are majors on their own"""
    if version.major == 0:
        return (0, version.minor)
    return (version.major, 0)
