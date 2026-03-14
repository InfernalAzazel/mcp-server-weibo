"""
server.py 单元测试。

测试 Typer CLI、MCP 工具注册及 Cookie 保存逻辑。
"""
import pytest
from pathlib import Path
from unittest.mock import patch
from typer.testing import CliRunner

from mcp_server_weibo.server import app, mcp

# 期望注册的 MCP 工具列表
EXPECTED_TOOLS = [
    "search_users",
    "get_profile",
    "get_feeds",
    "get_hot_feeds",
    "get_trendings",
    "search_content",
    "search_topics",
    "get_followers",
    "get_fans",
    "get_comments",
]

runner = CliRunner()


def _fake_path_for(tmp_path):
    """构造用于 monkeypatch 的 FakePath，使 server 将 .env 写入 tmp_path。"""

    class FakePath:
        def __init__(self, parent):
            self.parent = parent

        def resolve(self):
            return self

        def __truediv__(self, other):
            return self.parent / other

    return lambda x: FakePath(tmp_path)


class TestServerCli:
    """Typer CLI 参数与行为测试。"""

    def test_cookie_and_http_mode_together(self, tmp_path, monkeypatch):
        """--cookie 与 http 模式可同时指定。"""
        from mcp_server_weibo import server

        monkeypatch.setattr(server, "Path", _fake_path_for(tmp_path))
        result = runner.invoke(app, ["--cookie", "my_cookie", "http"])
        assert result.exit_code == 0
        assert (tmp_path / ".env").exists()
        assert (tmp_path / ".env").read_text() == "COOKIE=my_cookie\n"

    def test_default_mode_is_stdio(self):
        """默认模式为 stdio。"""
        # 不传参数时，main 会尝试启动 stdio 模式（会阻塞，需 mock mcp.run）
        with patch.object(mcp, "run"):
            result = runner.invoke(app, [])
        assert result.exit_code == 0

    def test_http_mode_invokes_run(self):
        """http 模式会调用 mcp.run。"""
        with patch.object(mcp, "run") as mock_run:
            runner.invoke(app, ["http"])
        mock_run.assert_called_once()
        call_kw = mock_run.call_args[1]
        assert call_kw.get("transport") == "streamable-http"

    def test_invalid_mode_exits_with_error(self):
        """无效模式返回非零退出码。"""
        result = runner.invoke(app, ["invalid"])
        assert result.exit_code == 1
        assert "无效" in result.output


class TestServerTools:
    """MCP 工具注册测试。"""

    @pytest.mark.asyncio
    async def test_all_tools_registered(self):
        """所有预期工具均已注册。"""
        tools = await mcp.list_tools()
        registered = [t.name for t in tools]
        for name in EXPECTED_TOOLS:
            assert name in registered, f"工具 {name} 未注册"


class TestCookieEnvFile:
    """Cookie 保存到 .env 文件测试。"""

    def test_cookie_option_saves_to_env_file(self, tmp_path, monkeypatch):
        """--cookie 将内容写入 .env 文件。"""
        from mcp_server_weibo import server

        monkeypatch.setattr(server, "Path", _fake_path_for(tmp_path))
        result = runner.invoke(app, ["--cookie", "test_cookie_value"])
        assert result.exit_code == 0
        assert (tmp_path / ".env").exists()
        assert (tmp_path / ".env").read_text() == "COOKIE=test_cookie_value\n"
