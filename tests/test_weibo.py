"""
WeiboCrawler 单元测试。

需要配置 COOKIE 环境变量或 .env 文件才能执行真实 API 请求。
"""
import pytest

from mcp_server_weibo.weibo import WeiboCrawler

# 测试用常量
TEST_UID = 1749127163
TEST_FEED_ID = "5234747833844981"
DEFAULT_LIMIT = 5


def _assert_user_profile(obj, msg_prefix: str = "") -> None:
    """断言对象具有 UserProfile 基本属性。"""
    assert hasattr(obj, "id"), f"{msg_prefix}应有 id 属性"
    assert hasattr(obj, "screen_name"), f"{msg_prefix}应有 screen_name 属性"
    assert isinstance(obj.id, int), f"{msg_prefix}id 应为整数"
    assert isinstance(obj.screen_name, str), f"{msg_prefix}screen_name 应为字符串"


def _assert_feed_item(obj, msg_prefix: str = "") -> None:
    """断言对象具有 FeedItem 基本属性。"""
    assert hasattr(obj, "id"), f"{msg_prefix}应有 id 属性"
    assert hasattr(obj, "text"), f"{msg_prefix}应有 text 属性"
    assert hasattr(obj, "user"), f"{msg_prefix}应有 user 属性"
    assert isinstance(obj.id, int), f"{msg_prefix}id 应为整数"
    assert isinstance(obj.text, str), f"{msg_prefix}text 应为字符串"


class TestWeiboCrawler:
    """真实 API 测试，需配置 COOKIE。"""

    async def test_get_profile(self, crawler: WeiboCrawler) -> None:
        """测试获取用户资料。"""
        result = await crawler.get_profile(uid=TEST_UID)
        assert result is not None
        if result.id == 0:
            pytest.skip("API 返回需登录(errno -100)，Cookie 可能已过期")
        _assert_user_profile(result, "用户资料")
        assert result.id == TEST_UID
        assert len(result.screen_name) > 0

    async def test_get_feeds(self, crawler: WeiboCrawler) -> None:
        """测试获取用户动态。"""
        result = await crawler.get_feeds(uid=TEST_UID, limit=DEFAULT_LIMIT)

        assert isinstance(result, list)
        if len(result) == 0:
            pytest.skip("API 返回空数据，Cookie 可能已过期或需登录")
        _assert_feed_item(result[0], "动态")

    async def test_get_hot_feeds(self, crawler: WeiboCrawler) -> None:
        """测试获取用户热门动态。"""
        result = await crawler.get_hot_feeds(uid=TEST_UID, limit=DEFAULT_LIMIT)

        assert isinstance(result, list)
        assert len(result) <= DEFAULT_LIMIT
        if result:
            _assert_feed_item(result[0], "热门动态")

    async def test_search_users(self, crawler: WeiboCrawler) -> None:
        """测试搜索用户。"""
        result = await crawler.search_users(keyword="程序员", limit=DEFAULT_LIMIT)

        assert isinstance(result, list)
        assert len(result) <= DEFAULT_LIMIT
        if result:
            _assert_user_profile(result[0], "用户")

    async def test_get_trendings(self, crawler: WeiboCrawler) -> None:
        """测试获取热搜。"""
        result = await crawler.get_trendings(limit=10)

        assert isinstance(result, list)
        assert len(result) <= 10
        if result:
            item = result[0]
            assert hasattr(item, "id"), "热搜条目应有 id"
            assert hasattr(item, "description"), "热搜条目应有 description"
            assert hasattr(item, "trending"), "热搜条目应有 trending"
            assert isinstance(item.trending, int), "trending 应为整数"

    async def test_search_content(self, crawler: WeiboCrawler) -> None:
        """测试搜索内容。"""
        result = await crawler.search_content(keyword="python", limit=DEFAULT_LIMIT)

        assert isinstance(result, list)
        assert len(result) <= DEFAULT_LIMIT
        if result:
            _assert_feed_item(result[0], "内容")

    async def test_get_comments(self, crawler: WeiboCrawler) -> None:
        """测试获取评论。"""
        result = await crawler.get_comments(feed_id=TEST_FEED_ID, page=1)

        assert isinstance(result, list)
        if result:
            comment = result[0]
            assert hasattr(comment, "id"), "评论应有 id"
            assert hasattr(comment, "text"), "评论应有 text"
            assert hasattr(comment, "user"), "评论应有 user"
            assert isinstance(comment.id, int), "评论 id 应为整数"

    async def test_get_followers(self, crawler: WeiboCrawler) -> None:
        """测试获取关注列表。"""
        result = await crawler.get_followers(uid=TEST_UID, limit=DEFAULT_LIMIT)

        assert isinstance(result, list)
        assert len(result) <= DEFAULT_LIMIT
        if result:
            _assert_user_profile(result[0], "关注用户")

    async def test_get_fans(self, crawler: WeiboCrawler) -> None:
        """测试获取粉丝列表。"""
        result = await crawler.get_fans(uid=TEST_UID, limit=DEFAULT_LIMIT)

        assert isinstance(result, list)
        assert len(result) <= DEFAULT_LIMIT
        if result:
            _assert_user_profile(result[0], "粉丝")

    async def test_search_topics(self, crawler: WeiboCrawler) -> None:
        """测试搜索话题。"""
        result = await crawler.search_topics(keyword="编程", limit=DEFAULT_LIMIT)

        assert isinstance(result, list)
        assert len(result) <= DEFAULT_LIMIT
        if result:
            topic = result[0]
            assert hasattr(topic, "title"), "话题应有 title 属性"
            assert hasattr(topic, "url"), "话题应有 url 属性"
            assert isinstance(topic.title, str), "话题 title 应为字符串"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
