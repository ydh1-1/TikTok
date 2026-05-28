# news_reviewer — 新闻审查与修正

## 功能介绍

`news_reviewer` 是美股资讯 Agent 的第二个 Skill，负责审查 Skill 1（`news_fetcher`）生成的新闻初稿，使用 `deepseek-v4-pro` 进行严格审查并修正瑕疵。

审查标准（5 项）：
1. **字数达标**：每条新闻描述约 200 字（±30 字可接受）
2. **重点突出**：描述须抓住新闻核心，包含关键数据和影响分析
3. **实时性**：确认新闻时间符合当前日期，明显错误则修正
4. **语言逻辑**：语句通顺、逻辑清晰，专业术语使用正确
5. **格式正确**：严格保持 `N. [标题]\n[描述]` 格式

## 输入参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `draft` | `str` | 是 | Skill 1（news_fetcher）生成的新闻初稿 |

## 输出格式

返回审查并修正后的最终新闻文本，格式与输入一致：

```
1. [标题]
[约200字描述]

2. [标题]
[约200字描述]

...
```

输出**不包含**任何审查意见、修改说明或引导语，仅输出修正后的最终文本。

## 使用的模型

- `deepseek-v4-pro`：能力强，适合逻辑审查和修正

## 测试运行方法

### 方法 1：直接运行 Python 文件

```bash
cd /d/dingding_download/apitest/study
python -c "
from skill.news_fetcher.news_fetcher import fetch_and_draft_news
from skill.news_reviewer.news_reviewer import review_news_draft

# 先获取初稿
draft = fetch_and_draft_news.invoke({'query': ''})
# 再审查修正
final = review_news_draft.invoke({'draft': draft})
print(final)
"
```

### 方法 2：单独测试审查功能

```python
from dotenv import load_dotenv

load_dotenv()

from news.skill.news_reviewer import review_news_draft

# 用一段示例文本测试
test_draft = """
1. 测试标题
这是一段测试描述内容...
"""
result = review_news_draft.invoke({"draft": test_draft})
print(result)
```

### 方法 3：通过 Agent 运行（推荐）

```bash
python agent/news_agent.py
```

## 错误处理

- 输入为空或过短（<10 字符）：返回错误提示
- LLM 调用失败：返回具体错误信息

## 依赖

- `langchain` + `langchain-deepseek`：LLM 调用
- `python-dotenv`：加载 `.env` 中的 `DEEPSEEK_API_KEY`
