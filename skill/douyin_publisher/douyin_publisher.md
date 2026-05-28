# douyin_publisher — 抖音发布器

## 功能介绍

`douyin_publisher` 是美股资讯 Agent 的第四个 Skill，负责将已生成的 `douyin_post.png` 图片自动发布到抖音创作者中心。

核心流程：
1. 打开浏览器并检测登录状态（已登录则跳过，未登录则等待扫码）
2. 点击「发布图文」进入编辑页
3. 上传 `douyin_post.png` 图片
4. 填写作品标题
5. 打开音乐选择面板，搜索指定音乐，**人工选择音乐**（脚本自动检测完成）
6. 滑动到底部，点击「发布」按钮

> **注意**：音乐选择步骤需要人工介入（悬浮→点击使用），脚本会持续检测"使用"标签是否消失来判断人工操作是否完成。

## 输入参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `image_path` | `str` | 否 | `"douyin_post.png"` | 待发布的图片路径 |
| `title` | `str` | 否 | `"今日美股重点资讯盘点 #美股 #财经"` | 作品标题 |

## 输出格式

返回一个字符串：
- 成功：`"发布成功！图片已发布到抖音创作者中心。"`
- 失败：`"错误：图片不存在 - {path}"` 或 `"发布失败：{error}"`

## 依赖

- `playwright`：浏览器自动化
- `login_publish_douyin.py`：核心发布逻辑（本 Skill 不改变其代码）

## 测试运行方法

### 方法 1：单独测试 Skill 4

```bash
cd /d/dingding_download/apitest/study/news
python -c "from skill.douyin_publisher.douyin_publisher import publish_douyin; print(publish_douyin.invoke({'image_path': '', 'title': ''}))"
```

### 方法 2：指定图片和标题

```bash
python -c "from skill.douyin_publisher.douyin_publisher import publish_douyin; print(publish_douyin.invoke({'image_path': 'D:/.../douyin_post.png', 'title': '测试标题'}))"
```

### 方法 3：通过 Agent 运行（推荐）

```bash
python agent/news_agent.py --publish
```

## 首次使用

首次运行时需要**手动扫码登录抖音创作者中心**，登录状态会保存在 `douyin_profile/` 目录中，后续运行无需重复登录。
