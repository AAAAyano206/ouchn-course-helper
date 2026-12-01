# Changelog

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
