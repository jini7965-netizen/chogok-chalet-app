#!/usr/bin/env python3
"""잠금 해제 후 A4 인쇄(A4 공문서 양식) 결과를 PDF로 뽑아 확인한다."""
import argparse, json, os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__)); WS = os.path.dirname(HERE)
IPHONE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True); ap.add_argument("--password", required=True)
    ap.add_argument("--tag", default="a4")
    a = ap.parse_args()
    out = os.path.join(WS, "_shots"); os.makedirs(out, exist_ok=True)

    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                            is_mobile=True, has_touch=True, user_agent=IPHONE_UA, locale="ko-KR")
        pg = ctx.new_page()
        pg.goto(a.base, wait_until="domcontentloaded", timeout=180_000)
        pg.wait_for_selector("#lockform", timeout=90_000)
        pg.fill("#pw", a.password); pg.click("#go")
        pg.wait_for_selector("text=알림장", timeout=180_000); pg.wait_for_timeout(1200)
        pg.evaluate("() => Array.from(document.querySelectorAll('button.mode')).find(e=>e.innerText.includes('교사용')).click()")
        pg.wait_for_timeout(900)
        pg.evaluate("""() => { const c=Array.from(document.querySelectorAll('button,a'))
            .filter(e=>e.offsetParent!==null&&e.innerText.includes('6개 분류 서류')); c[0]&&c[0].click(); }""")
        pg.wait_for_timeout(1700)
        ok = pg.evaluate("""() => { const A4=window.DOCS_A4; if(!A4||!A4.preview) return false;
            A4.preview(); return document.body.classList.contains('print-a4'); }""")
        pg.wait_for_timeout(500)
        pdf = os.path.join(out, f"{a.tag}.pdf")
        pg.pdf(path=pdf, format="A4", print_background=True)
        res = {"a4_preview": ok, "pdf": pdf, "bytes": os.path.getsize(pdf)}
        try:
            import pymupdf
            d = pymupdf.open(pdf)
            res["pages"] = d.page_count
            png = os.path.join(out, f"{a.tag}_page1.png")
            d[0].get_pixmap(dpi=110).save(png)
            res["page1_png"] = png
        except Exception as e:
            res["pdf_render"] = str(e)
        b.close()
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.exit(main())
