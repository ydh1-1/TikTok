from playwright.sync_api import sync_playwright
import time
import os
import base64

# 定义保存登录状态的文件夹路径（会自动生成在当前目录下）
USER_DATA_DIR = os.path.join(os.getcwd(), "../../douyin_profile")


# ── 音乐自动选择辅助函数 ─────────────────────────────────────────

def _try_click_use_btn(page):
    """尝试找到可见的「使用」按钮并点击"""
    try:
        btn = page.locator("text='使用'")
        if btn.count() > 0 and btn.first.is_visible():
            btn.first.click()
            return True
    except Exception:
        pass
    return False


def _try_mouse_scan(page):
    """在音乐面板内移动鼠标，触发 hover 态露出「使用」按钮"""
    try:
        # 找音乐面板中可能的列表容器
        containers = page.locator(
            "[class*='sidesheet-content'], [class*='musicList'], "
            "[class*='songList'], [class*='list-wrap'], "
            "[class*='scroll'] > div"
        )
        for i in range(min(containers.count(), 8)):
            area = containers.nth(i)
            box = area.bounding_box()
            if not box or box["width"] < 150 or box["height"] < 80:
                continue
            # 从上到下移动鼠标扫描
            for y_pct in [0.08, 0.16, 0.24, 0.32, 0.40, 0.48, 0.56, 0.64, 0.72]:
                page.mouse.move(
                    box["x"] + box["width"] * 0.6,
                    box["y"] + box["height"] * y_pct,
                )
                time.sleep(0.35)
                if _try_click_use_btn(page):
                    return True
    except Exception:
        pass
    return False


def _try_kimi_guide(page):
    """Kimi 看图定位：截图发给 Kimi，获取选择器建议后点击"""
    try:
        from langchain_openai import ChatOpenAI
        from langchain_core.messages import HumanMessage, SystemMessage

        img_b64 = base64.b64encode(page.screenshot()).decode("utf-8")

        llm = ChatOpenAI(
            model=os.getenv("QWEN_VISION_MODEL", "moonshot-v1-8k-vision-preview"),
            base_url=os.getenv("QWEN_API_BASE", "https://api.moonshot.cn/v1"),
            api_key=os.getenv("QWEN_API_KEY"),
            max_tokens=300,
        )

        msg = HumanMessage(content=[
            {
                "type": "text",
                "text": (
                    "这是抖音创作者中心「选择音乐」面板的截图。我要用 Playwright "
                    "自动点击第一首歌的「使用」按钮。请观察截图，只输出一个 CSS 选择器 "
                    "或 text 选择器（如 text='使用'、button:has-text('使用') "
                    "等），不要输出其他内容。"
                ),
            },
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
        ])

        resp = None
        last_err = None
        for attempt in range(3):
            try:
                resp = llm.invoke([SystemMessage(content="你是 Playwright 自动化专家。只输出选择器。"), msg])
                break
            except Exception as e:
                last_err = e
                if "429" in str(e) and attempt < 2:
                    wait = 3 * (attempt + 1)
                    print(f"  Kimi 过载 (429)，{wait}s 后重试...")
                    time.sleep(wait)
                    continue
                raise
        if resp is None and last_err:
            raise last_err
        suggestion = resp.content.strip()
        print(f"  Kimi 建议：{suggestion}")

        # 尝试 Kimi 给的选择器
        page.locator(suggestion).first.click(timeout=3000)
        return True
    except Exception as e:
        print(f"  Kimi 辅助未命中：{e}")
        # 兜底：再试一次 text='使用'
        return _try_click_use_btn(page)


