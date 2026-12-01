# 国开实验学院 · 网课进度助手

登录一次，把「国家开放大学实验学院学生空间」（`student.syxy.ouchn.cn`）里的直播课（含回放）进度一次性汇总出来，随时导出 CSV / Markdown。

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/python-3.9%2B-blue">
  <img alt="Platform" src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS-lightgrey">
  <a href="https://github.com/AAAAyano206/ouchn-course-helper/actions/workflows/test.yml"><img alt="Tests" src="https://github.com/AAAAyano206/ouchn-course-helper/actions/workflows/test.yml/badge.svg"></a>
  <a href="https://github.com/AAAAyano206/ouchn-course-helper/releases"><img alt="Release" src="https://img.shields.io/github/v/release/AAAAyano206/ouchn-course-helper"></a>
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/license-MIT-green"></a>
</p>

<p align="center">
  <img src="screenshot.png" alt="界面预览" width="760">
</p>

## 这个工具做什么

- **登录一次，复用七天**：在程序里填账号密码、你自己过验证码；登录成功后把 token 存在本地，下次点「刷新进度」不用再登。
- **进度一览**：把直播课（含回放）按课程列出来，带状态（已完成 / 未完成）、观看进度、上课时间、授课老师。
- **一键导出**：CSV（Excel 直接打开）或 Markdown，完整报告含数据来源和统计时间。
- **凭证不落明文**：密码可交给系统凭据管理器（Windows 凭据管理器 / macOS 钥匙串）。

它**不**做什么：不伪造观看时长、不绕过验证码、不代替你听课。详见下文「安全边界」。

## 它是怎么工作的

学生空间的前端内置了 `disable-devtool`：只要检测到开发者工具（包括自动化工具的调试连接），就用 `document.write` 把整页重写成「不合规操作，系统将自动关闭退出！」。所以**靠页面抓取是走不通的**——本工具一条数据都不从页面 DOM 读。

它直接调用学生空间自己的后端接口，带上登录后拿到的 `Authorization: Bearer <token>`。这些接口就是网页本身在用的接口，返回 JSON，干净、稳定、不触发任何前端检测。

```
登录页 → 你过验证码 → 拿到 token（cookie）
       → 存到 ~/Library/Application Support/ouchn-course-helper/session.json（600 权限）
刷新进度 → GET /api/teaching/liveClassStudents/studentSpace/liveLessons/page
        → 解析课程 + 完成状态 → 汇总 / 导出
```

## 安装

> 已经下好了？直接看 **[使用说明](docs/使用说明.md)** 的第一节。

### Windows 一键版（推荐）

到 [Releases](https://github.com/AAAAyano206/ouchn-course-helper/releases) 下载 `ouchn-course-helper-windows-x64.zip`，解压到任意目录，双击 `ouchn-course-helper.exe`。

不需要装 Python，Playwright 的浏览器驱动已经打进包里。

### 从源码安装

```bash
git clone git@github.com:AAAAyano206/ouchn-course-helper.git
cd ouchn-course-helper
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .
```

登录那一步需要浏览器：装好依赖后运行一次 `playwright install chromium`。

## 快速开始

> 第一次用？详细步骤在 **[使用说明](docs/使用说明.md)**。

1. 打开程序（双击 exe，或命令行 `ouchn-course-helper`）。
2. 填学号密码 → 点「程序内登录」；弹出的浏览器窗口里**你自己**完成滑块验证码，然后点「登录」。
3. 登录成功后，点「刷新进度」，课程就列出来了。
4. 想存档就点「导出 CSV」或「导出 Markdown」。

下次再打开，直接点「刷新进度」就行——token 还在。

## 命令行

```bash
ouchn-course-helper --cli --export csv              # 拉进度并导出 CSV
ouchn-course-helper --cli --login form              # 只登录（填表，等你过验证码）
ouchn-course-helper --cli --login check             # 看本地 token 还能不能用
ouchn-course-helper --cli --export md -o ~/Desktop  # 指定导出目录
```

完整参数：`ouchn-course-helper --help`。

## B · 半自动连播（可选）

A 方案只是「看进度」。B 方案在此基础上多做两件小事：**帮你找到还没看的课**、**一节看完自动打开下一节**。

点工具栏右边的「B · 半自动连播」，程序会：

1. 挑出所有「未完成」的课
2. 调接口拿到这一节的直播地址（直播中/可进入）或回放地址（直播已结束）
3. 用你系统默认的浏览器打开——播放、验证码、观看全部由平台和你本人完成
4. 每 60 秒查一次这节是否变成「已完成」，完成了就打开下一节

需要你知道的三件事：

- **它不伪造进度**。播放器在平台那边跑，看没看完由平台记录，程序只是帮你省掉「找课 → 复制链接 → 粘贴到浏览器」这三步。
- **验证码要你自己过**。直播/回放页面如果弹验证码，程序不会替你做，也不会绕过。
- **回放有时间差**。直播结束后约半小时才会生成回放，在那之前程序会明确告诉你「暂不可观看回放」并跳过。

命令行也可以用：`ouchn-course-helper --cli --autoplay`。

如果你的学习守则不允许任何形式的自动化辅助，请只用 A 方案（刷新进度 + 导出）。

## 数据存在哪

| 内容 | 位置 | 说明 |
| --- | --- | --- |
| 登录 token | `session.json`（600 权限） | 只在本机，7 天左右过期 |
| 浏览器 profile | `profile/` | 仅登录时用 |
| 密码 | 系统凭据管理器 | 不开「记住密码」就不存 |
| 导出的报告 | 你选的目录 | CSV / Markdown |

目录：Windows `%APPDATA%\ouchn-course-helper`，macOS `~/Library/Application Support/ouchn-course-helper`。

## 安全边界

本工具只做「读」，不做「写」：

- ✅ **A · 默认**：登录、读取直播课列表与完成状态、汇总导出。不产生任何学习记录。
- ⚠️ **B · 可选**：浏览器里帮你把课打开（「实验性：自动翻章」），播放与否由平台自己判定。默认关闭。
- ❌ **C · 不提供**：伪造观看时长、绕过验证码、自动答题、多账号并发。

平台前端弹出的「不合规操作」是**防调试**提示，不是封号，也不代表你违纪；但频繁触发确实会记录行为，所以本工具一律直连接口，不碰页面。

## 常见问题

**Q：提示「登录态失效」怎么办？**
重新点「程序内登录」或「去浏览器登录」即可，token 过期是正常的。

**Q：能刷录播网课吗？**
当前版本只覆盖「直播课（含回放）」，也就是学生空间课程页里那些直播班。录播课程不在这个接口里。

**Q：导出的 CSV 中文乱码？**
本工具导出的是 UTF-8 with BOM，Excel 能直接打开。如果用其他软件，记得选 UTF-8。

**Q：装 Python 嫌麻烦？**
用 Releases 里的 Windows 压缩包，双击即用。

## 免责声明

本项目是个人学习辅助工具，与国开实验学院官方无关。它只读取你自己的学习数据，不伪造任何学习记录。使用前请确认不违反学校的相关规定；因使用产生的任何后果由使用者自行承担。

## 开发

```bash
pip install -e ".[dev]"
python -m pytest -q
```

打包 Windows exe：

```bash
pip install pyinstaller
pyinstaller packaging/ouchn-helper.spec --noconfirm
```

## License

[MIT](LICENSE)
