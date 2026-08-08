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
    "poll_interval_sec": 2.0,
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
def get_ws_url(port, url=""):
    """获取可连接的 WebSocket CDP 地址。"""
    try:
        tabs = requests.get(f"http://localhost:{port}/json", timeout=5).json()
    except Exception as e:
        log.error(f"无法连接 Chrome (端口 {port}): {e}")
        return None

    if not url:
        for tab in tabs:
            if tab.get("webSocketDebuggerUrl"):
                return tab["webSocketDebuggerUrl"]
        return None

    for tab in tabs:
        if url in tab.get("url", "") and tab.get("webSocketDebuggerUrl"):
            log.info(f"匹配到标签页: {tab.get('title')}")
            log.info(f"  URL: {tab['url']}")
            return tab["webSocketDebuggerUrl"]

    log.warning(f"未找到包含 '{url}' 的标签页，当前打开的标签页:")
    for tab in tabs:
        log.info(f"  - {tab.get('title', '(无标题)')}: {tab.get('url', '?')}")
    return None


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
                 poll_interval=2.0, max_polls=0):
        self.port = port
        self.target_url = target_url
        self.selector = selector
        self.poll_interval = poll_interval
        self.max_polls = max_polls
        self.ws = None
        self._stopped = False

    def _connect(self):
        ws_url = get_ws_url(self.port, self.target_url)
        if not ws_url:
            return False
        try:
            self.ws = websocket.create_connection(ws_url, timeout=10)
            log.info(f"已连接到 CDP: {ws_url}")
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

    def _try_close(self):
        """尝试查找并点击关闭按钮，返回是否成功。"""
        if not self.ws or self._stopped:
            return False

        # 查找所有匹配的元素并检查可见性
        result = cd_eval(self.ws,
            f"""
            (function() {{
                const els = Array.from(document.querySelectorAll('{self.selector}'));
                return els.map(el => ({{
                    tag: el.tagName,
                    text: el.textContent?.trim().slice(0, 20),
                    visible: el.offsetParent !== null &&
                             el.offsetWidth > 0 &&
                             el.offsetHeight > 0,
                    href: el.href || el.getAttribute('href'),
                }}));
            }})()
            """
        )

        try:
            data = json.loads(result)
        except Exception:
            return False

        elems = data.get("result", {}).get("result", {}).get("value") or []
        visible = [e for e in elems if e.get("visible")]

        if not visible:
            return False

        target = visible[0]
        log.info(f"发现公告关闭按钮: <{target['tag']}> text='{target['text']}' href='{target['href']}'")

        # 执行点击
        try:
            cd_eval(self.ws,
                f"document.querySelectorAll('{self.selector}')[0].click()"
            )
            log.info("✅ 已点击关闭按钮")
            return True
        except Exception as e:
            log.error(f"点击失败: {e}")
            return False

    def run(self):
        """主循环：连接 → 轮询检测 → 自动关闭。"""
        if not self._connect():
            return

        poll_count = 0
        try:
            while not self._stopped:
                poll_count += 1
                log.info(f"[轮询 {poll_count}] 检测公告...")

                if self._try_close():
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
    parser.add_argument("-i", "--interval", type=float, default=2.0,
                        help="轮询间隔秒数 (默认: 2.0)")
    parser.add_argument("-n", "--max-polls", type=int, default=0,
                        help="最大轮询次数 (0 = 无限)")
    parser.add_argument("-c", "--config", type=str, default="",
                        help="JSON 配置文件路径")
    args = parser.parse_args()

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
