# Changelog

## v0.2.1 — 2026-12-10

修一个会让登录直接走错门的问题。

- **登录入口换成学生空间那条**：之前用的是门户入口
  `syxy-api/admin/oauth2/ssoLogin/webLogin`（`client_id=admin`），登录完落在 `manage.syxy.ouchn.cn`，
  再跳转就触发「不合规操作，系统将自动关闭退出！」。
  现在改为
  `passport.syxy.ouchn.cn/login?client_id=student&redirect_uri=.../student`，
  登录后直接带 code 回到 `student.syxy.ouchn.cn`，这是真正有直播课的那套系统。
- `endpoints.py` 新增 `STUDENT_HOST`、`STUDENT_LOGIN` 常量，以后平台改版只改这里
- 已登录域名判定补上 `student.syxy.ouchn.cn`

## v0.2.0 — 2026-12-01

把「刷课」这件事做到半自动：程序负责找地址、开窗口、盯完成状态，播放与验证码仍由平台和你本人完成。

- 新增 `player.py`：`B · 半自动连播`。依次挑未完成的课，调接口拿直播/回放地址，用系统默认浏览器（你自己的 Safari / Edge / Chrome）打开；每节完成后自动打开下一节
- 直播地址走 `liveUrl`、回放走 `playbackUrl`；直播未结束时会明确提示「直播结束后大约半小时才会生成回放」
- GUI 工具栏按钮从「实验性：自动翻章」改成「B · 半自动连播」；连播时点关闭会立刻停止
- 命令行 `--autoplay` 改为走登录态 + 接口，不再需要手动给课程链接
- 登录成功后**立刻**把登录态存成明文 `storage_state.json`（权限 600）——绕开 macOS 上 Playwright 读不到加密 cookie 的问题，登录一次就能长期复用
- 修 `login_manual` 里误用未定义 `account` 的 NameError
- 新增 `tests/test_player.py`（7 个用例，全部用假 API/假 open_fn，不联网）

## v0.1.1 — 2026-12-01

这一版把「读数据」整条路打通了。

- 读懂学生空间：直播课（含回放）的列表、完成状态、观看进度全部来自后端接口，请求带 `Authorization: Bearer <token>`
- 不再用 Playwright 读页面 —— 学生空间前端内置 `disable-devtool`，一碰调试就整页重写成「不合规操作」，所以页面这条路彻底放弃
- 登录后 token 存 `session.json`（600 权限），刷新进度时不用再起浏览器
- 登录默认不自动提交表单：账号密码帮你填好，「登录」和验证码由你自己点
- 新增 `ouchn_helper/api.py`（接口客户端）与 `ouchn_helper/session_store.py`（token 存取）
- 课程表加「状态」「观看进度」两列；CSV 列头同步调整
- 截图与文档更新

- README 新增「安全边界」章节，明确 A（默认）/ B（可选）/ C（不提供）三档

## v0.1.0 — 2026-12-01

第一个版本。

- 图形界面（Tkinter）与命令行双入口，Windows 打包成 exe
- 两种登录方式：程序内自动填表（验证码手动过）、浏览器手动登录后复用会话
- 密码存系统钥匙串，绝不落明文；登录态存本地浏览器 profile
- 课程进度解析与汇总，支持导出 CSV / Markdown
- 实验性自动播放辅助：按顺序播放，遇验证码/弹题立即停止
- GitHub Actions：Linux 跑测试并构建 wheel/sdist，Windows 构建 exe 并附到 Release
