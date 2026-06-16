"""Unit tests for the VNC module."""

import tempfile
from pathlib import Path

import pytest

from rdp_setup.vnc import (
    VNCConfig,
    build_vnc_command,
    generate_xstartup,
    setup_vnc_directory,
)


class TestVNCConfig:
    """Tests for VNCConfig dataclass."""

    def test_default_config(self):
        config = VNCConfig()
        assert config.display == 1
        assert config.geometry == "1280x720"
        assert config.depth == 24

    def test_display_str(self):
        config = VNCConfig(display=2)
        assert config.display_str == ":2"

    def test_vnc_dir_default(self):
        config = VNCConfig()
        assert config.vnc_dir == Path.home() / ".vnc"

    def test_vnc_dir_custom_home(self):
        config = VNCConfig(home_dir="/tmp/test_home")
        assert config.vnc_dir == Path("/tmp/test_home/.vnc")

    def test_passwd_file(self):
        config = VNCConfig(home_dir="/tmp/test_home")
        assert config.passwd_file == Path("/tmp/test_home/.vnc/passwd")

    def test_xstartup_file(self):
        config = VNCConfig(home_dir="/tmp/test_home")
        assert config.xstartup_file == Path("/tmp/test_home/.vnc/xstartup")

    def test_validate_geometry_valid(self):
        config = VNCConfig(geometry="1920x1080")
        assert config.validate_geometry() is True

    def test_validate_geometry_invalid_format(self):
        config = VNCConfig(geometry="invalid")
        assert config.validate_geometry() is False

    def test_validate_geometry_zero_width(self):
        config = VNCConfig(geometry="0x1080")
        assert config.validate_geometry() is False

    def test_validate_geometry_negative(self):
        config = VNCConfig(geometry="-100x1080")
        assert config.validate_geometry() is False

    def test_validate_geometry_non_numeric(self):
        config = VNCConfig(geometry="abcxdef")
        assert config.validate_geometry() is False

    def test_validate_depth_valid(self):
        for depth in (8, 16, 24):
            config = VNCConfig(depth=depth)
            assert config.validate_depth() is True

    def test_validate_depth_invalid(self):
        config = VNCConfig(depth=32)
        assert config.validate_depth() is False

    def test_validate_all_valid(self):
        config = VNCConfig()
        errors = config.validate()
        assert errors == []

    def test_validate_negative_display(self):
        config = VNCConfig(display=-1)
        errors = config.validate()
        assert "Display number must be non-negative" in errors

    def test_validate_invalid_geometry(self):
        config = VNCConfig(geometry="bad")
        errors = config.validate()
        assert any("Invalid geometry" in e for e in errors)

    def test_validate_invalid_depth(self):
        config = VNCConfig(depth=7)
        errors = config.validate()
        assert any("Invalid depth" in e for e in errors)

    def test_validate_multiple_errors(self):
        config = VNCConfig(display=-1, geometry="bad", depth=99)
        errors = config.validate()
        assert len(errors) == 3


class TestGenerateXstartup:
    """Tests for generate_xstartup function."""

    def test_xfce4(self):
        result = generate_xstartup("xfce4")
        assert "startxfce4" in result
        assert result.startswith("#!/bin/bash")
        assert "xrdb $HOME/.Xresources" in result

    def test_gnome(self):
        result = generate_xstartup("gnome")
        assert "gnome-session" in result

    def test_kde(self):
        result = generate_xstartup("kde")
        assert "startkde" in result

    def test_default_is_xfce4(self):
        result = generate_xstartup()
        assert "startxfce4" in result

    def test_unsupported_env_raises(self):
        with pytest.raises(ValueError, match="Unsupported desktop environment"):
            generate_xstartup("lxde")

    def test_output_is_executable_script(self):
        result = generate_xstartup("xfce4")
        assert result.startswith("#!/bin/bash\n")
        assert result.endswith("&\n")


class TestBuildVNCCommand:
    """Tests for build_vnc_command function."""

    def test_start_command(self):
        config = VNCConfig(display=1, geometry="1280x720", depth=24)
        cmd = build_vnc_command(config, action="start")
        assert cmd == [
            "vncserver", ":1", "-geometry", "1280x720", "-depth", "24"
        ]

    def test_kill_command(self):
        config = VNCConfig(display=2)
        cmd = build_vnc_command(config, action="kill")
        assert cmd == ["vncserver", "-kill", ":2"]

    def test_custom_geometry(self):
        config = VNCConfig(geometry="1920x1080", depth=16)
        cmd = build_vnc_command(config, action="start")
        assert "-geometry" in cmd
        assert "1920x1080" in cmd
        assert "-depth" in cmd
        assert "16" in cmd

    def test_invalid_action_raises(self):
        config = VNCConfig()
        with pytest.raises(ValueError, match="Invalid action"):
            build_vnc_command(config, action="restart")


class TestSetupVNCDirectory:
    """Tests for setup_vnc_directory function."""

    def test_creates_vnc_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config = VNCConfig(home_dir=tmpdir)
            results = setup_vnc_directory(config)
            assert results["dir_created"] is True
            assert config.vnc_dir.exists()

    def test_existing_dir_not_recreated(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config = VNCConfig(home_dir=tmpdir)
            config.vnc_dir.mkdir(parents=True)
            results = setup_vnc_directory(config)
            assert results["dir_created"] is False

    def test_passwd_not_exists(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config = VNCConfig(home_dir=tmpdir)
            results = setup_vnc_directory(config)
            assert results["passwd_exists"] is False

    def test_passwd_exists(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config = VNCConfig(home_dir=tmpdir)
            config.vnc_dir.mkdir(parents=True)
            config.passwd_file.touch()
            results = setup_vnc_directory(config)
            assert results["passwd_exists"] is True
