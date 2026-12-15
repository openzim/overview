"""Local shallow clones of graded repositories, and file discovery helpers."""

from __future__ import annotations

import json
import re
import subprocess
import tomllib
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

import yaml

from standards_tool.model import Component

IGNORED_DIRS = {"node_modules", ".hatch", ".git", "dist", "build", ".venv"}


def clone(repo: str, cache_dir: Path, *, refresh: bool = True) -> Path:
    """Shallow clone (or update) openzim/<repo> default branch in cache_dir"""
    target = cache_dir / repo
    if not target.exists():
        cache_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "git",
                "clone",
                "--quiet",
                "--depth",
                "1",
                f"https://github.com/openzim/{repo}.git",
                str(target),
            ],
            check=True,
        )
    elif refresh:
        subprocess.run(
            ["git", "-C", str(target), "fetch", "--quiet", "--depth", "1", "origin"],
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(target), "reset", "--quiet", "--hard", "FETCH_HEAD"],
            check=True,
        )
    return target


def read_text(path: Path | None) -> str:
    if path is None or not path.is_file():
        return ""
    return path.read_text(errors="replace")


def find_first(base: Path, filename: str, max_depth: int = 2) -> Path | None:
    """first file named `filename` under base, shallowest first"""
    for depth in range(max_depth + 1):
        pattern = "/".join(["*"] * depth + [filename])
        candidates = sorted(
            p
            for p in base.glob(pattern)
            if not IGNORED_DIRS.intersection(p.relative_to(base).parts)
            and "test" not in p.relative_to(base).parts[:-1]
        )
        if candidates:
            return candidates[0]
    return None


@dataclass
class DockerImage:
    image: str  # e.g. python, node, ghcr.io/foo/bar
    tag: str  # e.g. 3.14-slim-trixie, may be empty
    stage_ref: bool  # FROM refers to a previous build stage


@dataclass
class Workflow:
    path: Path
    text: str
    data: dict[Any, Any]

    @property
    def triggers(self) -> set[str]:
        # PyYAML parses the `on` key as boolean True
        on: Any = self.data.get("on", self.data.get(True, {}))
        if isinstance(on, str):
            return {on}
        if isinstance(on, list):
            return {str(t) for t in on}  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
        if isinstance(on, dict):
            return {str(t) for t in on}  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
        return set()


class RepoFiles:
    """Files of a repository, shared by all its components"""

    def __init__(self, root: Path):
        self.root = root

    @cached_property
    def workflows(self) -> list[Workflow]:
        result: list[Workflow] = []
        wf_dir = self.root / ".github" / "workflows"
        for path in sorted([*wf_dir.glob("*.yml"), *wf_dir.glob("*.yaml")]):
            text = read_text(path)
            try:
                data = yaml.safe_load(text) or {}
            except yaml.YAMLError:
                data = {}
            result.append(Workflow(path=path, text=text, data=data))
        return result

    def file(self, name: str) -> Path | None:
        path = self.root / name
        return path if path.is_file() else None


class ComponentFiles:
    """Files of a component, discovered from its path and stacks"""

    def __init__(self, component: Component, repo_files: RepoFiles):
        self.component = component
        self.repo = repo_files
        self.base = (
            repo_files.root / component.path if component.path else repo_files.root
        )

    @cached_property
    def pyproject_path(self) -> Path | None:
        return find_first(self.base, "pyproject.toml")

    @cached_property
    def pyproject(self) -> dict[str, Any]:
        path = self.pyproject_path
        if not path:
            return {}
        try:
            return tomllib.loads(read_text(path))
        except tomllib.TOMLDecodeError:
            return {}

    @cached_property
    def python_root(self) -> Path:
        """folder of the Python project, even legacy ones"""
        if self.pyproject_path:
            return self.pyproject_path.parent
        for name in ("setup.py", "requirements.txt"):
            found = find_first(self.base, name)
            if found:
                return found.parent
        return self.base

    @cached_property
    def node_package_path(self) -> Path | None:
        path = self.base / "package.json"
        return path if path.is_file() else None

    @cached_property
    def frontend_package_path(self) -> Path | None:
        """package.json of a Vue.js UI (or any web UI) of the component"""
        for sub in ("", "zimui", "ui", "frontend", "frontend-ui"):
            path = self.base / sub / "package.json"
            if path.is_file():
                return path
        return find_first(self.base, "package.json")

    @staticmethod
    def load_json(path: Path | None) -> dict[str, Any]:
        if not path:
            return {}
        try:
            return json.loads(read_text(path))
        except json.JSONDecodeError:
            return {}

    @cached_property
    def dockerfile_path(self) -> Path | None:
        if self.component.dockerfile:
            return self.repo.file(self.component.dockerfile)
        path = self.base / "Dockerfile"
        if path.is_file():
            return path
        return self.repo.file("Dockerfile")

    @cached_property
    def docker_images(self) -> list[DockerImage]:
        stages: set[str] = set()
        images: list[DockerImage] = []
        for match in re.finditer(
            r"^FROM\s+(?:--platform=\S+\s+)?(\S+)(?:\s+as\s+(\S+))?",
            read_text(self.dockerfile_path),
            re.MULTILINE | re.IGNORECASE,
        ):
            ref, stage = match.group(1), match.group(2)
            image, _, tag = ref.partition(":")
            tag = tag.split("@")[0]
            images.append(
                DockerImage(image=image, tag=tag, stage_ref=ref.lower() in stages)
            )
            if stage:
                stages.add(stage.lower())
        return images
