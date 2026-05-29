"""
Skill 3: 图片生成器
将 Markdown 文本渲染为 1080×1440 的抖音竖屏图片。
使用 html2image + 系统浏览器完成截图，不调用 LLM。
每次运行时从预设色卡库中随机选取一套高级配色，避免图片千篇一律。
"""

import os
import random
import markdown
from html2image import Html2Image
from langchain_core.tools import tool

# ── 高级金融色卡库 ─────────────────────────────────────────────────

COLOR_SCHEMES = [
    {
        "name": "深夜藏青",
        "bg_start": "#0a0e27",
        "bg_mid": "#0d1233",
        "bg_end": "#111640",
        "h1_color": "#d4a853",
        "strong_color": "#f0c060",
        "accent_border": "#58a6ff",
        "text_color": "#e0e6f0",
        "muted_text": "#8b95a8",
        "counter_bg": "#d4a853",
        "counter_text": "#0a0e27",
        "blockquote_bg": "rgba(255,255,255,0.04)",
        "blockquote_border": "#6e7681",
        "divider_color": "rgba(212,168,83,0.5)",
    },
    {
        "name": "暗夜松绿",
        "bg_start": "#0a1a1a",
        "bg_mid": "#0d2424",
        "bg_end": "#112e2e",
        "h1_color": "#5eead4",
        "strong_color": "#99f6e4",
        "accent_border": "#2dd4bf",
        "text_color": "#ccfbf1",
        "muted_text": "#5b8a82",
        "counter_bg": "#14b8a6",
        "counter_text": "#021a17",
        "blockquote_bg": "rgba(94,234,212,0.05)",
        "blockquote_border": "#5b8a82",
        "divider_color": "rgba(94,234,212,0.4)",
    },
    {
        "name": "墨金古铜",
        "bg_start": "#1a120b",
        "bg_mid": "#241a0f",
        "bg_end": "#2e2217",
        "h1_color": "#d4a574",
        "strong_color": "#e8c49a",
        "accent_border": "#cd853f",
        "text_color": "#f5e6d3",
        "muted_text": "#9e8a78",
        "counter_bg": "#b8860b",
        "counter_text": "#1a120b",
        "blockquote_bg": "rgba(212,165,116,0.05)",
        "blockquote_border": "#8b7355",
        "divider_color": "rgba(212,165,116,0.45)",
    },
    {
        "name": "星云紫调",
        "bg_start": "#120a1e",
        "bg_mid": "#1a1030",
        "bg_end": "#221840",
        "h1_color": "#c4b5fd",
        "strong_color": "#ddd6fe",
        "accent_border": "#a78bfa",
        "text_color": "#e8e5f8",
        "muted_text": "#8b83a8",
        "counter_bg": "#7c3aed",
        "counter_text": "#ede9fe",
        "blockquote_bg": "rgba(167,139,250,0.06)",
        "blockquote_border": "#6d5c9e",
        "divider_color": "rgba(196,181,253,0.45)",
    },
    {
        "name": "深海钴蓝",
        "bg_start": "#0a1628",
        "bg_mid": "#0d1f3c",
        "bg_end": "#102a50",
        "h1_color": "#60a5fa",
        "strong_color": "#93c5fd",
        "accent_border": "#3b82f6",
        "text_color": "#dbeafe",
        "muted_text": "#6b8db8",
        "counter_bg": "#2563eb",
        "counter_text": "#dbeafe",
        "blockquote_bg": "rgba(96,165,250,0.05)",
        "blockquote_border": "#4a6fa5",
        "divider_color": "rgba(96,165,250,0.4)",
    },
    {
        "name": "石墨暗灰",
        "bg_start": "#18181b",
        "bg_mid": "#1f1f23",
        "bg_end": "#27272a",
        "h1_color": "#e4e4e7",
        "strong_color": "#fafafa",
        "accent_border": "#a1a1aa",
        "text_color": "#d4d4d8",
        "muted_text": "#71717a",
        "counter_bg": "#52525b",
        "counter_text": "#fafafa",
        "blockquote_bg": "rgba(255,255,255,0.04)",
        "blockquote_border": "#52525b",
        "divider_color": "rgba(228,228,231,0.35)",
    },
    {
        "name": "勃艮第暗红",
        "bg_start": "#1a0f14",
        "bg_mid": "#24141c",
        "bg_end": "#2e1a24",
        "h1_color": "#f87171",
        "strong_color": "#fca5a5",
        "accent_border": "#e11d48",
        "text_color": "#fce4e4",
        "muted_text": "#a8717b",
        "counter_bg": "#be123c",
        "counter_text": "#fce4e4",
        "blockquote_bg": "rgba(248,113,113,0.05)",
        "blockquote_border": "#8b4754",
        "divider_color": "rgba(248,113,113,0.4)",
    },
    {
        "name": "极夜玄金",
        "bg_start": "#0f0f0f",
        "bg_mid": "#141414",
        "bg_end": "#1a1a1a",
        "h1_color": "#fbbf24",
        "strong_color": "#fcd34d",
        "accent_border": "#d97706",
        "text_color": "#e5e5e5",
        "muted_text": "#787878",
        "counter_bg": "#d97706",
        "counter_text": "#0f0f0f",
        "blockquote_bg": "rgba(251,191,36,0.05)",
        "blockquote_border": "#5c4a1e",
        "divider_color": "rgba(251,191,36,0.45)",
    },
]


