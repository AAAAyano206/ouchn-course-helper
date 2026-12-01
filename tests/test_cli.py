import subprocess
import sys

from ouchn_helper import __version__


def test_version():
    out = subprocess.run(
        [sys.executable, "-m", "ouchn_helper", "--version"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "ouchn-course-helper %s" % __version__ in out.stdout


def test_help_lists_modes():
    out = subprocess.run(
        [sys.executable, "-m", "ouchn_helper", "--help"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "--cli" in out.stdout
    assert "--login" in out.stdout
