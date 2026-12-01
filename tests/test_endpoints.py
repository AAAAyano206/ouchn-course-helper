from ouchn_helper.endpoints import is_login_url, is_portal_url


def test_login_urls():
    assert is_login_url("https://passport.syxy.ouchn.cn/")
    assert is_login_url("https://lms-identity.ouchn.cn/auth/realms/guokai/protocol/cas/login?service=x")
    assert is_login_url("https://syxy.ouchn.cn/syxy-api/admin/oauth2/ssoLogin/webLogin")


def test_portal_urls():
    assert is_portal_url("https://syxy.ouchn.cn/template/student/index.html")
    assert not is_portal_url("https://passport.syxy.ouchn.cn/")


def test_lms_not_login():
    assert not is_login_url("https://lms.ouchn.cn/lms/course")