def _auto_select_music(page, selector_overrides: dict) -> bool:
    """
    全自动音乐选择。
    策略链：直接点击 → 鼠标扫描 → Kimi 看图定位 → 放弃关面板。
    返回 True 表示选中了音乐，False 表示跳过音乐继续。
    """
    music_btn_selector = selector_overrides.get(
        "music_button", "span.action-Q1y01k"
    )
    music_search_selector = selector_overrides.get(
        "music_search", "input[type='text'][placeholder='搜索音乐']"
    )

    print("[音乐] 点击【选择音乐】...")
    music_btn = page.locator(music_btn_selector)
    music_btn.wait_for(state="visible", timeout=10000)
    music_btn.click()
    time.sleep(1.5)

    # 搜索歌曲
    print("[音乐] 搜索歌曲...")
    try:
        search_input = page.locator(music_search_selector)
        search_input.wait_for(state="visible", timeout=5000)
        search_input.click()
        search_input.fill("")
        page.keyboard.type("赚够三千万就收手", delay=50)
        time.sleep(2)
    except Exception:
        print("[音乐] 搜索框未出现，使用默认推荐列表...")
        time.sleep(2)

    # ── 策略 1: 直接点 ──
    print("[音乐] 策略 1: 直接查找「使用」...")
    if _try_click_use_btn(page):
        print("[音乐] ✅ 策略 1 成功")
        return _wait_music_done(page)

    # ── 策略 2: 鼠标扫描 ──
    print("[音乐] 策略 2: 鼠标扫描触发 hover...")
    if _try_mouse_scan(page):
        print("[音乐] ✅ 策略 2 成功")
        return _wait_music_done(page)

    # ── 策略 3: Kimi 看图 ──
    print("[音乐] 策略 3: Kimi 视觉分析...")
    if _try_kimi_guide(page):
        print("[音乐] ✅ 策略 3 成功")
        return _wait_music_done(page)

    # ── 兜底: 所有策略失败，抛错进入恢复循环 ──
    print("[音乐] ❌ 所有策略均未命中，中止发布（音乐为必选项）...")
    # 截图保留音乐面板状态
    ts = int(time.time())
    screenshot_path = os.path.join(USER_DATA_DIR, f"music_fail_{ts}.png")
    page.screenshot(path=screenshot_path)
    raise Exception(
        f"自动音乐选择失败：所有策略（直接点击/鼠标扫描/Kimi视觉）均未找到「使用」按钮 "
        f"| SCREENSHOT: {screenshot_path}"
    )


def _wait_music_done(page) -> bool:
    """等待音乐选择完成（使用标签消失 → 面板关闭）"""
    try:
        page.wait_for_selector("text='使用'", state="detached", timeout=15000)
        page.wait_for_selector(
            ".semi-sidesheet-mask", state="hidden", timeout=15000
        )
        time.sleep(0.5)
        return True
    except Exception:
        return False


# ── 主函数 ───────────────────────────────────────────────────────

