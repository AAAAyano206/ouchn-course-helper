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

# 学生空间（真正有直播课的地方）
STUDENT_HOST = "https://student.syxy.ouchn.cn"
# 学生端的正确登录入口：client_id=student，登录后带 code 回到 student 域。
# 旧的门户入口（SESSION_ENTRY，client_id=admin）登录成功后会落到 manage 域，
# 再跳门户页就触发「不合规操作，系统将自动关闭退出！」。
STUDENT_LOGIN = (
    PASSPORT_BASE
    + "/login?client_id=student"
    + "&redirect_uri=https%3A%2F%2Fstudent.syxy.ouchn.cn%2Fapi%2Fadmin%2Foauth2%2Fsso%2Flogin%2Fstudent"
    + "&scope=server&response_type=code"
)

# 门户里的学生空间 / 学习相关页面
STUDENT_SPACE = PORTAL_BASE + "/template/student/index.html"
COURSE_LIST = PORTAL_BASE + "/template/coursesList/index.html?pageName=coursesList"

# 国开学习网（真正的课程视频平台，走 Keycloak/CAS 单点登录）
LMS_BASE = "https://lms.ouchn.cn"
LMS_LOGIN = LMS_BASE + "/lms/"

# 登录成功的判定：这些网址出现即视为已进入登录后的区域
LOGGED_IN_HOSTS = (
    "student.syxy.ouchn.cn",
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
