#!/usr/bin/env python3
"""기록·서류 화면 → A4 인쇄 레이아웃 확인 (교사용 포털)."""
import argparse, json, os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__)); WS = os.path.dirname(HERE)
IPHONE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True); ap.add_argument("--password", required=True)
    ap.add_argument("--tag", default="docs")
    a = ap.parse_args()
    out = os.path.join(WS, "_shots"); os.makedirs(out, exist_ok=True)
    res, errs = {}, []
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                            is_mobile=True, has_touch=True, user_agent=IPHONE_UA, locale="ko-KR")
        page = ctx.new_page()
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(a.base, wait_until="domcontentloaded", timeout=180_000)
        page.wait_for_selector("#lockform", timeout=90_000)
        page.fill("#pw", a.password); page.click("#go")
        page.wait_for_selector("text=알림장", timeout=180_000); page.wait_for_timeout(1200)

        # 교사용 탭
        page.evaluate("""() => Array.from(document.querySelectorAll('button.mode'))
            .find(e => e.innerText.includes('교사용')).click()""")
        page.wait_for_timeout(1200)

        # 6개 분류 서류·기록 → 열람하기
        ok = page.evaluate("""() => {
            const card = Array.from(document.querySelectorAll('button,a'))
              .filter(e => e.offsetParent !== null && e.innerText.includes('6개 분류 서류'));
            for (const c of card) { c.click(); return true; }
            return false; }""")
        page.wait_for_timeout(1800)
        res["open_docs"] = ok
        btns = page.evaluate("""() => Array.from(document.querySelectorAll('button'))
            .filter(e => e.offsetParent !== null).map(e => e.innerText.trim())
            .filter(t => /A4|인쇄|저장/.test(t))""")
        res["buttons"] = sorted(set(btns))[:10]
        res["text_head"] = page.inner_text("body")[:260].replace("\n", " | ")
        page.screenshot(path=os.path.join(out, f"{a.tag}_docs.png"))

        # A4 인쇄 버튼 클릭 → 인쇄 레이아웃
        clicked = page.evaluate("""() => {
            const el = Array.from(document.querySelectorAll('button'))
              .find(e => e.offsetParent !== null && /A4/.test(e.innerText));
            if (!el) return false; el.click(); return true; }""")
        page.wait_for_timeout(1500)
        res["a4_clicked"] = clicked
        page.emulate_media(media="print")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(out, f"{a.tag}_print.png"), full_page=False)
        try:
            page.pdf(path=os.path.join(out, f"{a.tag}_a4.pdf"), format="A4", print_background=True)
            res["pdf"] = True
        except Exception as e:
            res["pdf"] = str(e)
        page.emulate_media(media="screen")
        res["errors"] = errs
        b.close()
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.exit(main())
