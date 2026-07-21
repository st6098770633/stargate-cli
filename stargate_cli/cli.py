"""Click-based CLI entry point for `sg`."""

import sys
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt

from stargate_cli import __version__
from stargate_cli.config import ScaffoldingConfig
from stargate_cli.external import (
    gh_authenticated_user,
    gh_repo_create,
    git_init_and_commit,
)
from stargate_cli.renderer import render_tree, values_from_config

console = Console()

# Default template locations, resolved at runtime.
# In dev, templates live in sibling directories of this CLI repo.
# In production, templates will be vendored as a package resource.
DEFAULT_TEMPLATES = {
    "java": Path(__file__).resolve().parent.parent.parent / "stargate-java-template",
}


def resolve_template_root(language: str) -> Path:
    """Resolve the template directory for the given language."""
    if language not in DEFAULT_TEMPLATES:
        raise click.ClickException(
            f"Unsupported language: {language}. "
            f"Available: {', '.join(DEFAULT_TEMPLATES.keys())}"
        )
    path = DEFAULT_TEMPLATES[language]
    if not path.exists():
        raise click.ClickException(
            f"Template directory not found: {path}\n"
            f"Make sure the {language} template repo is checked out alongside this CLI."
        )
    return path


def detect_github_org() -> str:
    """Auto-detect the GitHub org from `gh auth status`."""
    try:
        return gh_authenticated_user()
    except Exception as exc:
        console.print(f"[yellow]Could not auto-detect GitHub org: {exc}[/yellow]")
        return Prompt.ask("GitHub org (where the new repo will live)")


def collect_inputs_interactively(config: ScaffoldingConfig) -> None:
    """Fill in missing config values via interactive prompts."""
    if not config.app_name:
        config.app_name = Prompt.ask("[bold]App name[/bold] (e.g. my-service)")
    if not config.package_name:
        config.package_name = Prompt.ask(
            "[bold]Java package[/bold]",
            default=f"com.stargate.{config.app_name.replace('-', '').lower()}",
        )
    if not config.github_org:
        config.github_org = detect_github_org()


@click.group()
@click.version_option(__version__, prog_name="sg")
def cli():
    """StarGate scaffolding CLI."""


@cli.command()
@click.argument("app_name", required=False)
@click.option(
    "--package-name",
    default=None,
    help="Java package name (e.g. com.example.myapp). Default: com.stargate.<app>",
)
@click.option("--group-id", default=None, help="Maven groupId. Default: same as --package-name.")
@click.option("--description", default=None, help="App description.")
@click.option("--java-version", default="21", help="Java version. Default: 21.")
@click.option("--spring-boot-version", default="3.2.4", help="Spring Boot version. Default: 3.2.4.")
@click.option(
    "--repo-type",
    type=click.Choice(["aliyun", "aws", "nexus"]),
    default="aliyun",
    help="Artifact repository type. Default: aliyun.",
)
@click.option("--github-org", default=None, help="GitHub org. Auto-detected from `gh auth` if omitted.")
@click.option(
    "--mission-control",
    default=None,
    help="Mission control repo as owner/name. Default: <github-org>/stargate-mission-control.",
)
@click.option(
    "--visibility",
    type=click.Choice(["private", "public", "internal"]),
    default="private",
    help="GitHub repo visibility. Default: private.",
)
@click.option("--language", default="java", type=click.Choice(["java"]), help="Template language.")
@click.option("--no-clone", is_flag=True, help="Skip auto-cloning the new repo locally.")
@click.option(
    "--here",
    is_flag=True,
    help="Initialize in the current directory (for existing projects adopting StarGate).",
)
def init(
    app_name: str | None,
    package_name: str | None,
    group_id: str | None,
    description: str | None,
    java_version: str,
    spring_boot_version: str,
    repo_type: str,
    github_org: str | None,
    mission_control: str | None,
    visibility: str,
    language: str,
    no_clone: bool,
    here: bool,
):
    """Bootstrap a new StarGate service.

    APP_NAME is the application's short name (e.g., 'order-service'). It becomes
    the GitHub repo name, Maven artifactId, and Docker image prefix.

    Current scope: 1 repo = 1 api module + 1 service module.
    """
    config = ScaffoldingConfig(
        app_name=app_name or "",
        package_name=package_name or "",
        group_id=group_id or "",
        description=description or "",
        java_version=java_version,
        spring_boot_version=spring_boot_version,
        repo_type=repo_type,
        github_org=github_org or "",
        mission_control_repo=mission_control or "",
        visibility=visibility,
        no_clone=no_clone,
        here=here,
    )

    # Interactive fallback for missing required fields
    if not config.app_name or not config.package_name or not config.github_org:
        collect_inputs_interactively(config)

    config.derive()

    # 1. Resolve template
    template_root = resolve_template_root(language)

    # 2. Determine output directory
    if config.here:
        target_dir = Path.cwd()
        if any(target_dir.iterdir()):
            if not Confirm.ask(
                f"[yellow]Current directory {target_dir} is not empty. Continue?[/yellow]",
                default=False,
            ):
                raise click.Abort()
    else:
        target_dir = Path.cwd() / config.app_name
        if target_dir.exists():
            if not Confirm.ask(
                f"[yellow]Directory {target_dir} already exists. Overwrite?[/yellow]",
                default=False,
            ):
                raise click.Abort()
        target_dir.mkdir(parents=True, exist_ok=True)

    # 3. Render template
    values = values_from_config(config)
    console.print(Panel(f"Rendering template from {template_root}", title="Step 1/4"))
    render_tree(src=template_root, dst=target_dir, values=values)
    console.print(f"[green]✓ Template rendered to {target_dir}[/green]")

    # 4. Init git, commit
    console.print(Panel("Initializing git repo + initial commit", title="Step 2/4"))
    git_init_and_commit(
        target_dir,
        commit_message=f"chore: bootstrap {config.app_name} from StarGate template",
    )
    console.print("[green]✓ Git initialized, initial commit on main[/green]")

    # 5. Create GitHub repo (pushes to main)
    console.print(Panel(
        f"Creating GitHub repo {config.github_org}/{config.app_name}",
        title="Step 3/4",
    ))
    try:
        gh_repo_create(
            org=config.github_org,
            name=config.app_name,
            visibility=config.visibility,
            description=config.description,
            cwd=target_dir,
        )
        console.print(
            f"[green]✓ Repo created and pushed: "
            f"https://github.com/{config.github_org}/{config.app_name}[/green]"
        )
    except Exception as exc:
        console.print(f"[red]✗ Failed to create GitHub repo: {exc}[/red]")
        console.print(
            f"[yellow]The local git repo at {target_dir} is intact. "
            f"You can manually push it later.[/yellow]"
        )
        sys.exit(1)

    # 6. Print next steps
    console.print(Panel(
        "\n".join([
            "[bold green]✓ Done![/bold green]",
            "",
            f"Repo:    https://github.com/{config.github_org}/{config.app_name}",
            f"Local:   {target_dir}",
            "",
            "[bold]Next steps:[/bold]",
            f"  cd {target_dir}",
            "  # Make your first change, push to a feature branch:",
            "  git checkout -b feat/init",
            "  git push -u origin feat/init",
            "  # Open a PR; merging triggers the first 1-beta-deploy.yml",
            "",
            "TagFlow:",
            "  btag-<branch>-YYYYMMDDNNN  → Beta test",
            "  rxtag-YYYYMMDDNNN         → Gray (production canary)",
            "  rtag-YYYYMMDDNNN          → Full production release",
        ]),
        title="Step 4/4 — Done",
    ))


if __name__ == "__main__":
    cli()
