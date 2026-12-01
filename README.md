# ouchn-course-helper

国家开放大学实验学院（syxy.ouchn.cn）网课进度助手：**安全登录、进度汇总、自动播放辅助**。它用真实浏览器登录你自己的账号，把每门课的真实进度整理成一张表；需要时按顺序播放已学过的视频——不伪造任何观看记录，也不替你答题。

<p align="center">
  <a href="https://github.com/AAAAyano206/ouchn-course-helper/actions/workflows/test.yml"><img alt="test" src="https://github.com/AAAAyano206/ouchn-course-helper/actions/workflows/test.yml/badge.svg"></a>
  <a href="https://github.com/AAAAyano206/ouchn-course-helper/actions/workflows/release.yml"><img alt="release" src="https://img.shields.io/github/v/release/AAAAyano206/ouchn-course-helper"></a>
  <a href="https://github.com/AAAAyano206/ouchn-course-helper/blob/main/LICENSE"><img alt="license" src="https://img.shields.io/github/license/AAAAyano206/ouchn-course-helper"></a>
</p>

> 只做自己账号的正常学习辅助。使用前请确认你所在教学点的规定，风险自负。

## 特性

- **两种登录方式**：程序内自动填表（验证码仍由你完成），或在浏览器里登录一次，登录态自动复用
- **凭证不落盘**：密码只存进系统钥匙串（Windows 凭据管理器），绝不明文写进配置或代码
- **进度汇总**：课程名、完成百分比、详情，支持导出 CSV / Markdown
- **自动播放辅助**：按顺序播放章节，遇到验证码、弹题、人脸核验就停并把控制权交还给你
- **开箱即用的 exe**：Release 里带 Windows 打包版，不用装 Python

## 安装

### Windows 一键版（推荐）

1. 到 [Releases](https://github.com/AAAAyano206/ouchn-course-helper/releases) 下载 `ouchn-course-helper-windows-x64.zip`
2. 解压到任意目录（**不要放在只读目录，也不要在压缩包里直接双击**）
3. 双击 `ouchn-course-helper.exe`

Windows 10/11 自带 Edge，程序会直接调用它，不需要额外装浏览器。

### 从源码安装

```bash
git clone git@github.com:AAAAyano206/ouchn-course-helper.git
cd ouchn-course-helper
uv venv .venv && uv pip install -e ".[dev]"
```

需要本机有 Edge 或 Chrome；没有的话先 `playwright install chromium` 装一个。

## 使用

### 图形界面

```bash
.venv/bin/python -m ouchn_helper
```

或者在 Windows 上双击 exe。

1. 在「账号」「密码」里填写，勾选「记住密码」，点 **「程序内登录」**
2. 浏览器窗口里完成滑块/验证码，登录成功后程序自动刷新课程进度
3. 课程列表显示课程名、完成百分比、详情
4. 点「导出 CSV」或「导出 Markdown」保存报告

详细步骤（含常见故障）见 [docs/使用说明.md](docs/使用说明.md)。

### 命令行

```bash
# 汇总进度并导出
ouchn-course-helper --cli --login form --export csv --output-dir ./out

# 只看登录状态
ouchn-course-helper --cli --login check

# 实验性的自动播放辅助（默认关闭，需显式开启）
ouchn-course-helper --cli --login manual --autoplay
```

## 登录方式说明

| 方式 | 做什么 | 适合谁 |
| --- | --- | --- |
| `form`（程序内登录） | 自动填用户名密码并点登录，滑块/验证码由你手动完成 | 大多数人 |
| `manual`（浏览器登录） | 打开登录页，你完全手动登录，之后复用登录态 | 不想让程序碰密码的人 |
| `check` | 只检查当前保存的登录态是否还有效 | 排查问题 |

登录态保存在本地浏览器 profile 目录里，**不会上传到任何地方**。

## 数据与隐私

| 数据 | 存放位置 | 说明 |
| --- | --- | --- |
| 密码 | 系统钥匙串（Windows 凭据管理器） | 仅在勾选「记住密码」时保存，可随时在系统设置里删除 |
| 登录态 | `%APPDATA%\ouchn-course-helper\profile\` | 浏览器 cookie，删掉即退出登录 |
| 设置 | `%APPDATA%\ouchn-course-helper\settings.json` | 不含密码 |
| 页面快照 | `%APPDATA%\ouchn-course-helper\dump\` | 仅在解析失败时生成，用于排查问题 |

本工具没有服务器，不会上传任何学习数据。想彻底清理，删掉 `%APPDATA%\ouchn-course-helper` 整个目录即可。

## 常见问题

**打开就闪退 / 没有窗口？**
看 `%APPDATA%\ouchn-course-helper-crash.log`。

**提示找不到浏览器？**
装一个 [Microsoft Edge](https://www.microsoft.com/edge)，或在命令行用 `--channel chrome` 指定 Chrome。

**登录成功但课程列表是空的？**
平台改版了。把 `%APPDATA%\ouchn-course-helper\dump\` 里最新的文件发到 issue，我会更新解析规则。

**自动播放会不会被判违规？**
不会伪造进度，播放速度保持正常，遇到验证就停。但平台规则以你所在教学点为准，用之前先确认。

## 开发

```bash
uv venv .venv && uv pip install -e ".[dev]"
.venv/bin/python -m pytest -q
```

打包 Windows exe 由 `release.yml` 在 `windows-latest` 上完成（PyInstaller，onedir 模式）。

## 发版

1. 改 `pyproject.toml` 和 `ouchn_helper/__init__.py` 的版本号
2. 在 `CHANGELOG.md` 里加一段 `## vX.Y.Z — 日期`
3. 提交并推送 main，然后打 tag：

```bash
git tag -a v0.2.0 -m "v0.2.0" && git push origin v0.2.0
```

`release.yml` 会校验 tag 与版本号一致，跑测试，构建 wheel/sdist 与 Windows exe，并创建 Release。

## License

MIT，见 [LICENSE](LICENSE)。
