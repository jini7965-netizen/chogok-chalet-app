#!/usr/bin/env python3
"""오프라인 동작 + 매니페스트/서비스워커 설치 확인."""
import argparse, json, os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__)); WS = os.path.dirname(HERE)
IPHONE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True); ap.add_argument("--password", required=True)
    a = ap.parse_args()
    out = os.path.join(WS, "_shots"); os.makedirs(out, exist_ok=True)
    res = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, user_agent=IPHONE_UA, locale="ko-KR")
        pg = ctx.new_page()
        pg.goto(a.base, wait_until="load", timeout=180_000)
        pg.wait_for_selector("#lockform", timeout=90_000)

        # 서비스워커 등록·활성화 대기
        res["sw_registered"] = pg.evaluate("""async () => {
            if (!('serviceWorker' in navigator)) return 'unsupported';
            const reg = await navigator.serviceWorker.getRegistration();
            return reg ? (reg.active ? 'active' : 'installing') : 'none'; }""")
        # SW 활성화 + index.html 캐시 저장 대기 (실제 사용자는 두 번째 방문부터 제어됨)
        pg.evaluate("() => navigator.serviceWorker.ready")
        pg.wait_for_timeout(4000)
        pg.reload(wait_until="load", timeout=180_000)
        pg.wait_for_selector("#lockform", timeout=90_000)
        pg.wait_for_timeout(3000)
        res["controller"] = pg.evaluate("() => !!(navigator.serviceWorker && navigator.serviceWorker.controller)")
        res["cached_index"] = pg.evaluate("""async () => {
            const names = await caches.keys();
            for (const n of names) {
                const c = await caches.open(n);
                const k = await c.keys();
                if (k.some(r => r.url.endsWith('index.html') || r.url.endsWith('/'))) return n + ':' + k.length;
            }
            return 'none'; }""")
        mf = pg.evaluate("""async () => {
            const r = await fetch('./manifest.webmanifest'); const j = await r.json();
            const link = document.querySelector('link[rel=manifest]');
            return {href: link && link.getAttribute('href'), name: j.name, short: j.short_name,
                    display: j.display, start: j.start_url, icons: (j.icons||[]).length}; }""")
        res["manifest"] = mf
        res["apple_touch_icon"] = pg.evaluate("() => !!document.querySelector('link[rel=\"apple-touch-icon\"]')")
        res["theme_color"] = pg.evaluate("() => (document.querySelector('meta[name=theme-color]')||{}).content")

        # 오프라인 전환 후 새로고침
        ctx.set_offline(True)
        try:
            pg.reload(wait_until="domcontentloaded", timeout=60_000)
            pg.wait_for_selector("#lockform", timeout=30_000)
            res["offline_reload_ok"] = True
        except Exception as e:
            res["offline_reload_ok"] = f"fail: {e}"
        pg.screenshot(path=os.path.join(out, "offline_lock.png"))
        ctx.set_offline(False)

        # 오프라인 상태에서도 복호화가 되는지(잠금 해제)
        try:
            pg.uncheck("#remember")
            pg.fill("#pw", a.password)
            pg.click("#go")
            pg.wait_for_selector("text=알림장", timeout=90_000)
            res["offline_unlock_ok"] = True
        except Exception as e:
            res["offline_unlock_ok"] = f"fail: {str(e)[:120]}"
        b.close()
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.exit(main())
