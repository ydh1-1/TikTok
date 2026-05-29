"""
美股 / A 股资讯 Agent
使用 LangGraph StateGraph 编排 fetch、review、image_generator 和 douyin_publisher 四个 Skill。
支持双市场：美股（Finnhub）和 A 股（akshare 财联社电报）。

工作流：
    dispatch_fetch → [us/a_share] → skill2_review → save_to_md → skill3_generate_image
        → skill5_image_review → [publish?] → END
    前两步出错时进入 error_recovery 恢复循环（最多 3 次），图片生成和发布出错不阻断流程

触发条件：
    - "获取新闻"、"股市新闻"、"美股新闻" → 美股
    - "a股新闻"、"获取a股新闻"、"A股资讯" → A 股
    - "发布到抖音"、"发布美股" → 美股 + 发布
    - "发布a股"、"发布a股到抖音" → A 股 + 发布
"""
import json
import os
import re
import sys
from typing import TypedDict

from dotenv import load_dotenv
from langgraph.graph import StateGraph, END

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from skill.news_fetcher.news_fetcher import fetch_and_draft_news
from skill.a_share_fetcher.a_share_fetcher import fetch_a_share_news
from skill.news_reviewer.news_reviewer import review_news_draft
from skill.image_generator.image_generator import generate_douyin_image
from skill.image_reviewer.image_reviewer import review_generated_image
from skill.error_analyzer.error_analyzer import analyze_error
from skill.fix_generator.fix_generator import generate_fix
from skill.douyin_publisher.douyin_publisher import publish_douyin

load_dotenv()

# ── 市场配置 ──────────────────────────────────────────────────────

MARKETS = {
    "us": {
        "image_file": "output/douyin_post.png",
        "report_title": "# 美股资讯报告",
        "publish_title": "今日美股重点资讯盘点 #美股 #财经",
    },
    "a_share": {
        "image_file": "output/a.png",
        "report_title": "# A 股资讯报告",
        "publish_title": "A股最新资讯 #A股 #金融 #财经",
    },
}

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ── Agent 状态定义 ──────────────────────────────────────────────

class AgentState(TypedDict):
    query: str                # 用户查询关键词
    market: str               # 市场类型："us" 或 "a_share"
    draft: str                # Skill 1 生成的初稿
    final: str                # Skill 2 审查后的终稿（纯新闻内容）
    creative_title: str       # Skill 2 生成的创意抖音标题（含 Tags）
    error: str                # 错误信息（非空则进入恢复循环）
    image_path: str           # Skill 3 生成的图片路径（成功时包含完整路径，失败时为空）
    publish: bool             # 是否将生成的图片发布到抖音
    review_result: str        # Skill 5 图片视觉 QA 结果 (PASS/FAIL/SKIP)
    recovery_attempts: int    # 当前错误恢复重试次数 (0-3)
    screenshot_path: str      # 错误发生时的浏览器截图路径
    fix_suggestion: str       # DeepSeek 输出的修复方案 (JSON 字符串)
    recovery_context: str     # 哪个节点失败了 ("fetch_us", "fetch_a_share", "skill2_review", "skill4_publish")

MAX_RECOVERY_ATTEMPTS = 3


# ── LangGraph 节点 ──────────────────────────────────────────────

def fetch_us(state: AgentState) -> AgentState:
    """美股：调用 news_fetcher (Finnhub) 搜集新闻并生成初稿"""
    try:
        result = fetch_and_draft_news.invoke({"query": state.get("query", "")})
        if result.startswith(("API", "未能", "处理")):
            return {
                "error": result, "draft": "", "final": "",
                "recovery_context": "fetch_us",
                "recovery_attempts": state.get("recovery_attempts", 0),
            }
        print("[Skill 1-US] 美股新闻初稿已生成")
        return {
            "draft": result, "error": "", "final": "",
            "recovery_context": "", "recovery_attempts": 0,
            "screenshot_path": "", "fix_suggestion": "",
        }
    except Exception as e:
        return {
            "error": f"美股 fetch 执行失败：{str(e)}", "draft": "", "final": "",
            "recovery_context": "fetch_us",
            "recovery_attempts": state.get("recovery_attempts", 0),
        }


def fetch_a_share(state: AgentState) -> AgentState:
    """A 股：调用 a_share_fetcher (akshare) 搜集新闻并生成初稿"""
    try:
        result = fetch_a_share_news.invoke({"query": state.get("query", "")})
        if result.startswith(("错误", "未能", "获取")):
            return {
                "error": result, "draft": "", "final": "",
                "recovery_context": "fetch_a_share",
                "recovery_attempts": state.get("recovery_attempts", 0),
            }
        print("[Skill 1-A] A 股新闻初稿已生成")
        return {
            "draft": result, "error": "", "final": "",
            "recovery_context": "", "recovery_attempts": 0,
            "screenshot_path": "", "fix_suggestion": "",
        }
    except Exception as e:
        return {
            "error": f"A 股 fetch 执行失败：{str(e)}", "draft": "", "final": "",
            "recovery_context": "fetch_a_share",
            "recovery_attempts": state.get("recovery_attempts", 0),
        }


