#!/usr/bin/env python3
"""배포 확인용 화면 캡처 — 아이폰(390×844) 4장 + PC 1장."""
import argparse, json, os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__)); WS = os.path.dirname(HERE)
IPHONE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1")
PC_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True); ap.add_argument("--password", required=True)
    ap.add_argument("--outdir", default=os.path.join(WS, "_shots", "final"))
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    res = {}

    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, user_agent=IPHONE_UA, locale="ko-KR")
        pg = ctx.new_page()
        pg.goto(a.base, wait_until="domcontentloaded", timeout=180_000)
        pg.wait_for_selector("#lockform", timeout=90_000); pg.wait_for_timeout(900)
        pg.screenshot(path=os.path.join(a.outdir, "m1_lock.png"))

        pg.fill("#pw", "0000"); pg.click("#go"); pg.wait_for_timeout(1500)
        pg.screenshot(path=os.path.join(a.outdir, "m2_wrong.png"))
        res["wrong_msg"] = pg.inner_text("#msg")

        pg.wait_for_function("!document.querySelector('#go').disabled", timeout=15000)
        pg.uncheck("#remember")
        pg.fill("#pw", a.password); pg.click("#go")
        pg.wait_for_selector("text=알림장", timeout=180_000); pg.wait_for_timeout(1500)
        pg.screenshot(path=os.path.join(a.outdir, "m3_home.png"))

        pg.evaluate("() => Array.from(document.querySelectorAll('button.mode')).find(e=>e.innerText.includes('교사용')).click()")
        pg.wait_for_timeout(1200)
        pg.screenshot(path=os.path.join(a.outdir, "m4_teacher.png"))

        pg.evaluate("""() => { const el=Array.from(document.querySelectorAll('.dock-item')).find(e=>e.innerText.includes('출석체크')); el&&el.click(); }""")
        pg.wait_for_timeout(1400)
        pg.screenshot(path=os.path.join(a.outdir, "m5_roster.png"))
        ctx.close()

        ctx2 = b.new_context(viewport={"width": 1440, "height": 900}, user_agent=PC_UA, locale="ko-KR")
        pg2 = ctx2.new_page()
        pg2.goto(a.base, wait_until="domcontentloaded", timeout=180_000)
        pg2.wait_for_selector("#lockform", timeout=90_000); pg2.wait_for_timeout(900)
        pg2.screenshot(path=os.path.join(a.outdir, "pc1_lock.png"))
        pg2.uncheck("#remember")
        pg2.fill("#pw", a.password); pg2.click("#go")
        pg2.wait_for_selector("text=알림장", timeout=180_000); pg2.wait_for_timeout(1500)
        pg2.screenshot(path=os.path.join(a.outdir, "pc2_open.png"))
        ctx2.close(); b.close()
    res["dir"] = a.outdir
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.exit(main())
