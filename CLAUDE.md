# 美股 / A 股资讯 Agent 项目

## 项目概述

这是一个基于 LangGraph 的 "Maker-Checker" 架构双市场资讯 Agent。支持**美股**（Finnhub API）和 **A 股**（akshare 财联社电报）两个市场。

```
dispatch_fetch → Skill 1 (news_fetcher / a_share_fetcher) → Skill 2 (news_reviewer) → 保存 output/output.md → Skill 3 (image_generator) → [可选] Skill 4 (douyin_publisher)
  根据 market 路由       搜集新闻 + Flash 初稿                    Pro 审查修正              持久化保存           Markdown 渲染             抖音竖屏图              发布到抖音
```

## 技术栈

- **框架**: LangChain + LangGraph (StateGraph)
- **模型 1 (Flash)**: `deepseek-v4-flash` — 生成初稿，速度快
- **模型 2 (Pro)**: `deepseek-v4-pro` — 逻辑审查，能力强
- **美股数据源**: Finnhub API (`https://finnhub.io/api/v1/news?category=general`)
- **A 股数据源**: `akshare` 的 `stock_info_global_sina()`（新浪财经，免费无需 API Key）
- **环境变量**: 从 `.env` 加载 `FINNHUB_API_KEY` 和 `DEEPSEEK_API_KEY`（A 股仅需后者）

## 项目结构

```
study/
├── skill/
│   ├── news_fetcher/           # Skill 1A: 美股新闻搜集 (Finnhub)
│   │   ├── news_fetcher.py     #   核心逻辑 (@tool)
│   │   └── news_fetcher.md     #   中文说明文档
│   ├── a_share_fetcher/        # Skill 1B: A 股新闻搜集 (akshare)
│   │   ├── a_share_fetcher.py  #   核心逻辑 (@tool)
│   │   └── a_share_fetcher.md  #   中文说明文档
│   └── news_reviewer/          # Skill 2: 新闻审查
│       ├── news_reviewer.py    #   核心逻辑 (@tool)
│       └── news_reviewer.md    #   中文说明文档
│   └── image_generator/        # Skill 3: 图片生成
│       ├── image_generator.py  #   核心逻辑 (@tool)
│       └── image_generator.md  #   中文说明文档
│   └── douyin_publisher/       # Skill 4: 抖音发布
│       ├── douyin_publisher.py #   核心逻辑 (@tool)
│       ├── login_publish_douyin.py # 底层 Playwright 自动化
│       └── douyin_publisher.md #   中文说明文档
├── agent/
│   └── news_agent.py           # LangGraph Agent 入口
├── .env                        # 密钥配置
├── output/                     # 生成的输出文件
│   ├── output.md               #   资讯报告
│   ├── a.png                   #   A 股渲染图片
│   └── douyin_post.png         #   美股渲染图片
└── CLAUDE.md                   # 本文件
```

## Skill 创建规范

当用户需要创建新的 Skill 时，必须遵循以下流程。每个 Skill 由 **两个文件** 组成，保存在独立子目录中：

### 文件结构

```
skill/
├── <skill_name>/
│   ├── <skill_name>.py   # 核心逻辑（Python）
│   └── <skill_name>.md   # 说明文档（中文 Markdown）
```

示例：创建名为 `111` 的 Skill 时：
```
skill/
├── 111/
│   ├── 111.py
│   └── 111.md
```

### 创建步骤

**步骤 1 — 编写核心逻辑 `<skill_name>.py`**
- 使用 Python 编写
- 必须使用 `@tool` 装饰器注册工具
- 包含清晰的函数签名和类型注解
- 处理异常和超时回退

**步骤 2 — 生成说明文档 `<skill_name>.md`**
- 使用 `skill-creator` 生成
- 用中文写清楚：功能介绍、输入参数说明、测试运行方法
- 格式为 `.md` Markdown 文件

**步骤 3 — 保存**
- 两个文件都保存在 `skill/<skill_name>/` 子目录下
- 命名规范：小写字母 + 下划线，语义清晰

### 现有 Skill 说明

#### Skill 1A: news_fetcher（美股新闻搜集）
- 调用 Finnhub API 获取最新美股新闻
- 提取前 6 条最具热度的新闻
- 使用 `deepseek-v4-flash` 生成初稿
- 输出格式：`1. [标题]\n[约200字描述]`（共 6 条）
- 需要 `FINNHUB_API_KEY`

#### Skill 1B: a_share_fetcher（A 股新闻搜集）
- 调用 `akshare` 的 `stock_info_global_sina()` 获取新浪财经新闻
- 提取前 6 条最新资讯
- 使用 `deepseek-v4-flash` 生成初稿
- 输出格式与 Skill 1A 一致
- 免费，无需 API Key

