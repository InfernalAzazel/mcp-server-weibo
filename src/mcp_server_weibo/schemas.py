from typing import Union
from pydantic import BaseModel, Field

class UserProfile(BaseModel):
    """
    微博用户资料信息的数据模型。
    """
    id: int = Field(description="用户唯一标识")
    screen_name: str = Field(description="用户显示名称")
    profile_image_url: str = Field(description="用户头像链接")
    profile_url: str = Field(description="用户微博主页链接")
    description: str = Field(description="用户简介")
    follow_count: int = Field(description="关注数量")
    followers_count: str = Field(description="粉丝数量（字符串）")
    avatar_hd: str = Field(description="高清头像链接")
    verified: bool = Field(description="是否已认证")
    verified_reason: str = Field(description="认证原因")
    gender: str = Field(description="用户性别")

class FeedItem(BaseModel):
    """
    单条微博动态的数据模型。
    """
    id: int = Field(description="动态唯一标识")
    text: str = Field(description="动态内容")
    source: str = Field(description="动态来源（如 App 或网页）")
    created_at: str = Field(description="动态发布时间")
    user: Union[dict, UserProfile] = Field(description="动态关联的用户信息")
    comments_count: int = Field(description="评论数")
    attitudes_count: int = Field(description="点赞数")
    reposts_count: int = Field(description="转发数")
    raw_text: str = Field(description="原始文本内容")
    region_name: str = Field(description="地域信息")
    pics: list[dict] = Field(description="动态图片列表")
    videos: dict = Field(description="动态视频信息")

class TrendingItem(BaseModel):
    """
    单条微博热搜条目的数据模型。
    """
    id: int = Field(description="热搜条目排名")
    trending: int = Field(description="热搜热度值")
    description: str = Field(description="热搜条目描述")
    url: str = Field(description="热搜条目链接")

class TopicItem(BaseModel):
    """
    微博话题的数据模型。
    """
    id: int = Field(description="话题唯一标识")
    title: str = Field(description="话题标题")
    desc1: str = Field(description="话题描述1")
    desc2: str = Field(description="话题描述2")
    url: str = Field(description="话题链接")

class CommentItem(BaseModel):
    """
    微博帖子单条评论的数据模型。
    """
    id: int = Field(description="评论唯一标识")
    text: str = Field(description="评论内容")
    created_at: str = Field(description="评论发布时间")
    source: str = Field(description="评论来源")
    user: UserProfile = Field(description="评论关联的用户信息")
    reply_id: Union[int, None] = Field(default=None, description="被回复评论的 ID")
    reply_text: str = Field(default="", description="被回复评论的内容")
