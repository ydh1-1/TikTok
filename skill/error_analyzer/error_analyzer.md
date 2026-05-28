# Skill 6A: Error Analyzer (错误分析器)

## 功能介绍

使用 Kimi (Moonshot) 多模态模型分析流程中的错误，输出诊断结论和修复提示。

支持两种模式：
1. **有截图**：同时发送浏览器/终端截图和错误文本，Kimi 识别页面状态并诊断
2. **无截图**：仅发送错误文本，Kimi 根据文本分析根因

输出包含两部分：
- `[DIAGNOSIS]`：问题的根因描述
- `[FIX_HINTS]`：具体可操作的修复建议

## 输入参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `error_message` | `str` | 错误信息文本（必填） |
| `screenshot_path` | `str` | 错误截图路径（可选） |
| `error_context` | `str` | 出错节点名称（可选），如 "fetch_us"、"skill4_publish" |

## 输出

结构化诊断文本，格式：
```
[DIAGNOSIS]
<1-2 句问题根因>

[FIX_HINTS]
<具体修复建议>
```

## 环境依赖

- 与 image_reviewer 相同，使用 Kimi (Moonshot) vision API
- `QWEN_API_KEY`、`QWEN_API_BASE`、`QWEN_VISION_MODEL`

## 测试方法

```bash
# 纯文本分析
python -c "
from skill.error_analyzer.error_analyzer import analyze_error
result = analyze_error.invoke({
    'error_message': 'Timeout waiting for selector div:has-text(\\'发布图文\\')',
    'error_context': 'skill4_publish'
})
print(result)
"

# 截图分析
python -c "
from skill.error_analyzer.error_analyzer import analyze_error
result = analyze_error.invoke({
    'error_message': '发布按钮找不到',
    'screenshot_path': 'douyin_profile/error_screenshot_123.png',
    'error_context': 'skill4_publish'
})
print(result)
"
```
