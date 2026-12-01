import json
from pathlib import Path

import pytest

from ouchn_helper import config


@pytest.fixture()
def temp_home(tmp_path, monkeypatch):
    monkeypatch.setenv("OUCHN_HELPER_HOME", str(tmp_path))
    return tmp_path


def test_settings_roundtrip(temp_home):
    settings = config.Settings(account="student01", remember_password=False, autoplay_seconds_between=12)
    config.save_settings(settings)
    loaded = config.load_settings()
    assert loaded.account == "student01"
    assert loaded.autoplay_seconds_between == 12


def test_settings_ignores_unknown_keys(temp_home):
    path = temp_home / "settings.json"
    path.write_text(json.dumps({"account": "x", "evil": "ignored"}), encoding="utf-8")
    loaded = config.load_settings()
    assert loaded.account == "x"
    assert not hasattr(loaded, "evil")


def test_settings_survives_corrupt_file(temp_home):
    (temp_home / "settings.json").write_text("{not json", encoding="utf-8")
    assert config.load_settings().account == ""


def test_app_dir_created(temp_home):
    assert config.app_dir().exists()
    assert config.profile_dir().exists()
    assert config.dump_dir().exists()
