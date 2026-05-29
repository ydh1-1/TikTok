# 美股 / A 股资讯 Agent

基于 LangGraph "Maker-Checker" 架构的双市场资讯 Agent，支持**美股**（Finnhub）和 **A 股**（akshare 新浪财经），自动生成资讯图片并发布到抖音。

## 架构

```
dispatch_fetch → Skill 1 (news_fetcher / a_share_fetcher) → Skill 2 (news_reviewer) → 保存 output/output.md → Skill 3 (image_generator) → [可选] Skill 4 (douyin_publisher)
```

## 快速开始

### 环境配置

在 `.env` 文件中配置：

```
FINNHUB_API_KEY=your_finnhub_key
DEEPSEEK_API_KEY=your_deepseek_key
DEEPSEEK_API_BASE=https://api.deepseek.com/anthropic
```

### 安装依赖

```bash
pip install langchain langgraph akshare html2image playwright
python -m playwright install chromium
```

### 运行

```bash
# 美股 — 仅生成报告
python agent/news_agent.py

# 美股 — 生成并发布到抖音
python agent/news_agent.py --publish

# A 股 — 仅生成报告
python agent/news_agent.py --market a_share

# A 股 — 生成并发布到抖音
python agent/news_agent.py --market a_share --publish
```

## 项目结构

```
├── agent/
│   └── news_agent.py              # LangGraph Agent 入口
├── skill/
│   ├── news_fetcher/              # Skill 1A: 美股新闻搜集 (Finnhub)
│   ├── a_share_fetcher/           # Skill 1B: A 股新闻搜集 (akshare)
│   ├── news_reviewer/             # Skill 2: 新闻审查与修正
│   ├── image_generator/           # Skill 3: Markdown → 抖音竖屏图片
│   ├── image_reviewer/            # Skill 5: 图片视觉审查
│   ├── douyin_publisher/          # Skill 4: 发布到抖音
│   │   ├── douyin_publisher.py    #   LangChain @tool 包装
│   │   ├── login_publish_douyin.py #  底层 Playwright 自动化
│   │   └── douyin_publisher.md
│   ├── error_analyzer/            # 错误分析
│   └── fix_generator/             # 修复方案生成
├── .env                           # 密钥配置（不提交）
└── output/                        # 生成的输出文件
    ├── output.md                  #   资讯报告
    ├── a.png                      #   A 股图片
    └── douyin_post.png            #   美股图片
```

## 技术栈

- **框架**: LangChain + LangGraph (StateGraph)
- **模型**: DeepSeek V4 Flash（初稿）/ Pro（审查）
- **美股数据**: Finnhub API
- **A 股数据**: akshare（新浪财经，免费）
- **图片渲染**: html2image（1080×1440 竖屏）
- **浏览器自动化**: Playwright
