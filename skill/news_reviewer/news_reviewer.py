"""
Skill 2: 新闻审查与修正
接收 Skill 1 (news_fetcher) 的输出，使用 deepseek-reasoner (Pro) 进行严格审查。
审查标准：字数达标、重点突出、实时性、语言逻辑、格式正确。
有瑕疵直接在内部修正，输出完美版本。
同时从四种风格中随机选择一种，生成一个吸引人的创意标题。
"""

import os
from datetime import datetime
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage

load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_API_BASE")


@tool
def review_news_draft(draft: str) -> str:
    """
    审查并修正新闻初稿，确保质量达标后输出最终版本，同时生成创意标题。

    审查标准：
    - 字数达标：每条新闻描述约 200 字
    - 重点突出：抓住新闻核心，包含关键数据
    - 实时性：新闻时间符合当前日期
    - 语言逻辑：语句通顺，术语正确
    - 格式正确：'N. [标题]\\n[描述]'

    Args:
        draft: Skill 1 (news_fetcher) 生成的新闻初稿

    Returns:
        包含创意标题和审查后新闻文本的完整输出，
        格式：第一行 = [TITLE]创意标题 #Tag[/TITLE]，之后是审查修正后的新闻内容
    """
    if not draft or len(draft.strip()) < 10:
        return "错误：输入的新闻初稿内容为空或过短，无法审查。"

    try:
        today = datetime.now().strftime("%Y年%m月%d日")
        llm = init_chat_model(
            model="deepseek-v4-pro",
            model_provider="deepseek",
        )

        system_prompt = (
            f"你是一位资深财经资讯编辑，同时也是一位顶级抖音内容创作者。当前日期是 {today}。\n\n"
            "你的任务分为两部分：\n\n"
            "【第一部分：生成创意标题】\n"
            "请从以下四种风格中，凭直觉随机选择一种（不要固定某一种，每次做出不同选择），"
            "为今天这组新闻生成一个吸引眼球的抖音标题并附带 2 个热门 Tag，标题+Tag 总共不超过 20 字（Tag 也计入）：\n\n"
            "1. 【数据震惊体】：强调新闻中的核心数字，用数据冲击感官\n"
            "   例：单日暴涨200%！这只股发生了什么？\n"
            "2. 【悬念发问体】：提出一个引人深思的问题，勾起好奇心\n"
            "   例：全线飘绿，谁在悄悄抄底？\n"
            "3. 【专业盘点体】：冷静客观的总结，凸显专业度\n"
            "   例：5月12日A股要闻速递与走向解析\n"
            "4. 【情绪共鸣体】：站在散户视角抒发感慨，引发共情\n"
            "   例：今天这行情，多少人睡不着了…\n\n"
            "标题要求：简练有力，标题+Tag 总共不超过 20 字（含空格和 #）。Tag 2 个即可，与标题之间不留空格。\n"
	            "例如：'暴涨200%！#A股 #财经'（14字）。\n\n"
            "【第二部分：审查修正新闻内容】\n"
            "审查标准：\n"
            f"1. 字数达标：每条正文描述约 200 字（±30 字可接受）\n"
            "2. 重点突出：正文须抓住新闻核心，包含关键数据和影响分析\n"
            f"3. 实时性：确认新闻时间符合当前日期（{today}），若明显错误则修正\n"
            "4. 语言逻辑：语句通顺、逻辑清晰，专业术语使用正确\n"
            "5. 格式排版（核心重点）：必须严格分离【标题】与【正文】！\n"
            "   - 第一行必须是精简提炼的标题（建议不超过25个字）。\n"
            "   - 必须强制使用 Markdown 的三级标题和加粗语法，严格按此格式写：'### **1. 标题内容**'"
            "（注意：序号必须按 1 到 6 顺序递增）。\n"
            "   - 标题与正文之间，必须使用双换行符（\\n\\n）隔开，确保独立成段。\n"
            "   - 正文部分直接顶格写纯文本，绝对禁止把正文的开头第一句话（如'据报道'）粘连进标题里！\n"
            "处理方法：\n"
            "- 如有瑕疵，直接修正后输出完整版本\n"
            "- 如果内容已完美，直接原样输出\n"
            "- 不要输出审查意见、修改说明或引导语\n\n"
            "【输出格式】\n"
            "第一行：[TITLE]你的创意标题 #Tag1 #Tag2[/TITLE]\n"
            "空一行\n"
            "然后紧接着输出审查后的新闻内容（### **1. ...** 格式）\n"
            "不要输出任何其他内容。"
        )

        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"待审查的新闻初稿：\n\n{draft}")
        ])

        return response.content

    except Exception as e:
        return f"审查新闻时出错：{str(e)}"
