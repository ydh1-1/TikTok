# news_fetcher — 新闻搜集与初稿生成

## 功能介绍

`news_fetcher` 是美股资讯 Agent 的第一个 Skill，负责从 Finnhub API 获取最新美股新闻，并由 `deepseek-v4-flash` 模型生成中文初稿。

核心流程：
1. 调用 Finnhub API（`/api/v1/news?category=general`）获取最新新闻
2. 取前 6 条最新资讯作为热度参考
3. 将原始新闻数据交给 `deepseek-v4-flash`，生成格式化的中文初稿
4. 每条新闻约 200 字描述，突出关键数据和影响

## 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `query` | `str` | 否 | `""` | 可选的搜索关键词，留空则获取 general 分类新闻 |

## 输出格式

返回一个字符串，包含 6 条新闻，格式如下：

```
1. [中文标题]
[约200字中文描述]

2. [中文标题]
[约200字中文描述]

...

6. [中文标题]
[约200字中文描述]
```

## 使用的模型

- `deepseek-v4-flash`：速度快，适合生成初稿

## 测试运行方法

### 方法 1：直接运行 Python 文件

```bash
cd /d/dingding_download/apitest/study
python -c "from skill.news_fetcher.news_fetcher import fetch_and_draft_news; print(fetch_and_draft_news.invoke({'query': ''}))"
```

### 方法 2：在 Python 交互环境中测试

```python
from dotenv import load_dotenv

load_dotenv()

from news.skill.news_fetcher import fetch_and_draft_news

result = fetch_and_draft_news.invoke({"query": ""})
print(result)
```

### 方法 3：通过 Agent 运行（推荐）

```bash
python agent/news_agent.py
```

## 错误处理

- API 超时：返回提示信息，建议重试
- API 请求失败：返回具体错误信息
- 无新闻数据：返回提示，建议检查 API Key

## 依赖

- `requests`：HTTP 请求
- `langchain` + `langchain-deepseek`：LLM 调用
- `python-dotenv`：加载 `.env` 中的 `FINNHUB_API_KEY`
