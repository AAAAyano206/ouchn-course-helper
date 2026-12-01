import subprocess
import sys


def test_version():
    out = subprocess.run(
        [sys.executable, "-m", "ouchn_helper", "--version"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "ouchn-course-helper 0.1.0" in out.stdout


def test_help_lists_modes():
    out = subprocess.run(
        [sys.executable, "-m", "ouchn_helper", "--help"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "--cli" in out.stdout
    assert "--login" in out.stdout
