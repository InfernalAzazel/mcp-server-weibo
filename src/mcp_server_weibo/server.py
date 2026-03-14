from fastmcp import FastMCP
from mcp_server_weibo.weibo import WeiboCrawler
from typing import Annotated, Optional
from pydantic import Field
from pathlib import Path
import os
from fastmcp.dependencies import Depends
import typer

mcp = FastMCP("Weibo")


@mcp.tool()
async def search_users(
    keyword: Annotated[str, Field(description="搜索关键词")], 
    limit: Annotated[int, Field(description="返回用户数量上限，默认 5", default=5)] = 5,
    page: Annotated[int, Field(description="分页页码，默认 1", default=1)] = 1,
    crawler: WeiboCrawler = Depends(WeiboCrawler),
    ) -> list[dict]:
    """
    根据关键词搜索微博用户。
        
    返回:
        list[dict]: 包含用户信息的字典列表
    """
    return await crawler.search_users(keyword, limit, page)

@mcp.tool()
async def get_profile(
    uid: Annotated[int, Field(description="微博用户唯一标识")],
    crawler: WeiboCrawler = Depends(WeiboCrawler),
    ) -> dict:
    """
    获取微博用户资料信息。

    返回:
        dict: 包含用户资料信息的字典
    """
    return await crawler.get_profile(uid)

@mcp.tool()
async def get_feeds(
    uid: Annotated[int, Field(description="微博用户唯一标识")], 
    limit: Annotated[int, Field(description="返回动态数量上限，默认 15", default=15)] = 15,
    crawler: WeiboCrawler = Depends(WeiboCrawler),
    ) -> list[dict]:
    """
    获取微博用户动态。
        
    返回:
        list[dict]: 包含动态信息的字典列表
    """
    return await crawler.get_feeds(str(uid), limit)

@mcp.tool()
async def get_hot_feeds(
    uid: Annotated[int, Field(description="微博用户唯一标识")], 
    limit: Annotated[int, Field(description="返回动态数量上限，默认 15", default=15)] = 15,
    crawler: WeiboCrawler = Depends(WeiboCrawler),
    ) -> list[dict]:
    """
    获取微博用户热门动态。
        
    返回:
        list[dict]: 包含热门动态信息的字典列表
    """
    return await crawler.get_hot_feeds(uid, limit)

@mcp.tool()
async def get_trendings(
    limit: Annotated[int, Field(description="返回热搜条目数量上限，默认 15", default=15)] = 15,
    crawler: WeiboCrawler = Depends(WeiboCrawler),
    ) -> list[dict]:
    """
    获取当前微博热搜话题。
        
    返回:
        list[dict]: 包含热搜条目的字典列表
    """
    return await crawler.get_trendings(limit)

@mcp.tool()
async def search_content(
    keyword: Annotated[str, Field(description="搜索关键词")], 
    limit: Annotated[int, Field(description="返回结果数量上限，默认 15", default=15)] = 15, 
    page: Annotated[int, Field(description="分页页码，默认 1", default=1)] = 1,
    crawler: WeiboCrawler = Depends(WeiboCrawler),
    ) -> list[dict]:
    """
    根据关键词搜索微博内容。
        
    返回:
        list[dict]: 包含搜索结果的字典列表
    """
    return await crawler.search_content(keyword, limit, page)

@mcp.tool
async def search_topics(
    keyword: Annotated[str, Field(description="搜索关键词")], 
    limit: Annotated[int, Field(description="返回结果数量上限，默认 15", default=15)] = 15, 
    page: Annotated[int, Field(description="分页页码，默认 1", default=1)] = 1,
    crawler: WeiboCrawler = Depends(WeiboCrawler),
) -> list[dict]:
    """
    根据关键词搜索微博话题。
        
    返回:
        list[dict]: 包含搜索结果的字典列表
    """
    return await crawler.search_topics(keyword, limit, page)

@mcp.tool()
async def get_followers(
    uid: Annotated[int, Field(description="微博用户唯一标识")], 
    limit: Annotated[int, Field(description="返回关注数量上限，默认 15", default=15)] = 15,
    page: Annotated[int, Field(description="分页页码，默认 1", default=1)] = 1,
    crawler: WeiboCrawler = Depends(WeiboCrawler),
    ) -> list[dict]:
    """
    获取微博用户关注列表。
        
    返回:
        list[dict]: 包含关注信息的字典列表
    """
    return await crawler.get_followers(uid, limit, page)

@mcp.tool()
async def get_fans(
    uid: Annotated[int, Field(description="微博用户唯一标识")], 
    limit: Annotated[int, Field(description="返回粉丝数量上限，默认 15", default=15)] = 15,
    page: Annotated[int, Field(description="分页页码，默认 1", default=1)] = 1,
    crawler: WeiboCrawler = Depends(WeiboCrawler),
    ) -> list[dict]:
    """
    获取微博用户粉丝列表。
        
    返回:
        list[dict]: 包含粉丝信息的字典列表
    """
    return await crawler.get_fans(uid, limit, page)

@mcp.tool()
async def get_comments(
    feed_id: Annotated[int, Field(description="微博帖子唯一标识")], 
    page: Annotated[int, Field(description="分页页码，默认 1", default=1)] = 1,
    crawler: WeiboCrawler = Depends(WeiboCrawler),
    ) -> list[dict]:
    """
    获取指定微博帖子的评论。
        
    返回:
        list[dict]: 包含评论信息的字典列表
    """
    return await crawler.get_comments(feed_id, page)


app = typer.Typer(name="mcp-server-weibo", help="微博 MCP 服务器")


@app.callback(invoke_without_command=True)
def main(
    cookie: Optional[str] = typer.Option(None, "--cookie", "-c", help="微博 Cookie 字符串，将保存到 .env 文件"),
    mode: str = typer.Argument("stdio", help="运行模式：stdio 或 http"),
) -> None:
    if cookie:
        env_file = Path(__file__).resolve().parent / ".env"
        env_file.write_text(f"COOKIE={cookie}\n")
        typer.echo(f"Cookie 已保存到 {env_file}")
        raise typer.Exit(0)
    if mode not in ("stdio", "http"):
        typer.echo(f"无效的运行模式: {mode}，请使用 stdio 或 http", err=True)
        raise typer.Exit(1)
    if mode == "http":
        port = int(os.environ.get("PORT", 4200))
        mcp.run(transport="streamable-http", host="0.0.0.0", port=port)
    else:
        mcp.run(transport="stdio")

if __name__ == "__main__":
    app()
