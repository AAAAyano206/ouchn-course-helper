# ouchn-course-helper

<p align="center">
  <a href="https://github.com/AAAAyano206/ouchn-course-helper/actions/workflows/test.yml"><img alt="test" src="https://github.com/AAAAyano206/ouchn-course-helper/actions/workflows/test.yml/badge.svg"></a>
  <a href="https://github.com/AAAAyano206/ouchn-course-helper/releases"><img alt="release" src="https://img.shields.io/github/v/release/AAAAyano206/ouchn-course-helper"></a>
</p>

国家开放大学实验学院网课进度助手：安全登录、进度汇总、自动播放辅助

## 安装

```bash
pipx install "git+https://github.com/AAAAyano206/ouchn-course-helper"
# 或者用 uv
uv tool install "git+https://github.com/AAAAyano206/ouchn-course-helper"
```

## 用法

```bash
ouchn-course-helper --version
```

（在这里写真正的用法示例：输入、输出、常用参数。）

## 开发

```bash
uv venv .venv && uv pip install -e ".[dev]"
.venv/bin/python -m pytest -q
```

## 发版

1. 改 `pyproject.toml` 和 `ouchn_helper/__init__.py` 的版本号
2. 在 `CHANGELOG.md` 里加一段 `## vX.Y.Z — 日期`
3. 提交并推送 main，然后打 tag：

```bash
git tag -a v0.2.0 -m "v0.2.0" && git push origin v0.2.0
```

`release.yml` 会校验 tag 与版本号一致，跑测试、构建 wheel/sdist 并创建 Release。
注意别把 tag 打在 `[skip ci]` 的 bot 提交上——GitHub 会跳过那次 push 的所有工作流。

## License

MIT
