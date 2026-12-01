# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置（onedir 模式）。

为什么用 onedir 而不是 onefile：
- onefile 每次启动都要把 100MB+ 的 Playwright driver 解压到临时目录，很慢；
- 杀毒软件对 onefile 自解压更敏感；
- onedir 可以整目录 zip 发布，用户解压后双击 exe 即可。

浏览器内核不打包：程序优先使用系统自带的 Edge / Chrome。
"""

from PyInstaller.utils.hooks import collect_all

datas = []
binaries = []
hiddenimports = []

# Playwright 的 node driver 是数据文件，必须一起收进去
pw_datas, pw_binaries, pw_hidden = collect_all("playwright")
datas += pw_datas
binaries += pw_binaries
hiddenimports += pw_hidden

# keyring 的 Windows 后端是按需加载的，不显式声明会漏
kr_datas, kr_binaries, kr_hidden = collect_all("keyring")
datas += kr_datas
binaries += kr_binaries
hiddenimports += kr_hidden
hiddenimports += ["keyring.backends.Windows"]

a = Analysis(
    ["packaging/entry.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["pytest", "setuptools", "pip"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ouchn-course-helper",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="ouchn-course-helper",
)
