"""
Skill 6B: 修复方案生成器 (Fix Generator)
接收 Kimi 的诊断结果，使用 DeepSeek Pro 生成结构化修复方案。
输出 JSON 格式，包含修复类型、描述和具体变更。
"""

import os
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage

load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")


@tool
def generate_fix(diagnostic: str, error_context: str = "") -> str:
    """
    根据 Kimi 的诊断结果，使用 DeepSeek Pro 生成结构化修复方案。

    Args:
        diagnostic: error_analyzer (Kimi) 输出的诊断文本
        error_context: 出错节点名称，用于确定修复类型

    Returns:
        JSON 格式的修复方案：
        {
            "fix_type": "selector" | "code" | "retry" | "manual",
            "description": "修复说明",
            "changes": { ... 具体变更 ... }
        }
    """
    if not diagnostic or len(diagnostic.strip()) < 10:
        return '{"fix_type": "manual", "description": "诊断信息不足", "changes": {}}'

    try:
        llm = init_chat_model(
            model="deepseek-v4-pro",
            model_provider="deepseek",
        )

        system_prompt = (
            "你是一位自动化修复方案生成专家。\n"
            "你会收到 Kimi 多模态模型对错误的诊断结果，你需要将其转化为结构化的修复方案。\n\n"
            "输出必须是一个纯 JSON 对象（不要包含 markdown 代码块标记），格式如下：\n"
            '{"fix_type": "<类型>", "description": "<说明>", "changes": {}}\n\n'
            "fix_type 可选值：\n"
            '- "selector"：浏览器选择器失效，changes 中给出新选择器，如 {"publish_button": "button:has-text(\'上传作品\')"}\n'
            '- "code"：代码逻辑需要修改，changes 中给出具体修改建议\n'
            '- "retry"：临时性错误（网络超时、限流等），直接重试即可，changes 中可包含重试间隔建议\n'
            '- "manual"：无法自动修复，需要人工介入，changes 中说明原因\n\n'
            "关键知识点：\n"
	            "- 抖音发布页标题输入框的 placeholder 是「添加作品描述...」，选择器为 input[type='text'][placeholder='添加作品描述...']\n"
	            "- 标题必须包含 Tag（如 #A股 #财经），填入「添加作品描述...」字段\n\n"
	            "规则：\n"
            "- 如果诊断指出 UI 元素变化（按钮文案、位置改变），fix_type 必须是 selector\n"
            "- 如果诊断指出网络/API 临时故障，fix_type 是 retry\n"
            "- 只有明确无法自动修复时才用 manual\n"
            "- changes 内容要具体可执行，不要笼统描述\n"
            "- 只输出 JSON，不要任何解释"
        )

        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=(
                f"出错节点：{error_context}\n\n"
                f"Kimi 诊断结果：\n{diagnostic}\n\n"
                f"请生成结构化修复方案。"
            ))
        ])

        # 尝试提取 JSON（去除可能的 markdown 代码块标记）
        result = response.content.strip()
        if result.startswith("```"):
            result = result.split("\n", 1)[1]
            if result.endswith("```"):
                result = result[:-3]
            elif result.endswith("```\n"):
                result = result[:-4]
            result = result.strip()
            if result.startswith("json\n"):
                result = result[5:].strip()

        return result

    except Exception as e:
        return '{"fix_type": "manual", "description": "修复方案生成失败：' + str(e).replace('"', "'") + '", "changes": {}}'
