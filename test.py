import asyncio
import re
from typing import Union
from urllib.parse import urlencode
import httpx
import logging
import os
from http.cookies import SimpleCookie
from dotenv import load_dotenv, find_dotenv
from glom import glom, Coalesce, SKIP, Path
from mcp_server_weibo.schemas import CommentItem, FeedItem, TopicItem, TrendingItem, UserProfile


class WeiboCrawler:
    """微博数据爬虫，封装 m.weibo.cn 接口请求。"""
    HEADERS = {
        "Content-Type": "application/json", 
        "Referer": "https://m.weibo.cn/",
        "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15"
    }
    # API 地址模板
    PROFILE_URL = "https://m.weibo.cn/api/container/getIndex?type=uid&value={userId}"
    FEEDS_URL = "https://m.weibo.cn/api/container/getIndex?type=uid&value={userId}&containerid={containerId}&since_id={sinceId}"
    SEARCH_URL = "https://m.weibo.cn/api/container/getIndex"
    COMMENTS_URL = "https://m.weibo.cn/api/comments/show?id={feed_id}&page={page}"

    def __init__(self):
        load_dotenv(find_dotenv())
        self.logger = logging.getLogger(__name__)
        self.cookies = {k: m.value for k, m in SimpleCookie(os.environ.get("COOKIE", "")).items()}
        self.client = httpx.AsyncClient(trust_env=False, follow_redirects=True, headers=self.HEADERS, cookies=self.cookies)

    async def search_users(self, keyword: str, limit: int = 5, page: int = 1) -> list[UserProfile]:
        """根据关键词搜索用户，返回 UserProfile 列表。"""
        params = {"containerid": f"100103type=3&q={keyword}", "page_type": "searchall", "page": page}
        r = await self.client.get(f"{self.SEARCH_URL}?{urlencode(params)}",)
        r.raise_for_status()
        data = r.json()
        card_groups = glom(data, ("data.cards", [Coalesce("card_group", default=SKIP)]))
        items = [x for group in card_groups for x in group if x.get("user")][:limit]
        users = [
            UserProfile(
                id=u.get("id", 0),
                screen_name=u.get("screen_name", ""),
                profile_image_url=u.get("profile_image_url", ""),
                profile_url=u.get("profile_url", ""),
                description=u.get("description", ""),
                follow_count=u.get("follow_count", 0),
                followers_count=str(u.get("followers_count") or ""),
                avatar_hd=u.get("avatar_hd", ""),
                verified=u.get("verified", False),
                verified_reason=u.get("verified_reason", ""),
                gender=u.get("gender", ""),
            )
            for x in items
            for u in [x["user"]]
        ]
        return users
    
    async def get_trendings(self, limit: int = 15) -> list[TrendingItem]:
        """获取微博热搜榜"""
        params = {"containerid": "106003type=25&t=3&disable_hot=1&filter_type=realtimehot"}
        r = await self.client.get(f"{self.SEARCH_URL}?{urlencode(params)}")
        r.raise_for_status() 
        data = r.json()
        card_groups = glom(data, ("data.cards", ["card_group"]), default=[])
        items = [x for group in card_groups for x in group if x.get("desc")][:limit]
        trending_items = [
                TrendingItem(
                    id=i,
                    trending=int(next(iter(re.findall(r"\d+", str(x.get("desc_extr") or "0"))), "0")),
                    description=x.get("desc", ""),
                    url=x.get("scheme", "")
                )
                for i, x in enumerate(items)
        ]
        return trending_items

    async def search_topics(self, keyword: str, limit: int = 15, page: int = 1) -> list[TopicItem]:
        """搜索微博话题。"""
        params = {"containerid": f"100103type=38&q={keyword}", "page_type": "searchall", "page": page}
        r = await self.client.get(f"{self.SEARCH_URL}?{urlencode(params)}",)
        r.raise_for_status() 
        data = r.json()
        card_groups = glom(data, ("data.cards", ["card_group"]), default=[])
        items = [x for group in card_groups for x in group if x.get("title_sub")][:limit]
        topic_items = [
            TopicItem(
                id=i,
                title=x.get("title_sub", ""),
                desc1=x.get("desc1", ""),
                desc2=x.get("desc2", ""),
                url=x.get("scheme", "")
            )
            for i, x in enumerate(items)
        ]
        return topic_items

    async def search_content(self, keyword: str, limit: int = 15, page: int = 1) -> list[FeedItem]:
        """搜索微博内容（帖子），使用 glom 提取 mblog 并转为 FeedItem。"""
        out, p = [], page
        while len(out) < limit:
            params = {"containerid": f"100103type=1&q={keyword}", "page_type": "searchall", "page": p}
            r = await self.client.get(f"{self.SEARCH_URL}?{urlencode(params)}")
            r.raise_for_status()
            d = r.json()
            # glom 提取 mblog：1) 直接从 card.mblog  2) 从 card.card_group[].mblog
            mb_from_cards = glom(d, ("data.cards", [Coalesce("mblog", default=SKIP)]))
            card_groups = glom(d, ("data.cards", [Coalesce("card_group", default=SKIP)]))
            mb_from_groups = [x["mblog"] for group in card_groups for x in group if x.get("card_type") == 9 and x.get("mblog")]
            mblogs = mb_from_cards + mb_from_groups
            for m in mblogs:
                if len(out) >= limit:
                    break
                out.append(self._feed(m))
            cardlist_info = glom(d, "data.cardlistInfo", default={})
            if not cardlist_info.get("page") or str(cardlist_info.get("page")) == "1":
                break
            p += 1
        return out[:limit]
    
    async def get_profile(self, uid: Union[str, int]) -> UserProfile:
        """获取用户资料"""
        r = await self.client.get(self.PROFILE_URL.format(userId=str(uid)))
        r.raise_for_status()
        data = r.json()
        user_info = glom(data, "data.userInfo", default={})
        user = UserProfile(
            id=user_info.get("id", 0),
            screen_name=user_info.get("screen_name", ""),
            profile_image_url=user_info.get("profile_image_url", ""),
            profile_url=user_info.get("profile_url", ""),
            description=user_info.get("description", ""),
            follow_count=user_info.get("follow_count", 0),
            followers_count=user_info.get("followers_count", ""),
            avatar_hd=user_info.get("avatar_hd", ""),
            verified=user_info.get("verified", False),
            verified_reason=user_info.get("verified_reason", ""),
            gender=user_info.get("gender", ""),
        )
        return user

    async def get_feeds(self, uid: Union[str, int], limit=15) -> list[FeedItem]:
        """获取用户微博动态"""
        r = await self.client.get(self.PROFILE_URL.format(userId=str(uid)))
        r.raise_for_status()
        data = r.json()
        tabs = glom(data, "data.tabsInfo.tabs", default=[])
        cid = next((t.get("containerid") for t in tabs if t.get("tabKey") == "weibo"), None)
        if not cid:
            return []
        feeds, since = [], ""
        while len(feeds) < limit:
            url = self.FEEDS_URL.format(userId=str(uid), containerId=cid, sinceId=since)
            r = await self.client.get(url, headers=self.HEADERS, cookies=self.cookies)
            r.raise_for_status()
            d = r.json()
            mblogs = glom(d, ("data.cards", [Coalesce("mblog", default=SKIP)]))
            feeds.extend(self._feed(m) for m in mblogs)
            since = glom(d, "data.cardlistInfo.since_id", default="") or ""
            if not since:
                break
        return feeds[:limit]

    async def get_hot_feeds(self, uid: Union[str, int], limit=15) -> list[FeedItem]:
        """获取用户热门动态"""
        params = {"containerid": f"231002{uid}_-_HOTMBLOG", "type": "uid", "value": uid}
        r = await self.client.get(f"{self.SEARCH_URL}?{urlencode(params)}")
        r.raise_for_status()
        data = r.json()
        mblogs = glom(data, ("data.cards", [Coalesce("mblog", default=SKIP)]))[:limit]
        feeds = [self._feed(m) for m in mblogs]
        return feeds

    async def get_followers(self, uid: Union[str, int], limit=15, page=1) -> list[UserProfile]:
        """获取关注列表。"""
        users = await self._user_list(f"231051_-_followers_-_{uid}", limit, page)
        return users
    
    async def get_fans(self, uid: Union[str, int], limit=15, page=1) -> list[UserProfile]:
        """获取粉丝列表。"""
        users = await self._user_list(f"231051_-_fans_-_{uid}", limit, page)
        return users
    
    async def get_comments(self, feed_id: Union[str, int], page=1) -> list[CommentItem]:
        """获取微博评论，使用 glom 提取 data.data。"""
        r = await self.client.get(self.COMMENTS_URL.format(feed_id=feed_id, page=page))
        r.raise_for_status()
        data = r.json()
        items = glom(data, "data.data", default=[])
        comments = [
            CommentItem(
                id=x.get("id"),
                text=x.get("text", ""),
                created_at=x.get("created_at", ""),
                user=UserProfile(
                    id=x.get("user", {}).get("id", 0), 
                    screen_name=x.get("user", {}).get("screen_name", ""), 
                    profile_image_url=x.get("user", {}).get("profile_image_url", ""), 
                    profile_url=x.get("user", {}).get("profile_url", ""), 
                    description=x.get("user", {}).get("description", ""), 
                    follow_count=x.get("user", {}).get("follow_count", 0), 
                    followers_count=str(x.get("user", {}).get("followers_count") or ""), 
                    avatar_hd=x.get("user", {}).get("avatar_hd", ""), 
                    verified=x.get("user", {}).get("verified", False), 
                    verified_reason=x.get("user", {}).get("verified_reason", ""), 
                    gender=x.get("user", {}).get("gender", "")
                ),
                source=x.get("source", ""),
                reply_id=x.get("reply_id"),
                reply_text=x.get("reply_text", ""),
            )
            for x in items
        ]
        return comments

    async def _user_list(self, cid: str, limit: int, page: int) -> list[UserProfile]:
        """从 container 获取用户列表，供 get_followers / get_fans 复用"""
        params = {"containerid": cid, "page": page}
        r = await self.client.get(f"{self.SEARCH_URL}?{urlencode(params)}")
        r.raise_for_status()
        data = r.json()
        group = glom(data, Path("data", "cards", -1, "card_group"), default=[])
        items = [x for x in group if x.get("user")][:limit]
        return [
            UserProfile(
                id=u.get("id", 0),
                screen_name=u.get("screen_name", ""),
                profile_image_url=u.get("profile_image_url", ""),
                profile_url=u.get("profile_url", ""),
                description=u.get("description", ""),
                follow_count=u.get("follow_count", 0),
                followers_count=str(u.get("followers_count") or ""),
                avatar_hd=u.get("avatar_hd", ""),
                verified=u.get("verified", False),
                verified_reason=u.get("verified_reason", ""),
                gender=u.get("gender", ""),
            )
            for x in items
            for u in [x["user"]]
        ]

    def _feed(self, m: dict) -> FeedItem:
        """原始 mblog dict 转 FeedItem，含图片、视频、用户信息。"""
        pics = [{"thumbnail": p["url"], "large": p.get("large", {}).get("url", "")} for p in (m.get("pics") or []) if p.get("url")]
        pi = m.get("page_info")
        videos = {}
        if pi and pi.get("type") == "video":
            if "media_info" in pi:
                mi = pi["media_info"]
                videos = {"stream_url": mi.get("stream_url", ""), "stream_url_hd": mi.get("stream_url_hd", "")}
            elif "urls" in pi:
                u = pi["urls"]
                videos = {"mp4_720p_mp4": u.get("mp4_720p_mp4", ""), "mp4_hd_mp4": u.get("mp4_hd_mp4", ""), "mp4_ld_mp4": u.get("mp4_ld_mp4", "")}
        u = m.get("user")
        user = UserProfile(
            id=u.get("id", 0), screen_name=u.get("screen_name", ""),
            profile_image_url=u.get("profile_image_url", ""), profile_url=u.get("profile_url", ""),
            description=u.get("description", ""), follow_count=u.get("follow_count", 0),
            followers_count=str(u.get("followers_count") or ""), avatar_hd=u.get("avatar_hd", ""),
            verified=u.get("verified", False), verified_reason=u.get("verified_reason", ""),
            gender=u.get("gender", ""),
            ) if u else {}
        return FeedItem(
            id=m.get("id"), 
            text=m.get("text"), 
            source=m.get("source"), created_at=m.get("created_at"),
            user=user, comments_count=m.get("comments_count", 0),
            attitudes_count=m.get("attitudes_count", 0), reposts_count=m.get("reposts_count", 0),
            raw_text=m.get("raw_text", ""), region_name=m.get("region_name", ""), pics=pics, videos=videos,
        )



async def main():
    w = WeiboCrawler()
    await w.get_trendings()
    await w.search_topics("测试话题")
    users = await w.search_users("雷军", limit=10)
    content_feeds = await w.search_content("女权", limit=10)
    user = await w.get_profile('1749127163')
    user_feeds = await w.get_feeds('1749127163', limit=10)
    hot_feeds = await w.get_hot_feeds('1749127163', limit=10)
    followers = await w.get_followers('1749127163', limit=10)
    fans = await w.get_fans('1749127163', limit=10)
    comments = await w.get_comments('5234747833844981', page=1)
    print(users)
    print(content_feeds)
    print(user)
    print(user_feeds)
    print(hot_feeds)
    print(followers)
    print(fans)
    print(comments)


if __name__ == "__main__":
    asyncio.run(main())
