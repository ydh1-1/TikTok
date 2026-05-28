# image_generator — 图片生成器

## 功能介绍

`image_generator` 是美股资讯 Agent 的第三个 Skill，负责将审查后的新闻文本渲染为抖音竖屏图片（1080×1440），方便在社交媒体发布。

核心流程：
1. 接收 Markdown 文本（通常来自 Skill 2 的输出）
2. 使用 `markdown` 库将 Markdown 转换为 HTML
3. 嵌入深色金融主题 CSS 样式（深蓝背景、金色标题、定制编号）
4. 使用 `html2image` 调用系统浏览器截图，输出 PNG 图片
5. 返回生成的图片完整路径

本 Skill 不调用 LLM 模型，仅使用本地渲染引擎。

## 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `markdown_text` | `str` | 是 | -- | 要渲染的 Markdown 文本内容 |
| `output_filename` | `str` | 否 | `"douyin_post.png"` | 输出图片文件名 |

## 输出格式

成功时返回：
```
图片已生成：<完整路径>
```

失败时返回：
```
错误：<具体错误信息>
```

输出图片为 1080×1440 像素的 PNG 文件，保存在项目根目录。

## 使用的模型

本 Skill 不调用 LLM 模型，使用本地渲染引擎（`html2image` + 系统 Chrome/Chromium 浏览器）完成图片生成。

## 测试运行方法

### 方法 1：直接运行 Python 文件

```bash
cd /d/dingding_download/apitest/study
python -c "from skill.image_generator.image_generator import generate_douyin_image; print(generate_douyin_image.invoke({'markdown_text': '# 测试标题\n\n测试正文内容'}))"
```

### 方法 2：读取 output.md 并生成图片

```python
from dotenv import load_dotenv
load_dotenv()
from skill.image_generator import image_generator.py

with open("output.md", "r", encoding="utf-8") as f:
    md_text = f.read()
result = generate_douyin_image.invoke({"markdown_text": md_text})
print(result)
```

### 方法 3：通过 Agent 运行（推荐）

```bash
python agent/news_agent.py
```

## 错误处理

- 输入为空：自动填充为 `"# （无内容）"`，仍会生成图片
- 依赖缺失：提示安装 `markdown` 和 `html2image`
- 浏览器不可用：捕获 html2image 异常，返回具体错误信息
- 图片生成失败：返回错误描述，不阻断 Agent 工作流

## 依赖

- `markdown`：Markdown 转 HTML
- `html2image`：HTML 截图（需系统安装 Chrome/Chromium）