#### Skill 2: news_reviewer（新闻审查与修正）
- 接收 Skill 1 的输出进行审查
- 使用 `deepseek-v4-pro` 进行严格审查
- 审查标准：字数达标、重点突出、实时性（当日时间）、格式正确
- 有瑕疵直接在内部修正，输出完美版本

#### Skill 3: image_generator（图片生成器）
- 接收 Skill 2 的输出（已审查的新闻文本），渲染为抖音竖屏图片
- 将 Markdown 转换为 HTML，应用深色金融主题 CSS
- 使用 `html2image` 截图，输出 1080×1440 的 `douyin_post.png`
- 本 Skill 不调用 LLM，仅使用本地渲染引擎

#### Skill 4: douyin_publisher（抖音发布器）
- 将 `douyin_post.png` 自动发布到抖音创作者中心
- 内部调用 `skill/douyin_publisher/login_publish_douyin.py` 的 `publish_to_douyin()` 函数
- 流程：登录检测 → 发布图文 → 上传图片 → 填写标题 → 选择音乐（人工）→ 发布
- 音乐选择需人工介入，脚本自动检测完成后继续
- 不调用 LLM，使用 Playwright 浏览器自动化

## Agent 工作流

Agent (`agent/news_agent.py`) 使用 LangGraph StateGraph 编排 Skills，通过 `--market` 参数路由到不同市场：

```
entry → dispatch ─┬─ fetch_us (Finnhub) ─┐
                  └─ fetch_a (akshare) ──┘
                                          │
                              skill2_review ←──── 审查
                                   │
                              save_to_md ←─────── 保存
                                   │
                          skill3_generate_image ── 渲染
                          (output/a.png / output/douyin_post.png)
                                   │
                          check_publish?
                            Yes → skill4_publish ── 发布
                             No → END
```

- `market="us"` → 输出 `output/douyin_post.png`，发布标题含 #美股
- `market="a_share"` → 输出 `output/a.png`，发布标题含 #A股
- Skill 3 和 Skill 4 出错不阻断流程

## 触发规则

### 美股（默认）

| 触发词                               | 命令 |
|-----------------------------------|------|
| "获取新闻" / "美股新闻" / "股市新闻" / "最新资讯" | `python agent/news_agent.py` |
| "发布到抖音" / "发布美股" / "发布美股到抖音"      | `python agent/news_agent.py --publish` |

### A 股

| 触发词 | 命令 |
|--------|------|
| "a股新闻" / "获取a股新闻" / "A股资讯" / "A股" | `python agent/news_agent.py --market a_share` |
| "发布a股" / "发布a股到抖音" | `python agent/news_agent.py --market a_share --publish` |

## 环境配置

在 `.env` 文件中配置以下变量：
```
FINNHUB_API_KEY=your_finnhub_key
DEEPSEEK_API_KEY=your_deepseek_key
DEEPSEEK_API_BASE=https://api.deepseek.com/anthropic
```

## 常用命令

```bash
# ── 美股（默认）──
python agent/news_agent.py                           # 仅生成报告
python agent/news_agent.py --publish                 # 生成并发布到抖音

# ── A 股 ──
python agent/news_agent.py --market a_share          # 仅生成报告
python agent/news_agent.py --market a_share --publish # 生成并发布到抖音

# ── 单独测试 Skill 1A (美股) ──
python -c "from skill.news_fetcher.news_fetcher import fetch_and_draft_news; print(fetch_and_draft_news.invoke({'query': ''}))"

# ── 单独测试 Skill 1B (A 股) ──
python -c "from skill.a_share_fetcher.a_share_fetcher import fetch_a_share_news; print(fetch_a_share_news.invoke({'query': ''}))"

# ── 单独测试 Skill 2 ──
python -c "from skill.news_reviewer.news_reviewer import review_news_draft; print(review_news_draft.invoke({'draft': '...'}))"

# ── 单独测试 Skill 3（需先有 output/output.md）──
python -c "from skill.image_generator.image_generator import generate_douyin_image; md = open('output/output.md', encoding='utf-8').read(); print(generate_douyin_image.invoke({'markdown_text': md}))"

# ── 单独测试 Skill 4（需先有 output/a.png 或 output/douyin_post.png）──
python -c "from skill.douyin_publisher.douyin_publisher import publish_douyin; print(publish_douyin.invoke({'image_path': 'output/a.png', 'title': 'A股最新资讯 #A股 #金融 #财经'}))"
```

