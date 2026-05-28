# Skill 5: Image Reviewer (图片视觉审查器)

## 功能介绍

使用 Kimi (Moonshot) 多模态模型对已生成的抖音竖屏图片进行视觉 QA 审查。

检查项目：
- **完整性**：6 条新闻是否全部可见，有无文字被截断或超出边界
- **布局**：元素是否重叠，标题和正文是否清晰分离
- **可读性**：颜色对比度是否足够，字体大小是否合适
- **整体质量**：是否适合直接发布到抖音

## 输入参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `image_path` | `str` | 待审查图片的完整路径 |

## 输出

- `PASS: ...` — 图片质量合格，可用于发布
- `FAIL: ...` — 发现问题，附带具体问题列表
- `SKIP: ...` — 跳过审查（图片不存在）
- `ERROR: ...` — 审查过程异常

## 环境依赖

- `QWEN_API_KEY`：Moonshot API Key
- `QWEN_API_BASE`：Moonshot API 地址（默认 `https://api.moonshot.cn/v1`）
- `QWEN_VISION_MODEL`：使用的多模态模型（默认 `moonshot-v1-8k-vision-preview`）
- 需要 `langchain_openai` 包

## 测试方法

```bash
python -c "
from skill.image_reviewer.image_reviewer import review_generated_image
result = review_generated_image.invoke({'image_path': 'douyin_post.png'})
print(result)
"
```
