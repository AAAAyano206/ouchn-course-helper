"""平台地址常量。

侦察时间：2026-12-01。平台改版时只需要改这一个文件。
"""

from __future__ import annotations

# 实验学院门户（前端 SPA）
PORTAL_BASE = "https://syxy.ouchn.cn"
PORTAL_API = PORTAL_BASE + "/syxy-api"

# 统一身份认证（登录跳转链：webLogin -> passport -> oauth2 authorize）
SESSION_ENTRY = PORTAL_API + "/admin/oauth2/ssoLogin/webLogin"
PASSPORT_BASE = "https://passport.syxy.ouchn.cn"
PASSPORT_AUTHORIZE = PASSPORT_BASE + "/api/auth/oauth2/authorize"

# 门户里的学生空间 / 学习相关页面
STUDENT_SPACE = PORTAL_BASE + "/template/student/index.html"
COURSE_LIST = PORTAL_BASE + "/template/coursesList/index.html?pageName=coursesList"

# 国开学习网（真正的课程视频平台，走 Keycloak/CAS 单点登录）
LMS_BASE = "https://lms.ouchn.cn"
LMS_LOGIN = LMS_BASE + "/lms/"

# 登录成功的判定：这些网址出现即视为已进入登录后的区域
LOGGED_IN_HOSTS = (
    "syxy.ouchn.cn",
    "manage.syxy.ouchn.cn",
    "lms.ouchn.cn",
)

# 登录页所在域名：停留在这里通常代表还没登录成功
LOGIN_HOSTS = (
    "passport.syxy.ouchn.cn",
    "lms-identity.ouchn.cn",
)


def is_login_url(url: str) -> bool:
    lowered = (url or "").lower()
    if "login" in lowered or "authorize" in lowered:
        return True
    return any(host in lowered for host in LOGIN_HOSTS)


def is_portal_url(url: str) -> bool:
    lowered = (url or "").lower()
    return "syxy.ouchn.cn" in lowered and not is_login_url(lowered)
