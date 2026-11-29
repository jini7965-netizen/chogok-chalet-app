#!/usr/bin/env python3
"""'이 기기에서 잠금 기억하기' + 잠그기 버튼 흐름 검증."""
import argparse, json, os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(HERE)
IPHONE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--password", required=True)
    ap.add_argument("--tag", default="remember")
    args = ap.parse_args()
    outdir = os.path.join(WS, "_shots")
    os.makedirs(outdir, exist_ok=True)
    errs, res = [], {}

    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, user_agent=IPHONE_UA, locale="ko-KR")
        page = ctx.new_page()
        page.on("pageerror", lambda e: errs.append(str(e)))

        page.goto(args.base, wait_until="domcontentloaded", timeout=180_000)
        page.wait_for_selector("#lockform", timeout=90_000)
        page.check("#remember")
        page.fill("#pw", args.password)
        page.click("#go")
        page.wait_for_selector("text=알림장", timeout=180_000)
        page.wait_for_timeout(1500)
        res["stored"] = page.evaluate("!!localStorage.getItem('cg_chalet_key_v1')")
        res["lock_button"] = page.evaluate("!!document.getElementById('__cg_lock_host')")

        # 새로고침 → 비밀번호 없이 자동으로 열려야 함
        page.reload(wait_until="domcontentloaded", timeout=180_000)
        page.wait_for_timeout(1000)
        try:
            page.wait_for_selector("text=알림장", timeout=90_000)
            auto = True
        except Exception:
            auto = False
        res["auto_unlock_after_reload"] = auto
        page.wait_for_timeout(1200)
        res["lock_button_after_reload"] = page.evaluate("!!document.getElementById('__cg_lock_host')")
        page.screenshot(path=os.path.join(outdir, f"{args.tag}_auto.png"))

        # 잠그기 버튼 두 번 탭 → 잠금 화면으로
        page.evaluate("""() => {
            const host = document.getElementById('__cg_lock_host');
            const btn = host.shadowRoot.querySelector('button');
            btn.click();
        }""")
        page.wait_for_timeout(200)
        armed = page.evaluate("""() => {
            const host = document.getElementById('__cg_lock_host');
            return host.shadowRoot.querySelector('button').className; }""")
        res["arm_class"] = armed
        page.screenshot(path=os.path.join(outdir, f"{args.tag}_armed.png"))
        page.evaluate("""() => {
            const host = document.getElementById('__cg_lock_host');
            host.shadowRoot.querySelector('button').click();
        }""")
        page.wait_for_timeout(2500)
        res["back_to_lock"] = page.query_selector("#lockform") is not None
        res["storage_cleared"] = page.evaluate("!localStorage.getItem('cg_chalet_key_v1')")
        page.screenshot(path=os.path.join(outdir, f"{args.tag}_relocked.png"))
        res["errors"] = errs
        b.close()
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.exit(main())
