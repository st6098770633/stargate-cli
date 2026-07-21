"""Template rendering: walk a template directory and substitute placeholders."""

from pathlib import Path
from typing import Dict, Union

PLACEHOLDER_OPEN = "{{"
PLACEHOLDER_CLOSE = "}}"

# Path parts that should never be copied from a template into the generated
# service. Each is a directory or file name matched against any segment of a
# relative path.
#
# - .git: Git metadata; pack files are binary and crash UTF-8 decoding.
# - target: Maven build output; should be regenerated, not copied.
SKIP_PATH_PARTS = frozenset({".git", "target"})


def render_text(text: str, values: Dict[str, str]) -> str:
    """Substitute {{KEY}} placeholders in a string."""
    result = text
    for key, value in values.items():
        result = result.replace(f"{PLACEHOLDER_OPEN}{key}{PLACEHOLDER_CLOSE}", value)
    return result


def render_path(path: Path, values: Dict[str, str]) -> Path:
    """Substitute placeholders in path segments (e.g., {{PACKAGE_PATH}}/foo)."""
    new_parts = [render_text(part, values) for part in path.parts]
    return Path(*new_parts)


def should_skip(rel_path: Path) -> bool:
    """Return True if any segment of rel_path is in SKIP_PATH_PARTS.

    Matches any part (file or directory name), not just the leaf. A path like
    `sub/.git/HEAD` or `api/target/classes` is therefore skipped.
    """
    return any(part in SKIP_PATH_PARTS for part in rel_path.parts)


def _read_and_render(src_path: Path, values: Dict[str, str]) -> Union[str, bytes]:
    """Read file bytes; substitute placeholders only if UTF-8 decodable.

    Returns the rendered text for UTF-8 files, or the original bytes for
    binary files (so images, .pack files, .jar, etc. survive the copy intact).
    """
    raw = src_path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw
    return render_text(text, values)


def render_tree(src: Path, dst: Path, values: Dict[str, str]) -> None:
    """Render the entire template tree from src to dst.

    Substitutes placeholders in file contents AND in file/directory names.
    Skips any path containing `.git` or `target` as a segment. Binary files
    (non-UTF-8) are copied verbatim without placeholder substitution.

    Constraint: 1 repo = 1 api + 1 service. The template's `api/` and
    `service-default/` are rendered as-is; no module expansion.
    """
    for src_path in src.rglob("*"):
        rel = src_path.relative_to(src)

        if should_skip(rel):
            continue

        new_rel = render_path(rel, values)
        dst_path = dst / new_rel

        if src_path.is_dir():
            dst_path.mkdir(parents=True, exist_ok=True)
        else:
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            rendered = _read_and_render(src_path, values)
            if isinstance(rendered, bytes):
                dst_path.write_bytes(rendered)
            else:
                dst_path.write_text(rendered, encoding="utf-8")


def values_from_config(config) -> Dict[str, str]:
    """Build the placeholder→value mapping from a ScaffoldingConfig."""
    return {
        "APP_NAME": config.app_name,
        "APP_DESCRIPTION": config.description,
        "PACKAGE_NAME": config.package_name,
        "PACKAGE_PATH": config.package_path,
        "GROUP_ID": config.group_id,
        "JAVA_VERSION": config.java_version,
        "SPRING_BOOT_VERSION": config.spring_boot_version,
        "REPO_TYPE": config.repo_type,
        "MISSION_CONTROL_REPO": config.mission_control_repo,
    }