def skill2_review(state: AgentState) -> AgentState:
    """Skill 2: 调用 news_reviewer 审查并修正初稿，同时提取创意标题"""
    try:
        result = review_news_draft.invoke({"draft": state["draft"]})
        if result.startswith(("错误", "审查")):
            return {
                "error": result, "final": "", "creative_title": "",
                "draft": state.get("draft", ""),
                "recovery_context": "skill2_review",
                "recovery_attempts": state.get("recovery_attempts", 0),
            }
        # 解析 [TITLE]...[/TITLE] 标记
        title_match = re.search(r"\[TITLE\](.*?)\[/TITLE\]", result, re.DOTALL)
        if title_match:
            creative_title = title_match.group(1).strip()
            # 硬截断：抖音标题最长 20 字（含 Tag 和空格）
            if len(creative_title) > 20:
                creative_title = creative_title[:20]
            final = result[:title_match.start()].strip() + result[title_match.end():].strip()
        else:
            creative_title = ""
            final = result
        print(f"[Skill 2] 新闻审查完成 | 创意标题: {creative_title}")
        return {
            "final": final, "creative_title": creative_title,
            "error": "", "draft": state.get("draft", ""),
            "recovery_context": "", "recovery_attempts": 0,
            "screenshot_path": "", "fix_suggestion": "",
        }
    except Exception as e:
        return {
            "error": f"Skill 2 执行失败：{str(e)}", "final": "",
            "draft": state.get("draft", ""),
            "recovery_context": "skill2_review",
            "recovery_attempts": state.get("recovery_attempts", 0),
        }


def save_to_md(state: AgentState) -> AgentState:
    """将最终结果保存到 output/output.md（两个市场共用，标题随 market 变化）"""
    market = state.get("market", "us")
    output_path = os.path.join(BASE_DIR, "output", "output.md")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    report_title = MARKETS[market]["report_title"]
    creative = state.get("creative_title", "")
    if creative:
        content = f"{report_title}\n\n## {creative}\n\n---\n\n{state['final']}"
    else:
        content = f"{report_title}\n\n---\n\n{state['final']}"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"[保存] 报告已保存至 output.md")
    return state


def skill3_generate_image(state: AgentState) -> AgentState:
    """Skill 3: 将最终新闻文本渲染为抖音竖屏图片 (1080x1440)"""
    try:
        market = state.get("market", "us")
        cfg = MARKETS[market]
        image_file = cfg["image_file"]
        report_title = cfg["report_title"]

        full_markdown = f"{report_title}\n\n---\n\n{state['final']}"

        result = generate_douyin_image.invoke({
            "markdown_text": full_markdown,
            "output_filename": image_file
        })

        if result.startswith("错误"):
            print(f"[Skill 3] {result}")
            return {**state, "image_path": "", "error": ""}

        # 提取干净路径（result 格式为 "图片已生成：D:\..."）
        if result.startswith("图片已生成："):
            actual_path = result[len("图片已生成："):].strip()
        else:
            actual_path = result
        print(f"[Skill 3] {result}")
        return {**state, "image_path": actual_path, "error": ""}
    except Exception as e:
        print(f"[Skill 3] 图片生成异常：{str(e)}")
        return {**state, "image_path": "", "error": ""}


def skill5_image_review(state: AgentState) -> AgentState:
    """Skill 5: 使用 Kimi 多模态模型审查生成的图片质量"""
    image_path = state.get("image_path", "")
    if not image_path:
        print("[Skill 5] 无图片可审查，跳过")
        return {**state, "review_result": "SKIP: 无图片可审查"}

    try:
        result = review_generated_image.invoke({"image_path": image_path})
        print(f"[Skill 5] 图片视觉审查：{result}")
        return {**state, "review_result": result}
    except Exception as e:
        print(f"[Skill 5] 审查异常：{str(e)}")
        return {**state, "review_result": f"ERROR: {str(e)}"}


