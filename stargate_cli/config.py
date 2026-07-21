"""Default configuration values for StarGate scaffolding."""

from dataclasses import dataclass


@dataclass
class ScaffoldingConfig:
    """Inputs collected from the user (CLI flags or interactive prompts).

    Constraint: 1 repo = 1 api + 1 service. No multi-service support yet.
    """

    # Identity
    app_name: str = ""
    package_name: str = ""
    group_id: str = ""
    description: str = ""

    # Tech versions
    java_version: str = "21"
    spring_boot_version: str = "3.2.4"

    # Artifact repository
    repo_type: str = "aliyun"  # aliyun | aws | nexus

    # GitHub
    github_org: str = ""
    visibility: str = "private"  # private | public | internal

    # Mission control (the StarGate central workflows repo)
    mission_control_repo: str = ""  # e.g. "myorg/stargate-mission-control"

    # Behavior
    no_clone: bool = False
    here: bool = False  # init in current dir (for existing projects)

    # Internal: derived
    package_path: str = ""  # e.g. com/example/myapp

    def derive(self):
        """Derive dependent fields after main fields are populated."""
        if not self.app_name:
            raise ValueError("app_name is required")

        if not self.package_name:
            # Default: com.stargate.<app-name-with-dashes-as-camel>
            slug = self.app_name.replace("-", "").replace("_", "")
            self.package_name = f"com.stargate.{slug.lower()}"

        if not self.group_id:
            # Default to package_name
            self.group_id = self.package_name

        if not self.description:
            self.description = f"StarGate service: {self.app_name}"

        if not self.mission_control_repo and self.github_org:
            # Default: <github-org>/stargate-mission-control
            self.mission_control_repo = f"{self.github_org}/stargate-mission-control"

        # package_path is package_name with dots as path separators
        self.package_path = self.package_name.replace(".", "/")
