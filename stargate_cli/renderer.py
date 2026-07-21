"""Template rendering: walk a template directory and substitute placeholders."""

from pathlib import Path
from typing import Dict

# Placeholder syntax: {{KEY}}
PLACEHOLDER_OPEN = "{{"
PLACEHOLDER_CLOSE = "}}"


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


def render_tree(src: Path, dst: Path, values: Dict[str, str]):
    """Render the entire template tree from src to dst, substituting placeholders
    in file contents AND in file/directory names.

    Constraint: 1 repo = 1 api + 1 service. The template's `api/` and
    `service-default/` are rendered as-is; no module expansion.
    """
    for src_path in src.rglob("*"):
        # Compute relative path from src
        rel = src_path.relative_to(src)

        # Substitute placeholders in path (handles {{PACKAGE_PATH}} in dir/file names)
        new_rel = render_path(rel, values)
        dst_path = dst / new_rel

        if src_path.is_dir():
            dst_path.mkdir(parents=True, exist_ok=True)
        else:
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            content = src_path.read_text(encoding="utf-8")
            rendered = render_text(content, values)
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
    }