def skill4_publish_douyin(state: AgentState) -> AgentState:
    """Skill 4: 将生成的图片发布到抖音创作者中心（支持修复重试）"""
    try:
        market = state.get("market", "us")
        cfg = MARKETS[market]
        image_file = cfg["image_file"]

        image_path = os.path.join(BASE_DIR, image_file)

        # 优先使用 LLM 生成的创意标题，回退到硬编码标题
        publish_title = state.get("creative_title", "")
        if not publish_title:
            publish_title = cfg["publish_title"]
        print(f"[Skill 4] 发布标题: {publish_title}")

        # 解析修复方案中的选择器覆盖
        selector_overrides = None
        fix_json = state.get("fix_suggestion", "")
        if fix_json:
            try:
                fix = json.loads(fix_json)
                if fix.get("fix_type") == "selector":
                    selector_overrides = fix.get("changes", {})
                    print(f"[Skill 4] 应用选择器覆盖：{selector_overrides}")
            except (json.JSONDecodeError, KeyError):
                pass

        result = publish_douyin.invoke({
            "image_path": image_path,
            "title": publish_title,
            "selector_overrides": selector_overrides,
        })

        print(f"[Skill 4] {result}")

        if result.startswith("发布失败"):
            # 提取截图路径
            screenshot = ""
            if "SCREENSHOT:" in result:
                screenshot = result.split("SCREENSHOT:", 1)[1].strip()
            return {
                **state,
                "error": result,
                "screenshot_path": screenshot,
                "recovery_context": "skill4_publish",
                "fix_suggestion": "",
            }

        return {**state, "error": "", "recovery_attempts": 0,
                "recovery_context": "", "screenshot_path": "", "fix_suggestion": ""}
    except Exception as e:
        print(f"[Skill 4] 发布异常：{str(e)}")
        return {
            **state,
            "error": str(e),
            "recovery_context": "skill4_publish",
            "fix_suggestion": "",
        }


def error_recovery(state: AgentState) -> AgentState:
    """恢复节点：Kimi 诊断 + DeepSeek 修复 → 准备重试"""
    attempts = state.get("recovery_attempts", 0)
    error_msg = state.get("error", "")
    screenshot_path = state.get("screenshot_path", "")
    ctx = state.get("recovery_context", "")

    if attempts >= MAX_RECOVERY_ATTEMPTS:
        print(f"[恢复] 已达最大重试次数 ({MAX_RECOVERY_ATTEMPTS})，放弃自动恢复")
        return {
            **state,
            "error": error_msg + f"\n[已放弃自动恢复: 重试 {MAX_RECOVERY_ATTEMPTS} 次均失败]",
        }

    # Step 1: Kimi 诊断
    print(f"[恢复] 第 {attempts + 1} 次恢复尝试 — 正在使用 Kimi 分析错误...")
    diagnostic = analyze_error.invoke({
        "error_message": error_msg,
        "screenshot_path": screenshot_path,
        "error_context": ctx,
    })
    print(f"[恢复] Kimi 诊断：\n{diagnostic}")

    # Step 2: DeepSeek 生成修复方案
    print("[恢复] 正在使用 DeepSeek 生成修复方案...")
    fix = generate_fix.invoke({
        "diagnostic": diagnostic,
        "error_context": ctx,
    })
    print(f"[恢复] 修复方案：{fix}")

    # Step 3: 判断是否可自动修复
    try:
        fix_obj = json.loads(fix)
        if fix_obj.get("fix_type") == "manual":
            print(f"[恢复] 无法自动修复：{fix_obj.get('description', '')}")
            return {
                **state,
                "error": error_msg + f"\n[无法自动修复: {fix_obj.get('description', '')}]",
                "recovery_attempts": MAX_RECOVERY_ATTEMPTS,
                "fix_suggestion": "",
            }
    except json.JSONDecodeError:
        pass  # JSON 解析失败，仍然尝试重试

    return {
        **state,
        "fix_suggestion": fix,
        "recovery_attempts": attempts + 1,
        "error": "",  # 清除错误以允许重试
        "screenshot_path": "",
    }


# ── 条件路由 ────────────────────────────────────────────────────

def dispatch_fetch(state: AgentState) -> str:
    """根据 market 分发到不同数据源的 fetcher"""
    if state.get("market") == "a_share":
        return "fetch_a_share"
    return "fetch_us"


def check_error(state: AgentState) -> str:
    """检查是否有错误，决定继续还是进入恢复循环"""
    if state.get("error"):
        print(f"[错误] {state['error']}")
        return "recovery"
    return "continue"


def check_recovery(state: AgentState) -> str:
    """根据恢复上下文决定重试目标节点"""
    attempts = state.get("recovery_attempts", 0)
    ctx = state.get("recovery_context", "")

    if attempts >= MAX_RECOVERY_ATTEMPTS or not state.get("fix_suggestion"):
        return "end"

    retry_map = {
        "fetch_us": "retry_fetch_us",
        "fetch_a_share": "retry_fetch_a_share",
        "skill2_review": "retry_review",
        "skill4_publish": "retry_publish",
    }
    target = retry_map.get(ctx, "end")
    print(f"[恢复] 路由至: {target}")
    return target


