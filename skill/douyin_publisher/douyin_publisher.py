"""
Skill 4: 抖音发布器
将已生成的 douyin_post.png 图片自动发布到抖音创作者中心。
调用 login_publish_douyin.py 中的 publish_to_douyin 函数，不改变其内部逻辑。
"""

import os
import sys
from typing import Optional

# 确保能 import 项目根目录下的 login_publish_douyin
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from langchain_core.tools import tool


@tool
def publish_douyin(image_path: str = "", title: str = "", selector_overrides: Optional[dict] = None) -> str:
    """
    将图片发布到抖音创作者中心。

    内部调用 login_publish_douyin.publish_to_douyin() 执行完整发布流程：
    登录检测 → 点击发布图文 → 上传图片 → 填写标题 → 选择音乐 → 发布。
    音乐选择部分需要人工介入，脚本自动检测完成状态后继续。

    Args:
        image_path: 图片路径，默认为当前目录下的 douyin_post.png
        title: 作品标题，默认为 "今日美股重点资讯盘点 #美股 #财经"
        selector_overrides: 可选的覆盖选择器 dict（由错误恢复循环提供）

    Returns:
        发布结果描述字符串，成功时包含确认信息，失败时包含错误描述和截图路径
        格式："发布成功！..." 或 "发布失败：... | SCREENSHOT: <path>"
    """
    from login_publish_douyin import publish_to_douyin

    if not image_path:
        image_path = os.path.join(os.path.dirname(__file__), "../..", "douyin_post.png")
    if not title:
        title = "今日美股重点资讯盘点 #美股 #财经"

    if not os.path.exists(image_path):
        return f"错误：图片不存在 - {image_path}"

    try:
        result = publish_to_douyin(image_path, title, selector_overrides)
        if result["success"]:
            return "发布成功！图片已发布到抖音创作者中心。"
        else:
            screenshot = result.get("screenshot", "") or ""
            return f"发布失败：{result['message']} | SCREENSHOT: {screenshot}"
    except Exception as e:
        return f"发布失败：{str(e)}"
