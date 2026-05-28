"""
Skill 5: 图片视觉审查 (Image Reviewer)
使用 Kimi (Moonshot) 多模态模型对生成的抖音竖屏图片进行视觉 QA。
检查文字截断、布局错位、颜色可读性等问题，输出 PASS 或 FAIL。
"""

import base64
import os
import time
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage

load_dotenv()

QWEN_API_KEY = os.getenv("QWEN_API_KEY")
QWEN_API_BASE = os.getenv("QWEN_API_BASE", "https://api.moonshot.cn/v1")
QWEN_VISION_MODEL = os.getenv("QWEN_VISION_MODEL", "moonshot-v1-8k-vision-preview")


@tool
def review_generated_image(image_path: str) -> str:
    """
    使用 Kimi 多模态模型审查生成的抖音竖屏图片质量。

    检查项：
    - 6 条新闻是否全部完整可见（无文字截断或超出边界）
    - 布局是否正常（无元素重叠、错位）
    - 颜色对比度是否足够（深色背景 + 浅色文字）
    - 整体视觉效果是否适合发布

    Args:
        image_path: 待审查图片的完整路径

    Returns:
        "PASS: ..." 表示通过审查
        "FAIL: ..." 表示发现问题，附带具体问题列表
        "SKIP: ..." 表示跳过审查（如图片不存在）
        "ERROR: ..." 表示审查过程出错
    """
    if not image_path or not os.path.exists(image_path):
        return f"SKIP: 图片不存在或路径为空，跳过视觉审查 - {image_path}"

    try:
        with open(image_path, "rb") as f:
            img_b64 = base64.b64encode(f.read()).decode("utf-8")

        llm = ChatOpenAI(
            model=QWEN_VISION_MODEL,
            base_url=QWEN_API_BASE,
            api_key=QWEN_API_KEY,
            max_tokens=1000,
        )

        system_prompt = (
            "你是一位抖音竖屏资讯图片的视觉 QA 审查员。\n"
            "图片规格为 1080×1440 竖屏，深色金融主题，包含 6 条编号新闻。\n\n"
            "请逐一检查以下项目：\n"
            "1. **完整性**：6 条新闻是否全部可见？是否有文字被截断、裁剪或超出画面边界？\n"
            "2. **布局**：元素是否有重叠？标题和正文是否清晰分离？序号圆圈是否完整？\n"
            "3. **可读性**：深色背景上浅色文字的对比度是否足够？字体大小是否适合阅读？\n"
            "4. **整体质量**：是否适合直接发布到抖音？\n\n"
            "输出要求：\n"
            "- 如果全部合格，只输出：PASS: 图片质量合格，可用于发布。\n"
            "- 如果发现问题，输出：FAIL: 发现以下问题：\n"
            "  1. [具体问题描述]\n"
            "  2. [具体问题描述]\n"
            "  ...\n"
            "- 不要输出无关内容。"
        )

        message = HumanMessage(content=[
            {"type": "text", "text": "请审查这张抖音竖屏资讯图片的视觉质量。"},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}}
        ])

        response = None
        last_err = None
        for attempt in range(3):
            try:
                response = llm.invoke([SystemMessage(content=system_prompt), message])
                break
            except Exception as e:
                last_err = e
                if "429" in str(e) and attempt < 2:
                    wait = 3 * (attempt + 1)
                    print(f"  Kimi 过载 (429)，{wait}s 后重试...")
                    time.sleep(wait)
                    continue
                raise
        if response is None and last_err:
            raise last_err
        return response.content

    except Exception as e:
        return f"ERROR: 图片视觉审查失败：{str(e)}"