def check_publish(state: AgentState) -> str:
    """检查是否需要发布到抖音"""
    if state.get("publish"):
        return "publish"
    return "end"


def check_publish_error(state: AgentState) -> str:
    """检查发布结果是否有错误（用于 Skill 4 错误时进入恢复）"""
    if state.get("error"):
        print(f"[Skill 4 错误] {state['error']}")
        return "recovery"
    return "continue"


# ── 构建 Agent ──────────────────────────────────────────────────

def build_agent():
    """构建 LangGraph Agent 工作流（双市场 + 恢复循环 + 图片 QA）"""
    workflow = StateGraph(AgentState)

    workflow.add_node("fetch_us", fetch_us)
    workflow.add_node("fetch_a_share", fetch_a_share)
    workflow.add_node("skill2_review", skill2_review)
    workflow.add_node("save_to_md", save_to_md)
    workflow.add_node("skill3_generate_image", skill3_generate_image)
    workflow.add_node("skill5_image_review", skill5_image_review)
    workflow.add_node("skill4_publish_douyin", skill4_publish_douyin)
    workflow.add_node("error_recovery", error_recovery)

    # 入口 → 分发到对应市场的 fetcher
    workflow.set_conditional_entry_point(
        dispatch_fetch,
        {"fetch_us": "fetch_us", "fetch_a_share": "fetch_a_share"}
    )

    # fetch_us: 成功 → skill2_review，失败 → error_recovery
    workflow.add_conditional_edges(
        "fetch_us",
        check_error,
        {"continue": "skill2_review", "recovery": "error_recovery"}
    )
    workflow.add_conditional_edges(
        "fetch_a_share",
        check_error,
        {"continue": "skill2_review", "recovery": "error_recovery"}
    )

    # skill2_review: 成功 → save_to_md，失败 → error_recovery
    workflow.add_conditional_edges(
        "skill2_review",
        check_error,
        {"continue": "save_to_md", "recovery": "error_recovery"}
    )

    # error_recovery → 根据上下文重试 或 END
    workflow.add_conditional_edges(
        "error_recovery",
        check_recovery,
        {
            "retry_fetch_us": "fetch_us",
            "retry_fetch_a_share": "fetch_a_share",
            "retry_review": "skill2_review",
            "retry_publish": "skill4_publish_douyin",
            "end": END,
        }
    )

    # 成功路径
    workflow.add_edge("save_to_md", "skill3_generate_image")
    # Skill 3 → Skill 5 (图片视觉 QA)
    workflow.add_edge("skill3_generate_image", "skill5_image_review")
    # Skill 5 → 检查是否发布
    workflow.add_conditional_edges(
        "skill5_image_review",
        check_publish,
        {"publish": "skill4_publish_douyin", "end": END}
    )
    # Skill 4 → 检查发布错误
    workflow.add_conditional_edges(
        "skill4_publish_douyin",
        check_publish_error,
        {"continue": END, "recovery": "error_recovery"}
    )

    return workflow.compile()


# ── 运行入口 ────────────────────────────────────────────────────

def run_agent(query: str = "", market: str = "us", publish: bool = False) -> dict:
    """
    运行资讯 Agent。

    Args:
        query: 用户查询关键词，默认为空
        market: 市场类型，"us"（美股）或 "a_share"（A 股），默认 "us"
        publish: 是否在生成图片后发布到抖音，默认 False

    Returns:
        AgentState 字典
    """
    agent = build_agent()
    initial_state: AgentState = {
        "query": query, "market": market, "draft": "", "final": "", "creative_title": "",
        "error": "", "image_path": "", "publish": publish,
        "review_result": "", "recovery_attempts": 0,
        "screenshot_path": "", "fix_suggestion": "", "recovery_context": "",
    }
    result = agent.invoke(initial_state)

    cfg = MARKETS[market]
    image_file = cfg["image_file"]

    if result.get("error"):
        print(f"运行失败：{result['error']}")
    else:
        print(f"资讯已生成，请查看 output.md 和 {image_file}")
        review_msg = result.get("review_result", "")
        if review_msg and review_msg.startswith("FAIL"):
            print(f"图片视觉审查发现问题：{review_msg}")
        if publish:
            print("已发布到抖音！")

    return result


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="美股 / A 股资讯 Agent")
    parser.add_argument("--market", type=str, default="us", choices=["us", "a_share"],
                        help="市场类型：us=美股, a_share=A 股（默认 us）")
    parser.add_argument("--publish", action="store_true", help="生成图片后发布到抖音")
    parser.add_argument("--query", type=str, default="", help="搜索关键词")
    args = parser.parse_args()
    run_agent(query=args.query, market=args.market, publish=args.publish)
