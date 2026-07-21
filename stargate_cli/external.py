"""External tool wrappers: git, gh CLI."""

import shutil
import subprocess
from pathlib import Path
from typing import Optional

from rich.console import Console

console = Console()


def require_tool(name: str) -> str:
    """Verify a CLI tool is on PATH; return its path."""
    path = shutil.which(name)
    if not path:
        raise RuntimeError(
            f"`{name}` not found on PATH. Please install it and re-run."
        )
    return path


def run(cmd: list, cwd: Optional[Path] = None, check: bool = True) -> subprocess.CompletedProcess:
    """Run a subprocess and stream output."""
    console.print(f"[dim]$ {' '.join(str(c) for c in cmd)}[/dim]")
    return subprocess.run(cmd, cwd=cwd, check=check, capture_output=True, text=True)


def gh_repo_create(
    org: str,
    name: str,
    visibility: str,
    description: str,
    cwd: Path,
) -> None:
    """Create a GitHub repository in the given org and push the local source."""
    require_tool("gh")
    cmd = [
        "gh", "repo", "create", f"{org}/{name}",
        "--source", str(cwd),
        "--remote", "origin",
        "--push",
        f"--{visibility}",
        "--description", description,
    ]
    run(cmd)


def gh_authenticated_user() -> str:
    """Return the currently authenticated GitHub user (used as default org)."""
    require_tool("gh")
    result = run(["gh", "api", "user", "--jq", ".login"])
    return result.stdout.strip()


def git_init_and_commit(repo_dir: Path, commit_message: str) -> None:
    """Initialize a git repo, add all files, commit on main branch."""
    require_tool("git")
    run(["git", "init", "-b", "main"], cwd=repo_dir)
    run(["git", "add", "."], cwd=repo_dir)
    run(["git", "commit", "-m", commit_message], cwd=repo_dir)
