import os
import sys
import yaml


def _app_base_dir():
    """计算应用根目录。

    - 源码运行：使用本文件所在目录；
    - 打包运行（PyInstaller）：使用 exe 所在目录，避免把 data/output 写进只读的
      _internal 目录（安装到 Program Files 等受保护路径时会直接抛 PermissionError）。
    """
    if getattr(sys, 'frozen', False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


BASE_DIR = _app_base_dir()
DATA_DIR = os.path.join(BASE_DIR, 'data')
OUTPUT_DIR = os.path.join(BASE_DIR, 'output')

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

DEFAULT_CONFIG = {
    'request': {
        'timeout': 30,
        'retry_count': 3,
        'retry_delay': 2,
        'headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
    },
    'spider': {
        'max_concurrent': 5,
        'delay': 1,
        'log_level': 'INFO'
    },
    'output': {
        'format': 'csv',
        'encoding': 'utf-8'
    }
}

def load_config(config_file=None):
    if config_file and os.path.exists(config_file):
        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    return DEFAULT_CONFIG

config = load_config()
