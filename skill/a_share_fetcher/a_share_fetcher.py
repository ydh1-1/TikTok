"""
Skill 1B: A 股新闻搜集与初稿生成
使用 akshare 获取财联社电报，取前 6 条最新资讯，
使用 deepseek-v4-flash 生成中文初稿。
"""

import os
import urllib3
from datetime import datetime
from dotenv import load_dotenv

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage

load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")


@tool
def fetch_a_share_news(query: str = "") -> str:
    """
    获取最新 A 股新闻并生成中文初稿。
    调用 akshare 获取财联社电报，取前 6 条最新资讯，
    使用 deepseek-chat (flash) 模型对每条新闻生成约 200 字的中文摘要。
    Args:
        query: 可选的搜索关键词，留空则获取最新电报
    Returns:
        格式化后的新闻初稿，包含 6 条新闻，格式如下：
        1. [标题]
        [约200字中文描述]
    """
    try:
        import akshare as ak
        df = ak.stock_info_global_cls()

        if df is None or df.empty:
            return "未能获取到 A 股新闻数据，请稍后重试。"

        # 取前 6 条最新新闻
        top_news = df.head(6)
        # 拼接原始新闻信息供 LLM 处理
        today = datetime.now().strftime("%Y年%m月%d日")
        raw_news_text = ""
        for i, (_, row) in enumerate(top_news.iterrows(), 1):
            title = row.get("标题", "无标题")
            content = row.get("内容", "无内容")
            date = row.get("发布日期", "未知日期")
            time = row.get("发布时间", "未知时间")
            raw_news_text += (
                f"{i}. 标题: {title}\n"
                f"   日期: {date}  时间: {time}\n"
                f"   内容: {content}\n\n"
            )

        # 使用 deepseek-chat (Flash 等效) 生成初稿
        llm = init_chat_model(
            model="deepseek-v4-flash",
            model_provider="deepseek",
        )

        system_prompt = (
            f"你是一位专业的 A 股资讯编辑。当前日期是 {today}。\n"
            "请根据以下原始新闻数据，撰写 6 条 A 股资讯摘要。\n"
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

    except ImportError:
        return "错误：未安装 akshare 库，请运行 pip install akshare"
    except Exception as e:
        return f"获取 A 股新闻时出错：{str(e)}"
