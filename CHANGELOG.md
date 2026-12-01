# Changelog

## v0.1.0 — 2026-12-01

第一个版本。

- 图形界面（Tkinter）与命令行双入口，Windows 打包成 exe
- 两种登录方式：程序内自动填表（验证码手动过）、浏览器手动登录后复用会话
- 密码存系统钥匙串，绝不落明文；登录态存本地浏览器 profile
- 课程进度解析与汇总，支持导出 CSV / Markdown
- 实验性自动播放辅助：按顺序播放，遇验证码/弹题立即停止
- GitHub Actions：Linux 跑测试并构建 wheel/sdist，Windows 构建 exe 并附到 Release
