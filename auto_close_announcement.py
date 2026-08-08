# -*- coding: utf-8 -*-
"""
自动关闭 Chrome 公告弹窗
连接远程 Chrome DevTools Protocol (CDP)，监听指定页面的公告关闭按钮
"""

import json
import logging
import signal
import sys
import time
import argparse
import requests
import websocket

# ---------------------------------------------------------------------------
# 默认配置
# ---------------------------------------------------------------------------
DEFAULT_CONFIG = {
    "chrome_debug_port": 9225,
    "target_url": "",
    "selector": ".ui_close",
    "poll_interval_sec": 1.0,
    "max_polls": 0,
}

# ---------------------------------------------------------------------------
# 日志
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("auto_close")


# ---------------------------------------------------------------------------
# CDP 工具函数
# ---------------------------------------------------------------------------
def get_all_tabs(port):
    """获取所有标签页信息。"""
    try:
        tabs = requests.get(f"http://localhost:{port}/json", timeout=5).json()
        return tabs
    except Exception as e:
        log.error(f"获取标签页列表失败: {e}")
        return []


def cd_eval(ws, expr):
    """在 CDP 上下文中执行 JavaScript 并返回结果。"""
    msg_id = int(time.time() * 1000)
    ws.send(json.dumps({
        "id": msg_id,
        "method": "Runtime.evaluate",
        "params": {
            "expression": expr,
            "returnByValue": True,
            "awaitPromise": False,
        },
    }))
    return ws.recv()


