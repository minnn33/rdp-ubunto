"""Unit tests for the noVNC module."""

from pathlib import Path

import pytest

from rdp_setup.novnc import (
    NOVNC_REPO,
    WEBSOCKIFY_REPO,
    NoVNCConfig,
    build_launch_command,
    build_websockify_command,
    compute_vnc_port_from_display,
    get_clone_commands,
)


class TestNoVNCConfig:
    """Tests for NoVNCConfig dataclass."""

    def test_default_config(self):
        config = NoVNCConfig()
        assert config.listen_port == 6080
        assert config.vnc_host == "localhost"
        assert config.vnc_port == 5901

    def test_novnc_dir_default(self):
        config = NoVNCConfig()
        assert config.novnc_dir == Path.home() / "noVNC"

    def test_novnc_dir_custom(self):
        config = NoVNCConfig(install_dir="/opt")
        assert config.novnc_dir == Path("/opt/noVNC")

    def test_websockify_dir(self):
        config = NoVNCConfig(install_dir="/opt")
        assert config.websockify_dir == Path("/opt/noVNC/utils/websockify")

    def test_launch_script(self):
        config = NoVNCConfig(install_dir="/opt")
        assert config.launch_script == Path("/opt/noVNC/utils/launch.sh")

    def test_vnc_target(self):
        config = NoVNCConfig(vnc_host="192.168.1.10", vnc_port=5902)
        assert config.vnc_target == "192.168.1.10:5902"

    def test_vnc_target_default(self):
        config = NoVNCConfig()
        assert config.vnc_target == "localhost:5901"

    def test_validate_valid(self):
        config = NoVNCConfig()
        assert config.validate() == []

    def test_validate_invalid_listen_port_zero(self):
        config = NoVNCConfig(listen_port=0)
        errors = config.validate()
        assert any("Invalid listen port" in e for e in errors)

    def test_validate_invalid_listen_port_high(self):
        config = NoVNCConfig(listen_port=99999)
        errors = config.validate()
        assert any("Invalid listen port" in e for e in errors)

    def test_validate_invalid_vnc_port(self):
        config = NoVNCConfig(vnc_port=0)
        errors = config.validate()
        assert any("Invalid VNC port" in e for e in errors)

    def test_validate_empty_vnc_host(self):
        config = NoVNCConfig(vnc_host="")
        errors = config.validate()
        assert any("VNC host cannot be empty" in e for e in errors)

    def test_validate_multiple_errors(self):
        config = NoVNCConfig(listen_port=0, vnc_port=0, vnc_host="")
        errors = config.validate()
        assert len(errors) == 3


class TestBuildWebsockifyCommand:
    """Tests for build_websockify_command function."""

    def test_default_command(self):
        config = NoVNCConfig(install_dir="/home/user")
        cmd = build_websockify_command(config)
        assert cmd[0] == str(
            Path("/home/user/noVNC/utils/websockify/run")
        )
        assert cmd[1] == "6080"
        assert cmd[2] == "localhost:5901"

    def test_custom_ports(self):
        config = NoVNCConfig(
            install_dir="/opt", listen_port=8080, vnc_port=5902
        )
        cmd = build_websockify_command(config)
        assert "8080" in cmd
        assert "localhost:5902" in cmd

    def test_custom_host(self):
        config = NoVNCConfig(
            install_dir="/opt", vnc_host="10.0.0.1", vnc_port=5903
        )
        cmd = build_websockify_command(config)
        assert "10.0.0.1:5903" in cmd


class TestBuildLaunchCommand:
    """Tests for build_launch_command function."""

    def test_default_command(self):
        config = NoVNCConfig(install_dir="/home/user")
        cmd = build_launch_command(config)
        assert cmd[0] == str(Path("/home/user/noVNC/utils/launch.sh"))
        assert "--vnc" in cmd
        assert "localhost:5901" in cmd
        assert "--listen" in cmd
        assert "6080" in cmd

    def test_custom_config(self):
        config = NoVNCConfig(
            install_dir="/opt",
            listen_port=9090,
            vnc_host="remote",
            vnc_port=5905,
        )
        cmd = build_launch_command(config)
        assert "remote:5905" in cmd
        assert "9090" in cmd


class TestGetCloneCommands:
    """Tests for get_clone_commands function."""

    def test_clone_commands_structure(self):
        config = NoVNCConfig(install_dir="/home/user")
        commands = get_clone_commands(config)
        assert len(commands) == 2

    def test_novnc_clone(self):
        config = NoVNCConfig(install_dir="/home/user")
        commands = get_clone_commands(config)
        novnc_cmd = commands[0]
        assert novnc_cmd[0] == "git"
        assert novnc_cmd[1] == "clone"
        assert novnc_cmd[2] == NOVNC_REPO
        assert "noVNC" in novnc_cmd[3]

    def test_websockify_clone(self):
        config = NoVNCConfig(install_dir="/home/user")
        commands = get_clone_commands(config)
        ws_cmd = commands[1]
        assert ws_cmd[2] == WEBSOCKIFY_REPO
        assert "websockify" in ws_cmd[3]

    def test_custom_install_dir(self):
        config = NoVNCConfig(install_dir="/custom/path")
        commands = get_clone_commands(config)
        assert "/custom/path/noVNC" in commands[0][3]


class TestComputeVNCPortFromDisplay:
    """Tests for compute_vnc_port_from_display function."""

    def test_display_0(self):
        assert compute_vnc_port_from_display(0) == 5900

    def test_display_1(self):
        assert compute_vnc_port_from_display(1) == 5901

    def test_display_5(self):
        assert compute_vnc_port_from_display(5) == 5905

    def test_display_99(self):
        assert compute_vnc_port_from_display(99) == 5999

    def test_negative_display_raises(self):
        with pytest.raises(ValueError, match="non-negative"):
            compute_vnc_port_from_display(-1)
