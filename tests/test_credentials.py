from ouchn_helper import credentials


def test_mask_hides_middle():
    assert credentials.mask("secret") == "s****t"
    assert credentials.mask("ab") == "**"
    assert credentials.mask("") == ""


def test_keyring_availability_is_boolean():
    assert isinstance(credentials.keyring_available(), bool)


def test_save_password_without_keyring_raises(monkeypatch):
    monkeypatch.setattr(credentials, "keyring_available", lambda: False)
    monkeypatch.setattr(credentials, "_load_keyring", lambda: None)
    try:
        credentials.save_password("student", "pw")
    except credentials.CredentialError:
        pass
    else:  # pragma: no cover
        raise AssertionError("keyring 不可用时应当抛 CredentialError")


def test_load_password_returns_none_without_keyring(monkeypatch):
    monkeypatch.setattr(credentials, "keyring_available", lambda: False)
    monkeypatch.setattr(credentials, "_load_keyring", lambda: None)
    assert credentials.load_password("student") is None
