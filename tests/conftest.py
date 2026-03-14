"""
Pytest 配置与共享 fixture。
"""
import os
import sys
from pathlib import Path

import pytest
from dotenv import load_dotenv, find_dotenv

# 确保 src 在 path 中（开发时未安装包的情况）
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# 与 test.py / WeiboCrawler 一致：加载 .env
# 按优先级加载：项目根、src/mcp_server_weibo（--cookie 保存位置）、find_dotenv 查找
_root = Path(__file__).resolve().parent.parent
for env_path in (_root / ".env", _root / "src" / "mcp_server_weibo" / ".env"):
    if env_path.exists():
        load_dotenv(env_path)
load_dotenv(find_dotenv())

from mcp_server_weibo.weibo import WeiboCrawler

COOKIE_ENV = "COOKIE"


def has_cookie() -> bool:
    """检查是否已配置 Cookie。"""
    return bool(os.environ.get(COOKIE_ENV, "").strip())


@pytest.fixture
def crawler() -> WeiboCrawler:
    """WeiboCrawler 实例，需要配置 COOKIE 环境变量。"""
    if not has_cookie():
        pytest.skip(f"请设置 {COOKIE_ENV} 环境变量或配置 .env 文件")
    return WeiboCrawler()
