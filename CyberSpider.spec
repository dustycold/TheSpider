# -*- mode: python ; coding: utf-8 -*-
"""
CyberSpider 统一打包配置（onedir 模式）

目录约定（重构后的扁平结构）：
    <root>/src/gui.py         程序入口（tkinter GUI）
    <root>/src/spiders/       爬虫实现包
    <root>/dist/CyberSpider/  构建产物，供 installer/CyberSpider.iss 打包成安装程序

所有路径基于 SPECPATH 推导，因此从任意工作目录执行 PyInstaller 均可正确构建。
"""

import os
import sys

from PyInstaller.utils.hooks import collect_submodules

SRC_DIR = os.path.join(SPECPATH, 'src')

# collect_submodules 需要能 import 到 spiders 包
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

hidden_imports = ['yaml', 'openpyxl']
hidden_imports += collect_submodules('spiders')

a = Analysis(
    [os.path.join(SRC_DIR, 'gui.py')],
    pathex=[SRC_DIR],
    binaries=[],
    datas=[],
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='CyberSpider',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='CyberSpider',
)
