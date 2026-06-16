"""Cloudflare tunnel configuration and URL parsing utilities."""

import re
from dataclasses import dataclass, field
from typing import Optional

TRYCLOUDFLARE_PATTERN = re.compile(
    r"https://[0-9a-zA-Z.-]+\.trycloudflare\.com"
)

CLOUDFLARED_DOWNLOAD_URLS = {
    "linux-amd64": (
        "https://github.com/cloudflare/cloudflared/releases/latest/"
        "download/cloudflared-linux-amd64"
    ),
    "linux-arm64": (
        "https://github.com/cloudflare/cloudflared/releases/latest/"
        "download/cloudflared-linux-arm64"
    ),
    "darwin-amd64": (
        "https://github.com/cloudflare/cloudflared/releases/latest/"
        "download/cloudflared-darwin-amd64.tgz"
    ),
}


@dataclass
class CloudflareTunnelConfig:
    """Configuration for a Cloudflare tunnel."""

    local_port: int = 6080
    protocol: str = "http"
    no_autoupdate: bool = True
    token: Optional[str] = None
    metrics_port: Optional[int] = None
    extra_args: list[str] = field(default_factory=list)

    @property
    def local_url(self) -> str:
        """Return the local URL the tunnel will expose."""
        return f"{self.protocol}://localhost:{self.local_port}"

    def validate(self) -> list[str]:
        """Validate the tunnel configuration."""
        errors = []
        if self.local_port < 1 or self.local_port > 65535:
            errors.append(
                f"Invalid port: {self.local_port}. Must be between 1 and 65535"
            )
        if self.protocol not in ("http", "https", "tcp"):
            errors.append(
                f"Invalid protocol: {self.protocol}. Must be http, https, or tcp"
            )
        if self.metrics_port is not None:
            if self.metrics_port < 1 or self.metrics_port > 65535:
                errors.append(
                    f"Invalid metrics port: {self.metrics_port}. "
                    "Must be between 1 and 65535"
                )
        return errors


def build_quick_tunnel_command(config: CloudflareTunnelConfig) -> list[str]:
    """Build the cloudflared command for a quick (trycloudflare) tunnel.

    Args:
        config: Tunnel configuration.

    Returns:
        Command as a list of strings.
    """
    cmd = ["cloudflared", "tunnel", "--url", config.local_url]
    if config.no_autoupdate:
        cmd.insert(2, "--no-autoupdate")
    cmd.extend(config.extra_args)
    return cmd


def build_named_tunnel_command(config: CloudflareTunnelConfig) -> list[str]:
    """Build the cloudflared command for a named tunnel (requires token).

    Args:
        config: Tunnel configuration with token set.

    Returns:
        Command as a list of strings.

    Raises:
        ValueError: If no token is provided.
    """
    if not config.token:
        raise ValueError("A token is required for named tunnels")

    cmd = ["cloudflared", "tunnel"]
    if config.no_autoupdate:
        cmd.append("--no-autoupdate")
    cmd.extend(["run", "--token", config.token])
    cmd.extend(config.extra_args)
    return cmd


def parse_tunnel_url(log_output: str) -> Optional[str]:
    """Parse a trycloudflare.com URL from cloudflared log output.

    Args:
        log_output: The log output from cloudflared.

    Returns:
        The tunnel URL if found, None otherwise.
    """
    match = TRYCLOUDFLARE_PATTERN.search(log_output)
    return match.group(0) if match else None


def get_download_url(platform: str = "linux-amd64") -> Optional[str]:
    """Get the cloudflared download URL for a given platform.

    Args:
        platform: Target platform (e.g., 'linux-amd64', 'linux-arm64').

    Returns:
        Download URL or None if platform is not supported.
    """
    return CLOUDFLARED_DOWNLOAD_URLS.get(platform)
