"""noVNC setup and configuration utilities."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

NOVNC_REPO = "https://github.com/novnc/noVNC.git"
WEBSOCKIFY_REPO = "https://github.com/novnc/websockify"


@dataclass
class NoVNCConfig:
    """Configuration for a noVNC server."""

    listen_port: int = 6080
    vnc_host: str = "localhost"
    vnc_port: int = 5901
    install_dir: Optional[str] = None

    @property
    def novnc_dir(self) -> Path:
        """Return the noVNC installation directory."""
        if self.install_dir:
            return Path(self.install_dir) / "noVNC"
        return Path.home() / "noVNC"

    @property
    def websockify_dir(self) -> Path:
        """Return the websockify directory inside noVNC."""
        return self.novnc_dir / "utils" / "websockify"

    @property
    def launch_script(self) -> Path:
        """Return the path to the noVNC launch script."""
        return self.novnc_dir / "utils" / "launch.sh"

    @property
    def vnc_target(self) -> str:
        """Return the VNC target in host:port format."""
        return f"{self.vnc_host}:{self.vnc_port}"

    def validate(self) -> list[str]:
        """Validate the noVNC configuration."""
        errors = []
        if self.listen_port < 1 or self.listen_port > 65535:
            errors.append(
                f"Invalid listen port: {self.listen_port}. "
                "Must be between 1 and 65535"
            )
        if self.vnc_port < 1 or self.vnc_port > 65535:
            errors.append(
                f"Invalid VNC port: {self.vnc_port}. "
                "Must be between 1 and 65535"
            )
        if not self.vnc_host:
            errors.append("VNC host cannot be empty")
        return errors


def build_websockify_command(config: NoVNCConfig) -> list[str]:
    """Build the websockify command to proxy VNC connections.

    Args:
        config: noVNC configuration.

    Returns:
        Command as a list of strings.
    """
    websockify_run = str(config.websockify_dir / "run")
    return [websockify_run, str(config.listen_port), config.vnc_target]


def build_launch_command(config: NoVNCConfig) -> list[str]:
    """Build the noVNC launch.sh command.

    Args:
        config: noVNC configuration.

    Returns:
        Command as a list of strings.
    """
    return [
        str(config.launch_script),
        "--vnc",
        config.vnc_target,
        "--listen",
        str(config.listen_port),
    ]


def get_clone_commands(config: NoVNCConfig) -> list[list[str]]:
    """Get the git clone commands for noVNC and websockify.

    Args:
        config: noVNC configuration.

    Returns:
        List of commands (each command as a list of strings).
    """
    return [
        ["git", "clone", NOVNC_REPO, str(config.novnc_dir)],
        ["git", "clone", WEBSOCKIFY_REPO, str(config.websockify_dir)],
    ]


def compute_vnc_port_from_display(display: int) -> int:
    """Compute the VNC port number from a display number.

    VNC ports are typically 5900 + display number.

    Args:
        display: The VNC display number (e.g., 1).

    Returns:
        The VNC port number (e.g., 5901).

    Raises:
        ValueError: If display number is negative.
    """
    if display < 0:
        raise ValueError(f"Display number must be non-negative, got {display}")
    return 5900 + display