# ---------------------------------------------------------------------------
# 核心类
# ---------------------------------------------------------------------------
class AnnouncementCloser:
    def __init__(self, port=9225, target_url="",
                 selector=".ui_close",
                 poll_interval=1.0, max_polls=0):
        self.port = port
        self.target_url = target_url
        self.selector = selector
        self.poll_interval = poll_interval
        self.max_polls = max_polls
        self.ws = None
        self._stopped = False

    def _connect(self):
        """连接到目标标签页。"""
        tabs = get_all_tabs(self.port)
        if not tabs:
            log.error("没有可用的标签页")
            return False

        # 根据 URL 匹配，或选择第一个
        target_tab = None
        if self.target_url:
            for tab in tabs:
                if self.target_url in tab.get("url", ""):
                    target_tab = tab
                    break
            if not target_tab:
                log.warning(f"未找到包含 '{self.target_url}' 的标签页")
                for i, tab in enumerate(tabs):
                    log.info(f"  [{i}] {tab.get('title', '(无标题)')}: {tab.get('url', '?')}")
                return False
        else:
            target_tab = tabs[0]

        ws_url = target_tab.get("webSocketDebuggerUrl")
        if not ws_url:
            log.error("标签页没有 WebSocket URL")
            return False

        try:
            self.ws = websocket.create_connection(ws_url, timeout=10)
            log.info(f"已连接到: {target_tab.get('title', '(无标题)')}")
            log.info(f"  URL: {target_tab.get('url', '?')}")
            # 启用 Runtime 域
            self.ws.send(json.dumps({"id": 1, "method": "Runtime.enable"}))
            self.ws.recv()
            return True
        except Exception as e:
            log.error(f"连接失败: {e}")
            return False

    def _close_ws(self):
        if self.ws:
            try:
                self.ws.close()
            except Exception:
                pass
            self.ws = None

    def _find_and_click(self):
        """查找并点击关闭按钮。"""
        if not self.ws or self._stopped:
            return False

        # 检测所有可能的关闭按钮
        result = cd_eval(self.ws, f"""
(function() {{
    var selector = '{self.selector}';
    var allResults = {{
        mainPage: {{ elements: [], iframeResults: [], shadowResults: [] }},
        debugInfo: {{}}
    }};
    
    // 1. 检查主页面
    var mainEls = document.querySelectorAll(selector);
    mainEls.forEach(function(el, i) {{
        var rect = el.getBoundingClientRect();
        var style = window.getComputedStyle(el);
        var isVisible = (
            el.offsetParent !== null &&
            el.offsetWidth > 0 &&
            el.offsetHeight > 0 &&
            style.display !== 'none' &&
            style.visibility !== 'hidden' &&
            parseFloat(style.opacity) > 0
        );
        allResults.mainPage.elements.push({{
            index: i,
            tag: el.tagName,
            class: el.className,
            text: (el.textContent || '').trim().slice(0, 20),
            visible: isVisible,
            rect: {{ top: rect.top, left: rect.left, width: rect.width, height: rect.height }},
            href: el.href || el.getAttribute('href'),
            title: el.title || '',
        }});
    }});
    
    // 2. 检查 iframe
    var iframes = document.querySelectorAll('iframe');
    iframes.forEach(function(iframe, i) {{
        try {{
            var doc = iframe.contentDocument || iframe.contentWindow.document;
            var iframeEls = doc.querySelectorAll(selector);
            if (iframeEls.length > 0) {{
                allResults.mainPage.iframeResults.push({{
                    iframeIndex: i,
                    iframeSrc: iframe.src || '(about:blank)',
                    count: iframeEls.length,
                    elements: Array.from(iframeEls).map(function(el, j) {{
                        var rect = el.getBoundingClientRect();
                        return {{
                            index: j,
                            text: (el.textContent || '').trim().slice(0, 20),
                            visible: el.offsetParent !== null && el.offsetWidth > 0,
                            rect: {{ top: rect.top, left: rect.left }},
                            class: el.className,
                        }};
                    }})
                }});
            }}
        }} catch(e) {{
            allResults.mainPage.iframeResults.push({{ iframeIndex: i, error: 'cross-origin: ' + e.message }});
        }}
    }});
    
    // 3. 检查 shadow DOM
    var allElements = document.querySelectorAll('*');
    allElements.forEach(function(el) {{
        if (el.shadowRoot) {{
            var shadowEls = el.shadowRoot.querySelectorAll(selector);
            if (shadowEls.length > 0) {{
                allResults.mainPage.shadowResults.push({{
                    parentTag: el.tagName,
                    count: shadowEls.length,
                    elements: Array.from(shadowEls).map(function(btn, j) {{
                        return {{
                            index: j,
                            text: (btn.textContent || '').trim().slice(0, 20),
                            visible: btn.offsetParent !== null,
                        }};
                    }})
                }});
            }}
        }}
    }});
    
    // 4. 记录页面结构信息
    allResults.debugInfo = {{
        pageTitle: document.title,
        bodyHTML: document.body ? document.body.innerHTML.slice(0, 1000) : '(no body)',
        allClasses: Array.from(document.querySelectorAll('[class]')).map(function(el) {{ return el.className; }}).slice(0, 50),
    }};
    
    return allResults;
}})()
""")

        try:
            data = json.loads(result)
            elements = data.get("result", {}).get("result", {}).get("value") or {}
        except Exception as e:
            log.error(f"解析结果失败: {e}")
            return False

        mainPage = elements.get("mainPage", {})
        
        # 输出调试信息
        elements_list = mainPage.get("elements", [])
        visible_elements = [e for e in elements_list if e.get("visible")]
        
        log.info(f"主页面: 找到 {len(elements_list)} 个 '{self.selector}' 元素，其中 {len(visible_elements)} 个可见")
        
        for el in elements_list:
            status = "✅ 可见" if el.get("visible") else "❌ 不可见"
            log.info(f"  {status}: #{el.get('index')} <{el.get('tag')}> class='{el.get('class')}' title='{el.get('title')}' text='{el.get('text')}' rect={el.get('rect')}")
        
        iframe_results = mainPage.get("iframeResults", [])
        if iframe_results:
            log.info(f"找到 {len(iframe_results)} 个 iframe 包含关闭按钮:")
            for iframe in iframe_results:
                log.info(f"  iframe[{iframe.get('iframeIndex')}]: {iframe.get('iframeSrc', '?')} - {iframe.get('count', 0)} 个元素")
                for el in iframe.get("elements", []):
                    status = "✅ 可见" if el.get("visible") else "❌ 不可见"
                    log.info(f"    {status}: #{el.get('index')} text='{el.get('text')}' class='{el.get('class')}'")
        else:
            log.info("未检测到 iframe 中的关闭按钮")
        
        shadow_results = mainPage.get("shadowResults", [])
        if shadow_results:
            log.info(f"找到 {len(shadow_results)} 个 shadow DOM 包含关闭按钮")
        
        # 输出页面标题
        debug_info = elements.get("debugInfo", {})
        log.info(f"页面标题: {debug_info.get('pageTitle', '(无)')}")
        
        # 点击可见元素
        for el in visible_elements:
            log.info(f"尝试点击: #{el['index']} <{el['tag']}> class='{el['class']}' title='{el.get('title', '')}'")
            
            # 执行点击
            click_result = cd_eval(self.ws, f"""
(function() {{
    var el = document.querySelectorAll('{self.selector}')[{el['index']}];
    if (!el) {{
        return {{ success: false, error: 'element not found' }};
    }}
    
    // 触发所有相关事件
    var events = ['mousedown', 'mouseup', 'click'];
    events.forEach(function(name) {{
        var evt = new MouseEvent(name, {{
            bubbles: true,
            cancelable: true,
            view: window,
            clientX: {el['rect']['left'] + el['rect']['width']/2},
            clientY: {el['rect']['top'] + el['rect']['height']/2},
        }});
        el.dispatchEvent(evt);
    }});
    
    // 也调用原生 click
    el.click();
    
    return {{ success: true, tagName: el.tagName, href: el.href }};
}})()
""")
            
            try:
                click_data = json.loads(click_result)
                click_info = click_data.get("result", {}).get("result", {}).get("value", {})
                if click_info.get("success"):
                    log.info(f"✅ 成功点击: {click_info.get('tagName')} href='{click_info.get('href')}'")
                    return True
                else:
                    log.error(f"点击失败: {click_info.get('error')}")
            except Exception as e:
                log.error(f"解析点击结果失败: {e}")
        
        return False

    def run(self):
        """主循环。"""
        if not self._connect():
            return

        poll_count = 0
        try:
            while not self._stopped:
                poll_count += 1
                log.info(f"[轮询 {poll_count}] 检测公告...")

                if self._find_and_click():
                    log.info("公告已关闭，继续监控...")
                    time.sleep(self.poll_interval * 2)
                    continue

                if self.max_polls and poll_count >= self.max_polls:
                    log.info(f"已达到最大轮询次数 ({self.max_polls})，退出")
                    break

                time.sleep(self.poll_interval)
        finally:
            self._close_ws()
            log.info("已断开连接")

    def stop(self):
        self._stopped = True


