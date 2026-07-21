"""Unit tests for stargate_cli.renderer.

Covers the three B8 fixes from spec issue #1:
  1. render_tree skips `.git` and `target` segments at any depth.
  2. Binary files (non-UTF-8) are copied verbatim, no UnicodeDecodeError.
  3. {{KEY}} substitution works in both file content and path segments.

Plus a smoke test that values_from_config exposes MISSION_CONTROL_REPO so
the template can render the new caller URL (A9).
"""
from pathlib import Path

from stargate_cli.config import ScaffoldingConfig
from stargate_cli.renderer import (
    render_path,
    render_text,
    render_tree,
    should_skip,
    values_from_config,
)


# --- helpers -----------------------------------------------------------------


def _write(p: Path, content) -> None:
    """Write text (str) or bytes to p, creating parent dirs as needed."""
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        p.write_bytes(content)
    else:
        p.write_text(content, encoding="utf-8")


# --- pure-function tests -----------------------------------------------------


def test_render_text_substitutes_placeholders():
    out = render_text("Hello {{NAME}}, v{{VERSION}}", {"NAME": "world", "VERSION": "1.0"})
    assert out == "Hello world, v1.0"


def test_render_text_is_noop_for_missing_keys():
    # Missing keys stay as {{KEY}} — they will be visible in the output
    # and surface as a render bug to the operator, which is intentional.
    out = render_text("x={{MISSING}}", {})
    assert out == "x={{MISSING}}"


def test_render_path_substitutes_path_segments():
    p = Path("{{PACKAGE_PATH}}/foo")
    out = render_path(p, {"PACKAGE_PATH": "com/example/myapp"})
    assert out == Path("com/example/myapp/foo")


def test_should_skip_matches_any_segment():
    # Any segment equal to .git or target triggers skip.
    assert should_skip(Path(".git"))
    assert should_skip(Path("foo/.git/config"))
    assert should_skip(Path("target"))
    assert should_skip(Path("api/target/classes/App.class"))
    assert not should_skip(Path("src/main/java"))
    # .gitignore is a FILE named .gitignore, not a .git directory — must NOT skip.
    assert not should_skip(Path(".gitignore"))
    # target_file.txt contains "target" as substring but is its own segment — not skipped.
    assert not should_skip(Path("target_file.txt"))


# --- render_tree: skip .git / target ----------------------------------------


def test_render_tree_skips_git_and_target_at_any_depth(tmp_path):
    """B8: render_tree must not crash on .git binary pack files, and must not
    copy committed target/ build artifacts into the generated service."""
    src = tmp_path / "src"
    _write(src / "README.md", "Hello {{APP_NAME}}")

    # .git with invalid-UTF-8 binary pack (crashes read_text)
    _write(src / ".git" / "pack", b"\x00\x80\xff\xfe not utf-8")

    # target/ with a fake jar
    _write(src / "target" / "output.jar", b"\xca\xfe\xba\xbe jar bytes")

    # nested .git (e.g., a submodule)
    _write(src / "sub" / ".git" / "HEAD", "ref: refs/heads/main\n")

    # legitimate nested .gitignore (file, must survive)
    _write(src / "sub" / ".gitignore", "*.iml\n")

    dst = tmp_path / "dst"
    render_tree(src=src, dst=dst, values={"APP_NAME": "demo-svc"})

    # Placeholder rendered in normal file
    assert (dst / "README.md").read_text() == "Hello demo-svc"
    # .git / target never copied, at any depth
    assert not (dst / ".git").exists()
    assert not (dst / "target").exists()
    assert not (dst / "sub" / ".git").exists()
    # .gitignore file preserved (segment is not .git)
    assert (dst / "sub" / ".gitignore").read_text() == "*.iml\n"


# --- render_tree: binary files -----------------------------------------------


def test_render_tree_copies_binary_files_verbatim(tmp_path):
    """B8: non-UTF-8 files (images, .pack, .jar, etc.) must round-trip exactly."""
    src = tmp_path / "src"
    png_header = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    # A byte sequence with bytes >= 0x80 that is NOT valid UTF-8
    bad_utf8 = b"header\xff\xfe\xfd rest"
    _write(src / "logo.png", png_header)
    _write(src / "pack.bin", bad_utf8)
    _write(src / "notes.txt", "text {{X}} still renders")

    dst = tmp_path / "dst"
    render_tree(src=src, dst=dst, values={"X": "ok"})

    assert (dst / "logo.png").read_bytes() == png_header
    assert (dst / "pack.bin").read_bytes() == bad_utf8
    assert (dst / "notes.txt").read_text(encoding="utf-8") == "text ok still renders"


# --- render_tree: placeholder in path and content ----------------------------


def test_render_tree_substitutes_in_path_and_content(tmp_path):
    src = tmp_path / "src"
    _write(src / "{{APP_NAME}}.txt", "App: {{APP_NAME}}, pkg: {{PACKAGE_PATH}}")
    _write(src / "{{APP_NAME}}" / "config.yml", "name: {{APP_NAME}}")

    dst = tmp_path / "dst"
    render_tree(
        src=src,
        dst=dst,
        values={"APP_NAME": "demo-svc", "PACKAGE_PATH": "com/example/myapp"},
    )

    assert (dst / "demo-svc.txt").read_text() == "App: demo-svc, pkg: com/example/myapp"
    assert (dst / "demo-svc" / "config.yml").read_text() == "name: demo-svc"


# --- values_from_config: A9 --------------------------------------------------


def test_values_from_config_exposes_mission_control_repo_default():
    cfg = ScaffoldingConfig(app_name="x", github_org="myorg")
    cfg.derive()
    values = values_from_config(cfg)
    assert values["MISSION_CONTROL_REPO"] == "myorg/stargate-mission-control"


def test_values_from_config_respects_explicit_mission_control_repo():
    cfg = ScaffoldingConfig(
        app_name="x",
        github_org="myorg",
        mission_control_repo="custom-org/sg-mc",
    )
    cfg.derive()
    assert values_from_config(cfg)["MISSION_CONTROL_REPO"] == "custom-org/sg-mc"
