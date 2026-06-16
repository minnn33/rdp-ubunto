"""VNC server setup and configuration utilities."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class VNCConfig:
    """Configuration for a VNC server instance."""

    display: int = 1
    geometry: str = "1280x720"
    depth: int = 24
    home_dir: Optional[str] = None

    @property
    def vnc_dir(self) -> Path:
        """Return the .vnc directory path."""
        home = Path(self.home_dir) if self.home_dir else Path.home()
        return home / ".vnc"

    @property
    def passwd_file(self) -> Path:
        """Return the VNC password file path."""
        return self.vnc_dir / "passwd"

    @property
    def xstartup_file(self) -> Path:
        """Return the xstartup file path."""
        return self.vnc_dir / "xstartup"

    @property
    def display_str(self) -> str:
        """Return the display string (e.g., ':1')."""
        return f":{self.display}"

    def validate_geometry(self) -> bool:
        """Validate the geometry string format (WIDTHxHEIGHT)."""
        parts = self.geometry.split("x")
        if len(parts) != 2:
            return False
        try:
            width, height = int(parts[0]), int(parts[1])
            return width > 0 and height > 0
        except ValueError:
            return False

    def validate_depth(self) -> bool:
        """Validate color depth (must be 8, 16, or 24)."""
        return self.depth in (8, 16, 24)

    def validate(self) -> list[str]:
        """Validate the VNC configuration, returning a list of error messages."""
        errors = []
        if self.display < 0:
            errors.append("Display number must be non-negative")
        if not self.validate_geometry():
            errors.append(f"Invalid geometry: {self.geometry}")
        if not self.validate_depth():
            errors.append(f"Invalid depth: {self.depth}. Must be 8, 16, or 24")
        return errors


def generate_xstartup(desktop_env: str = "xfce4") -> str:
    """Generate the content of an xstartup script.

    Args:
        desktop_env: The desktop environment to start ('xfce4', 'gnome', 'kde').

    Returns:
        The xstartup script content as a string.

    Raises:
        ValueError: If an unsupported desktop environment is specified.
    """
    supported_envs = {
        "xfce4": "startxfce4",
        "gnome": "gnome-session",
        "kde": "startkde",
    }
    if desktop_env not in supported_envs:
        raise ValueError(
            f"Unsupported desktop environment: {desktop_env}. "
            f"Supported: {', '.join(supported_envs.keys())}"
        )

    start_cmd = supported_envs[desktop_env]
    return f"""#!/bin/bash
xrdb $HOME/.Xresources
{start_cmd} &
"""


def build_vnc_command(config: VNCConfig, action: str = "start") -> list[str]:
    """Build the vncserver command for starting or stopping.

    Args:
        config: VNC configuration.
        action: Either 'start' or 'kill'.

    Returns:
        The command as a list of strings.

    Raises:
        ValueError: If an invalid action is specified.
    """
    if action == "kill":
        return ["vncserver", "-kill", config.display_str]
    elif action == "start":
        return [
            "vncserver",
            config.display_str,
            "-geometry",
            config.geometry,
            "-depth",
            str(config.depth),
        ]
    else:
        raise ValueError(f"Invalid action: {action}. Must be 'start' or 'kill'")


def setup_vnc_directory(config: VNCConfig) -> dict[str, bool]:
    """Ensure the VNC directory and password file exist with correct permissions.

    Returns:
        A dict indicating which setup steps were performed.
    """
    results = {"dir_created": False, "passwd_exists": False}

    vnc_dir = config.vnc_dir
    if not vnc_dir.exists():
        vnc_dir.mkdir(parents=True, mode=0o700)
        results["dir_created"] = True

    results["passwd_exists"] = config.passwd_file.exists()
    return results