# ---------------------------------------------------------------------------
# 入口
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="自动关闭 Chrome 公告弹窗"
    )
    parser.add_argument("-p", "--port", type=int, default=9225,
                        help="Chrome 远程调试端口 (默认: 9225)")
    parser.add_argument("-u", "--url", type=str, default="",
                        help="目标页面 URL (包含即可匹配，留空则匹配第一个标签页)")
    parser.add_argument("-s", "--selector", type=str, default=".ui_close",
                        help="关闭按钮 CSS 选择器 (默认: .ui_close)")
    parser.add_argument("-i", "--interval", type=float, default=1.0,
                        help="轮询间隔秒数 (默认: 1.0)")
    parser.add_argument("-n", "--max-polls", type=int, default=0,
                        help="最大轮询次数 (0 = 无限)")
    parser.add_argument("-c", "--config", type=str, default="",
                        help="JSON 配置文件路径")
    parser.add_argument("--list-tabs", action="store_true",
                        help="列出所有标签页并退出")
    parser.add_argument("--debug", action="store_true",
                        help="启用调试日志")
    args = parser.parse_args()

    # 设置调试模式
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    # 加载配置文件
    config = dict(DEFAULT_CONFIG)
    if args.config:
        with open(args.config) as f:
            config.update(json.load(f))
    else:
        config.update({
            "chrome_debug_port": args.port,
            "target_url": args.url,
            "selector": args.selector,
            "poll_interval_sec": args.interval,
            "max_polls": args.max_polls,
        })

    log.info("=" * 50)
    log.info("公告自动关闭工具启动")
    log.info(f"  Chrome 调试端口: {config['chrome_debug_port']}")
    log.info(f"  目标 URL: {config['target_url'] or '(全部标签页)'}")
    log.info(f"  选择器: {config['selector']}")
    log.info(f"  轮询间隔: {config['poll_interval_sec']}s")
    log.info(f"  最大轮询: {config['max_polls'] or '无限'}")
    log.info("=" * 50)

    # 如果要求列出标签页
    if args.list_tabs:
        tabs = requests.get(f"http://localhost:{config['chrome_debug_port']}/json", timeout=5).json()
        log.info(f"当前打开的标签页 ({len(tabs)} 个):")
        for i, tab in enumerate(tabs):
            log.info(f"  [{i}] {tab.get('title', '(无标题)')}: {tab.get('url', '?')}")
        return

    closer = AnnouncementCloser(
        port=config["chrome_debug_port"],
        target_url=config["target_url"],
        selector=config["selector"],
        poll_interval=config["poll_interval_sec"],
        max_polls=config["max_polls"],
    )

    # 监听 Ctrl+C
    def handle_sigint(sig, frame):
        log.info("\n收到停止信号，退出...")
        closer.stop()
    signal.signal(signal.SIGINT, handle_sigint)

    closer.run()


if __name__ == "__main__":
    main()