def publish_to_douyin(image_path: str, title: str, selector_overrides: dict = None):
    """
    自动化发布图文到抖音创作者中心。

    Args:
        image_path: 要上传的图片路径
        title: 作品标题
        selector_overrides: 可选的覆盖选择器 dict，例如
            {"publish_button": "button:has-text('上传作品')"}

    Returns:
        dict: {"success": bool, "message": str, "screenshot": str|None}
    """
    if selector_overrides is None:
        selector_overrides = {}

    result = {"success": False, "message": "", "screenshot": None}

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch_persistent_context(
                user_data_dir=USER_DATA_DIR,
                headless=False,
                viewport={"width": 1280, "height": 720},
            )

            page = None
            try:
                print("正在打开抖音创作者中心...")
                page = browser.pages[-1]
                page.bring_to_front()
                page.goto("https://creator.douyin.com/")

                # ── 登录检测 ──
                publish_entry_selector = selector_overrides.get(
                    "publish_entry", "div:has-text('发布图文')"
                )
                try:
                    page.wait_for_selector(publish_entry_selector, timeout=5000)
                    print("登录状态有效，准备发布！")
                except Exception:
                    print("未检测到登录状态，请在弹出的浏览器中手动扫码登录...")
                    page.wait_for_selector(publish_entry_selector, timeout=60000)
                    print("扫码成功，已记录登录状态！")

                # ── 点击【发布图文】 ──
                publish_btn_text = selector_overrides.get(
                    "publish_entry_text", "发布图文"
                )
                print(f"点击【{publish_btn_text}】...")
                pages_before = len(browser.pages)
                page.locator(f"text='{publish_btn_text}'").last.click()

                print("等待页面跳转或加载...")
                time.sleep(3)

                pages_after = len(browser.pages)
                if pages_after > pages_before:
                    print("检测到浏览器打开了新页面，正在切换焦点...")
                    page = browser.pages[-1]
                    page.bring_to_front()

                # ── 上传图片 ──
                print("正在寻找隐藏的上传图片通道...")
                file_input_selector = selector_overrides.get(
                    "file_input", "input[type='file']"
                )
                file_input_count = page.locator(file_input_selector).count()
                print(f"当前页面共发现 {file_input_count} 个隐藏的上传接口")

                if file_input_count > 0:
                    print("正在注入图片路径...")
                    page.locator(file_input_selector).first.set_input_files(image_path)
                    print("图片注入成功！")
                    time.sleep(3)
                else:
                    ts = int(time.time())
                    screenshot_path = os.path.join(
                        USER_DATA_DIR, f"error_screenshot_{ts}.png"
                    )
                    page.screenshot(path=screenshot_path)
                    msg = f"致命错误：未找到上传入口 {file_input_selector}"
                    print(msg)
                    browser.close()
                    return {
                        "success": False,
                        "message": msg,
                        "screenshot": screenshot_path,
                    }

                # ── 填写标题 ──
                print("正在填写作品标题...")
                title_selector = selector_overrides.get("title_input", "")
                if not title_selector:
                    # 多策略回退：尝试多种可能的选择器
                    title_candidates = [
                        "input[type='text'][placeholder='添加作品标题']",
                        "input[type='text'][placeholder='添加作品描述...']",
                        "textarea[placeholder='添加作品描述...']",
                        "div[contenteditable='true'][placeholder='添加作品描述...']",
                        "[class*='title'] input[type='text']",
                        "[class*='desc'] input[type='text']",
                        "[class*='title'] textarea",
                    ]
                    title_input = None
                    for candidate in title_candidates:
                        try:
                            el = page.locator(candidate)
                            if el.count() > 0 and el.first.is_visible():
                                title_input = el.first
                                title_selector = candidate
                                break
                        except Exception:
                            continue
                    # 如果以上都不行，使用 Qwen 截图定位
                    if title_input is None:
                        print("[标题] 预设选择器均未命中，使用 Qwen 截图定位...")
                        img_b64 = base64.b64encode(page.screenshot()).decode("utf-8")
                        from langchain_openai import ChatOpenAI
                        from langchain_core.messages import HumanMessage, SystemMessage
                        llm = ChatOpenAI(
                            model=os.getenv("QWEN_VISION_MODEL", "moonshot-v1-8k-vision-preview"),
                            base_url=os.getenv("QWEN_API_BASE", "https://api.moonshot.cn/v1"),
                            api_key=os.getenv("QWEN_API_KEY"),
                            max_tokens=200,
                        )
                        msg = HumanMessage(content=[
                            {
                                "type": "text",
                                "text": (
                                    "这是抖音创作者中心发布页截图。需要找到一个文本输入框，"
                                    "其 placeholder 或标签是「添加作品描述...」或「添加作品标题」。"
                                    "请只输出该输入框的 CSS 选择器，例如："
                                    "input[placeholder='...'] 或 textarea[class*='...']。不要输出其他内容。"
                                ),
                            },
                            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
                        ])
                        resp = llm.invoke([SystemMessage(content="你是 Playwright 自动化专家。只输出 CSS 选择器。"), msg])
                        qwen_selector = resp.content.strip()
                        print(f"[标题] Qwen 建议选择器：{qwen_selector}")
                        title_input = page.locator(qwen_selector).first
                        title_selector = qwen_selector
                else:
                    title_input = page.locator(title_selector)
                title_input.wait_for(state="visible", timeout=10000)
                title_input.click()
                title_input.fill("")
                title_input.fill(title)
                print(f"标题已填入（选择器: {title_selector}）：{title}")

                # ── 全自动选择音乐 ──
                _auto_select_music(page, selector_overrides)

                # ── 发布 ──
                publish_selector = selector_overrides.get(
                    "publish_button",
                    "button.button-dhlUZE.primary-cECiOJ.fixed-J9O8Yw",
                )
                print("滑动到底部，点击【发布】...")
                publish_btn = page.locator(publish_selector)
                publish_btn.scroll_into_view_if_needed()
                time.sleep(0.5)
                publish_btn.click()
                print("发布按钮已点击，等待发布完成...")
                time.sleep(5)

                print("发布流程结束。")
                result = {"success": True, "message": "发布成功", "screenshot": None}

            except Exception as e:
                screenshot_path = None
                try:
                    if page is not None:
                        ts = int(time.time())
                        screenshot_path = os.path.join(
                            USER_DATA_DIR, f"error_screenshot_{ts}.png"
                        )
                        page.screenshot(path=screenshot_path)
                        print(f"错误截图已保存：{screenshot_path}")
                except Exception:
                    pass
                result = {
                    "success": False,
                    "message": str(e),
                    "screenshot": screenshot_path,
                }
                raise
            finally:
                browser.close()

    except Exception as e:
        if result["success"] or result["message"]:
            pass
        else:
            result = {"success": False, "message": str(e), "screenshot": None}

    return result


if __name__ == "__main__":
    test_image = r"D:\dingding_download\apitest\study\news\output\douyin_post.png"
    test_title = "今日美股重点资讯盘点 #美股 #财经"

    if os.path.exists(test_image):
        print(f"成功找到待发布图片：{test_image}")
        result = publish_to_douyin(test_image, test_title)
        print(result)
    else:
        print(f"【报错】找不到图片，请检查路径是否正确：{test_image}")
