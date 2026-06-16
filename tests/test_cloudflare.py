"""Unit tests for the Cloudflare tunnel module."""

import pytest

from rdp_setup.cloudflare import (
    CloudflareTunnelConfig,
    build_named_tunnel_command,
    build_quick_tunnel_command,
    get_download_url,
    parse_tunnel_url,
)


class TestCloudflareTunnelConfig:
    """Tests for CloudflareTunnelConfig dataclass."""

    def test_default_config(self):
        config = CloudflareTunnelConfig()
        assert config.local_port == 6080
        assert config.protocol == "http"
        assert config.no_autoupdate is True
        assert config.token is None

    def test_local_url(self):
        config = CloudflareTunnelConfig(local_port=8080, protocol="https")
        assert config.local_url == "https://localhost:8080"

    def test_validate_valid(self):
        config = CloudflareTunnelConfig()
        assert config.validate() == []

    def test_validate_invalid_port_zero(self):
        config = CloudflareTunnelConfig(local_port=0)
        errors = config.validate()
        assert any("Invalid port" in e for e in errors)

    def test_validate_invalid_port_high(self):
        config = CloudflareTunnelConfig(local_port=70000)
        errors = config.validate()
        assert any("Invalid port" in e for e in errors)

    def test_validate_invalid_protocol(self):
        config = CloudflareTunnelConfig(protocol="ftp")
        errors = config.validate()
        assert any("Invalid protocol" in e for e in errors)

    def test_validate_valid_protocols(self):
        for proto in ("http", "https", "tcp"):
            config = CloudflareTunnelConfig(protocol=proto)
            assert config.validate() == []

    def test_validate_invalid_metrics_port(self):
        config = CloudflareTunnelConfig(metrics_port=0)
        errors = config.validate()
        assert any("Invalid metrics port" in e for e in errors)

    def test_validate_valid_metrics_port(self):
        config = CloudflareTunnelConfig(metrics_port=9090)
        assert config.validate() == []

    def test_extra_args_default_empty(self):
        config = CloudflareTunnelConfig()
        assert config.extra_args == []


class TestBuildQuickTunnelCommand:
    """Tests for build_quick_tunnel_command function."""

    def test_default_command(self):
        config = CloudflareTunnelConfig()
        cmd = build_quick_tunnel_command(config)
        assert cmd[0] == "cloudflared"
        assert "tunnel" in cmd
        assert "--url" in cmd
        assert "http://localhost:6080" in cmd

    def test_no_autoupdate_flag(self):
        config = CloudflareTunnelConfig(no_autoupdate=True)
        cmd = build_quick_tunnel_command(config)
        assert "--no-autoupdate" in cmd

    def test_no_autoupdate_disabled(self):
        config = CloudflareTunnelConfig(no_autoupdate=False)
        cmd = build_quick_tunnel_command(config)
        assert "--no-autoupdate" not in cmd

    def test_custom_port(self):
        config = CloudflareTunnelConfig(local_port=8080)
        cmd = build_quick_tunnel_command(config)
        assert "http://localhost:8080" in cmd

    def test_extra_args(self):
        config = CloudflareTunnelConfig(extra_args=["--loglevel", "debug"])
        cmd = build_quick_tunnel_command(config)
        assert "--loglevel" in cmd
        assert "debug" in cmd


class TestBuildNamedTunnelCommand:
    """Tests for build_named_tunnel_command function."""

    def test_with_token(self):
        config = CloudflareTunnelConfig(token="my-token")
        cmd = build_named_tunnel_command(config)
        assert "run" in cmd
        assert "--token" in cmd
        assert "my-token" in cmd

    def test_no_token_raises(self):
        config = CloudflareTunnelConfig(token=None)
        with pytest.raises(ValueError, match="token is required"):
            build_named_tunnel_command(config)

    def test_empty_token_raises(self):
        config = CloudflareTunnelConfig(token="")
        with pytest.raises(ValueError, match="token is required"):
            build_named_tunnel_command(config)

    def test_no_autoupdate_flag(self):
        config = CloudflareTunnelConfig(token="tok", no_autoupdate=True)
        cmd = build_named_tunnel_command(config)
        assert "--no-autoupdate" in cmd

    def test_extra_args_appended(self):
        config = CloudflareTunnelConfig(
            token="tok", extra_args=["--protocol", "quic"]
        )
        cmd = build_named_tunnel_command(config)
        assert "--protocol" in cmd
        assert "quic" in cmd


class TestParseTunnelUrl:
    """Tests for parse_tunnel_url function."""

    def test_valid_url(self):
        log = "INF https://random-words-here.trycloudflare.com registered"
        url = parse_tunnel_url(log)
        assert url == "https://random-words-here.trycloudflare.com"

    def test_url_with_dashes(self):
        log = "https://my-cool-tunnel-123.trycloudflare.com"
        url = parse_tunnel_url(log)
        assert url == "https://my-cool-tunnel-123.trycloudflare.com"

    def test_no_url_found(self):
        log = "Some random log output without any url"
        url = parse_tunnel_url(log)
        assert url is None

    def test_empty_string(self):
        assert parse_tunnel_url("") is None

    def test_multiline_log(self):
        log = """
2024-01-01 Starting tunnel...
INF Registered connectors
INF https://abc-def-123.trycloudflare.com
INF Connection established
"""
        url = parse_tunnel_url(log)
        assert url == "https://abc-def-123.trycloudflare.com"

    def test_first_url_returned(self):
        log = (
            "https://first.trycloudflare.com "
            "https://second.trycloudflare.com"
        )
        url = parse_tunnel_url(log)
        assert url == "https://first.trycloudflare.com"


class TestGetDownloadUrl:
    """Tests for get_download_url function."""

    def test_linux_amd64(self):
        url = get_download_url("linux-amd64")
        assert url is not None
        assert "cloudflared-linux-amd64" in url

    def test_linux_arm64(self):
        url = get_download_url("linux-arm64")
        assert url is not None
        assert "linux-arm64" in url

    def test_darwin_amd64(self):
        url = get_download_url("darwin-amd64")
        assert url is not None
        assert "darwin" in url

    def test_unsupported_platform(self):
        url = get_download_url("windows-amd64")
        assert url is None

    def test_default_platform(self):
        url = get_download_url()
        assert url is not None
