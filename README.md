# CyberSpider

基于 Python + tkinter 的桌面爬虫管理工具，提供可视化界面完成网页抓取、媒体资源下载、结果导出与任务管理。

> 本项目仅用于学习与技术研究，请遵守目标站点的 robots.txt 与服务条款，详见文末免责声明。

## 功能特性

- **内置爬虫**：通用网页、音乐、电影、小说四类爬虫，开箱即用
- **自定义爬取**：输入任意 URL，配置选择器与翻页规则
- **图片下载**：批量下载图片，支持格式过滤与文件校验
- **断点续爬**：抓取状态持久化到本地，中断后可恢复
- **多格式导出**：CSV / JSON / TXT / XLSX / XML / Markdown / JSONL / HTML / YAML / TSV
- **任务历史**：记录每次任务的目标、状态、数据量与耗时，支持搜索与统计
- **代理支持**：HTTP / HTTPS / SOCKS 代理配置与连通性测试
- **基础反爬应对**：随机 User-Agent、失败重试、请求延迟

界面预览见 [docs/gui-mockup.html](docs/gui-mockup.html)。

## 环境要求

- Python 3.10 及以上（已在 Python 3.13 验证）
- tkinter（Windows 官方安装包自带）
- 打包安装程序需要 Windows + PyInstaller，可选 Inno Setup 6

## 安装

```bash
pip install -r requirements.txt
```

## 运行

图形界面：

```bash
python src/gui.py
```

命令行（示例）：

```bash
python src/main.py --spider generic --url https://example.com --output csv --filename result
```

## 测试

```bash
python -m unittest discover -s tests -v
```

## 打包

```powershell
.\build.ps1 -Version 1.0.0
```

脚本会安装依赖、运行测试、使用 [CyberSpider.spec](CyberSpider.spec) 构建到 `dist\CyberSpider\`；若检测到 Inno Setup 6 则生成安装程序 `dist\installer\CyberSpider-Setup-<版本>.exe`，否则回退为便携版 zip。

## 目录结构

```
spider-V8.0/
├── src/
│   ├── gui.py                  # 程序入口（tkinter 界面）
│   ├── main.py                 # 命令行入口
│   ├── config.py               # 配置与路径
│   ├── storage.py              # 多格式导出
│   ├── spider_base.py          # 爬虫基类
│   ├── image_downloader.py     # 图片下载
│   ├── utils.py                # URL 校验等工具
│   ├── exceptions.py           # 异常定义
│   └── spiders/                # 各类爬虫实现
├── tests/                      # 单元测试与手动脚本
├── docs/                       # 界面原型
├── installer/                  # Inno Setup 脚本
├── requirements.txt
├── CyberSpider.spec            # PyInstaller 打包配置
└── build.ps1                   # 一键构建脚本
```

运行时生成的 `data/`（配置、缓存、断点状态）与 `output/`（抓取结果）已被 `.gitignore` 排除，不会进入版本库。

## 许可证

[MIT License](LICENSE)，Copyright (c) 2026 Dusty。

## 免责声明

本项目仅供学习、研究与技术交流使用。

- 使用者应自行确认抓取行为符合目标网站的服务条款、robots.txt 及所在地法律法规；
- 请勿将本项目用于抓取、传播受版权保护的内容，或用于任何商业用途；
- 请合理设置请求频率，避免对目标站点造成压力；
- 因使用本项目产生的一切后果由使用者自行承担，项目作者不承担任何责任。
