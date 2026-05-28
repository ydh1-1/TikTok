"""
Skill 6A: 错误分析器 (Error Analyzer)
使用 Kimi (Moonshot) 多模态模型分析错误截图和错误信息，输出诊断结论和修复提示。
支持浏览器截图分析和纯文本错误分析两种模式。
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
def analyze_error(error_message: str, screenshot_path: str = "", error_context: str = "") -> str:
    """
    使用 Kimi 多模态模型分析错误，输出诊断结论和修复提示。

    支持两种模式：
    1. 有截图：同时发送截图和错误文本，Kimi 识别页面状态并诊断
    2. 无截图：仅发送错误文本，Kimi 分析根因

    Args:
        error_message: 错误信息文本
        screenshot_path: 错误截图路径（可选）
        error_context: 出错节点名称，如 "fetch_us"、"skill4_publish"

    Returns:
        结构化诊断结果，包含 [DIAGNOSIS] 和 [FIX_HINTS] 两部分
    """
    try:
        llm = ChatOpenAI(
            model=QWEN_VISION_MODEL,
            base_url=QWEN_API_BASE,
            api_key=QWEN_API_KEY,
            max_tokens=1500,
        )

        system_prompt = (
            "你是一位自动化流程故障诊断专家。当前运行的是一个新闻资讯 Agent，"
            "包含以下步骤：fetch 新闻 → review 审查 → 保存 output.md → 生成抖音图片 → 发布到抖音。\n\n"
            "请分析提供的错误信息和截图，输出以下两部分：\n\n"
            "[DIAGNOSIS]\n"
            "- 用 1-2 句话描述问题的根因\n"
            "- 如果是浏览器截图，观察截图中的页面状态（按钮是否可见、文案是否变化、页面是否加载完成等）。\n"
	    "- 特别注意：抖音发布页的标题输入框 placeholder 是「添加作品描述...」，含 Tag 的标题应填入此字段。\n\n"
            "[FIX_HINTS]\n"
            "- 给出具体、可操作的修复建议\n"
            "- 如果是选择器失效，给出新的选择器建议\n"
            "- 如果是 API 错误，判断应该重试、调整参数、还是放弃\n"
            "- 如果是代码逻辑错误，指出具体需要修改的地方\n\n"
            "不要输出与诊断和修复无关的内容。"
        )

        has_screenshot = screenshot_path and os.path.exists(screenshot_path)

        if has_screenshot:
            with open(screenshot_path, "rb") as f:
                img_b64 = base64.b64encode(f.read()).decode("utf-8")

            message = HumanMessage(content=[
                {
                    "type": "text",
                    "text": (
                        f"流程在 [{error_context}] 节点出错。\n\n"
                        f"错误信息：\n{error_message}\n\n"
                        f"请结合截图分析问题根因并给出修复建议。"
                    )
                },
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}}
            ])
        else:
            message = HumanMessage(content=(
                f"流程在 [{error_context}] 节点出错。\n\n"
                f"错误信息：\n{error_message}\n\n"
                f"（本次无截图）请根据错误文本分析问题根因并给出修复建议。"
            ))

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
        return f"[DIAGNOSIS]\n错误分析器自身异常：{str(e)}\n\n[FIX_HINTS]\n请手动排查。"
