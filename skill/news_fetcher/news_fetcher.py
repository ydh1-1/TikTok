"""
Skill 1: 新闻搜集与初稿生成
调用 Finnhub API 获取最新美股新闻，提取前 6 条最具热度的新闻，
使用 deepseek-v4-flash 生成中文初稿。
"""

import os
import requests
import urllib3
from datetime import datetime
from dotenv import load_dotenv

# 禁用 SSL 警告（企业网络环境兼容）
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage

load_dotenv()

FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_API_BASE")
NEWS_URL = "https://finnhub.io/api/v1/news"


@tool
def fetch_and_draft_news(query: str = "") -> str:
    """
    获取最新美股新闻并生成中文初稿。

    调用 Finnhub API 获取 general 分类新闻，取前 6 条最新资讯，
    使用 deepseek-chat (flash) 模型对每条新闻生成约 200 字的中文摘要。

    Args:
        query: 可选的搜索关键词，留空则获取 general 分类新闻

    Returns:
        格式化后的新闻初稿，包含 6 条新闻，格式如下：
        1. [标题]
        [约200字中文描述]
    """
    try:
        # 调用 Finnhub API
        params = {"category": "general", "token": FINNHUB_API_KEY}
        resp = requests.get(NEWS_URL, params=params, timeout=15, verify=False)
        resp.raise_for_status()
        all_news = resp.json()

        if not all_news:
            return "未能获取到新闻数据，请检查 API Key 或稍后重试。"

        # 取前 6 条最新新闻
        top_news = all_news[:6]

        # 拼接原始新闻信息供 LLM 处理
        raw_news_text = ""
        for i, news in enumerate(top_news, 1):
            headline = news.get("headline", "无标题")
            summary = news.get("summary", "无摘要")
            source = news.get("source", "未知来源")
            ts = news.get("datetime", 0)
            dt = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M") if ts else "未知时间"
            raw_news_text += (
                f"{i}. 标题: {headline}\n"
                f"   来源: {source}  时间: {dt}\n"
                f"   摘要: {summary}\n\n"
            )

        # 使用 deepseek-chat (Flash 等效) 生成初稿
        today = datetime.now().strftime("%Y年%m月%d日")
        llm = init_chat_model(
            model="deepseek-v4-flash",
            model_provider="deepseek",
        )

        system_prompt = (
            f"你是一位专业的美股资讯编辑。当前日期是 {today}。\n"
            "请根据以下原始新闻数据，撰写 6 条美股资讯摘要。\n"
            "要求：\n"
            "1. 每条新闻以 'N. [中文标题]' 开头（N 为 1-6），标题需提炼核心信息\n"
            "2. 标题下一行紧跟约 200 字的中文描述，突出关键数据和影响\n"
            "3. 保留原文中的关键数字、百分比、公司名称和股票代码\n"
            "4. 语言专业、简洁、流畅，符合财经资讯风格\n"
            "5. 严格按照以下格式输出，不要添加额外内容：\n\n"
            "1. [标题]\n[约200字描述]\n\n"
            "2. [标题]\n[约200字描述]\n\n"
            "..."
        )

        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"原始新闻数据：\n\n{raw_news_text}")
        ])

        return response.content

    except requests.exceptions.Timeout:
        return "API 请求超时，请检查网络后重试。"
    except requests.exceptions.RequestException as e:
        return f"API 请求失败：{str(e)}"
    except Exception as e:
        return f"处理新闻时出错：{str(e)}"
