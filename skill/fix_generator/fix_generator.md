# Skill 6B: Fix Generator (修复方案生成器)

## 功能介绍

接收 Kimi (error_analyzer) 的诊断结果，使用 DeepSeek Pro 生成结构化修复方案。

输出 JSON 格式的修复方案，包含：
- `fix_type`：修复类型（selector / code / retry / manual）
- `description`：修复说明
- `changes`：具体变更内容

## 输入参数

| 参数 | 类型 | 说明 |
|------|------|------|
| `diagnostic` | `str` | error_analyzer (Kimi) 输出的诊断文本 |
| `error_context` | `str` | 出错节点名称（可选），帮助确定修复方向 |

## 输出

JSON 格式修复方案，例如：
```json
{"fix_type": "selector", "description": "抖音按钮文案变了", "changes": {"publish_button": "button:has-text('上传作品')"}}
```

## fix_type 说明

| 类型 | 含义 | changes 示例 |
|------|------|-------------|
| `selector` | 浏览器选择器失效 | `{"publish_button": "button:has-text('xxx')"}` |
| `code` | 代码逻辑需修改 | `{"file": "...", "change": "..."}` |
| `retry` | 临时性错误，重试即可 | `{"retry_delay": 5}` |
| `manual` | 无法自动修复 | `{"reason": "..."}` |

## 环境依赖

- `DEEPSEEK_API_KEY`：DeepSeek API Key
- 使用 `deepseek-v4-pro` 模型

## 测试方法

```bash
python -c "
from skill.fix_generator.fix_generator import generate_fix
result = generate_fix.invoke({
    'diagnostic': '[DIAGNOSIS] 抖音页面按钮文案从发布图文变成了上传作品 [FIX_HINTS] 将选择器改为 button:has-text(\\'上传作品\\')',
    'error_context': 'skill4_publish'
})
print(result)
"
```