def _build_css(scheme: dict) -> str:
    """根据色卡方案生成完整的 CSS 样式表"""
    return f"""
* {{
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}}

body {{
    width: 1080px;
    background: linear-gradient(180deg, {scheme["bg_start"]} 0%, {scheme["bg_mid"]} 30%, {scheme["bg_end"]} 100%);
    color: {scheme["text_color"]};
    font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans SC", "WenQuanYi Micro Hei", sans-serif;
    font-size: 18px;
    line-height: 1.55;
    padding: 36px 50px;
}}

h1 {{
    font-size: 38px;
    font-weight: 700;
    color: {scheme["h1_color"]};
    text-align: center;
    margin: 0 0 8px 0;
    padding-bottom: 12px;
    border-bottom: 2px solid {scheme["divider_color"]};
    letter-spacing: 2px;
}}

h2 {{
    font-size: 24px;
    font-weight: 600;
    color: {scheme["accent_border"]};
    margin: 20px 0 6px 0;
    padding-left: 10px;
    border-left: 4px solid {scheme["accent_border"]};
}}

blockquote {{
    margin: 10px 0;
    padding: 8px 18px;
    border-left: 3px solid {scheme["blockquote_border"]};
    background: {scheme["blockquote_bg"]};
    border-radius: 0 6px 6px 0;
    font-size: 16px;
    color: {scheme["muted_text"]};
    font-style: italic;
}}

hr {{
    border: none;
    height: 1px;
    background: linear-gradient(90deg, transparent, {scheme["divider_color"]}, transparent);
    margin: 14px 0;
}}

p {{
    margin: 4px 0;
    text-align: justify;
}}

ol {{
    padding-left: 0;
    list-style: none;
    counter-reset: news-counter;
}}

ol li {{
    counter-increment: news-counter;
    margin: 8px 0;
    padding-left: 34px;
    position: relative;
}}

ol li::before {{
    content: counter(news-counter);
    position: absolute;
    left: 0;
    top: 2px;
    width: 24px;
    height: 24px;
    background: {scheme["counter_bg"]};
    color: {scheme["counter_text"]};
    font-size: 14px;
    font-weight: 700;
    line-height: 24px;
    text-align: center;
    border-radius: 4px;
}}

ol li p::first-line {{
    font-weight: 700;
    font-size: 19px;
    color: {scheme["strong_color"]};
}}

strong {{
    color: {scheme["strong_color"]};
    font-weight: 600;
}}

a {{
    color: {scheme["h1_color"]};
    text-decoration: none;
}}

a:hover {{
    text-decoration: underline;
}}
"""


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<style>
{css}
</style>
</head>
<body>
{body}
</body>
</html>"""


@tool
def generate_douyin_image(markdown_text: str, output_filename: str = "douyin_post.png") -> str:
    """
    将 Markdown 文本渲染为抖音竖屏图片 (1080×1440)。

    将输入的 Markdown 转换为 HTML，随机选择一套高级金融配色方案，
    使用 html2image 调用系统浏览器截图，输出 PNG 图片。

    Args:
        markdown_text: 要渲染的 Markdown 文本内容
        output_filename: 输出图片文件名，默认 "douyin_post.png"

    Returns:
        成功时返回 "图片已生成：<完整路径>"，失败时返回 "错误：..."
    """
    try:
        if not markdown_text.strip():
            markdown_text = "# （无内容）"

        # 随机选色卡
        scheme = random.choice(COLOR_SCHEMES)
        scheme_name = scheme["name"]
        print(f"[Skill 3] 本轮配色方案：{scheme_name}")

        # 项目根目录（skill/image_generator/ → skill/ → news/）
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        output_path = os.path.join(project_root, output_filename)
        out_dir = os.path.dirname(output_path)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)

        # Markdown → HTML
        html_body = markdown.markdown(markdown_text, extensions=["extra"])
        css = _build_css(scheme)
        full_html = HTML_TEMPLATE.format(css=css, body=html_body)

        # HTML → 图片
        hti = Html2Image(output_path=out_dir or project_root, browser_executable=None)
        hti.screenshot(html_str=full_html, save_as=os.path.basename(output_filename), size=(1080, 1440))

        return f"图片已生成：{output_path}"

    except ImportError:
        return "错误：缺少依赖库，请执行 pip install markdown html2image"
    except Exception as e:
        return f"错误：图片生成失败：{str(e)}"
