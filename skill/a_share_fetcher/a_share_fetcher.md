# a_share_fetcher — A 股新闻搜集与初稿生成

## 功能介绍

`a_share_fetcher` 是美股资讯 Agent 的 A 股新闻采集 Skill，负责从 akshare（财联社电报）获取最新 A 股新闻，并由 `deepseek-v4-flash` 模型生成中文初稿。

核心流程：
1. 调用 `ak.stock_info_global_cls()` 获取财联社最新电报
2. 取前 6 条最新资讯
3. 将原始新闻数据交给 `deepseek-v4-flash`，生成格式化的中文初稿
4. 每条新闻约 200 字描述，突出关键数据和影响

## 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `query` | `str` | 否 | `""` | 可选的搜索关键词，留空则获取最新电报 |

## 输出格式

返回一个字符串，包含 6 条 A 股新闻，格式如下：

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

## 数据源

- `akshare` 的 `stock_info_global_cls()`：财联社电报，A 股最快新闻源
- 免费、无需 API Key

## 测试运行方法

### 方法 1：单独测试

```bash
cd /d/dingding_download/apitest/study/news
python -c "from skill.a_share_fetcher.a_share_fetcher import fetch_a_share_news; print(fetch_a_share_news.invoke({'query': ''}))"
```

### 方法 2：通过 Agent 运行

```bash
python agent/news_agent.py --market a_share
```

### 方法 3：生成并发布到抖音

```bash
python agent/news_agent.py --market a_share --publish
```

## 依赖

- `akshare`：A 股数据接口
- `langchain` + `langchain-deepseek`：LLM 调用
- `python-dotenv`：加载 `.env` 中的 `DEEPSEEK_API_KEY`
