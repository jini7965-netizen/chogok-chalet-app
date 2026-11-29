#!/usr/bin/env python3
"""잠금 해제 후 플랫폼 내부 기능(교사용 포털·원아 명단·A4 인쇄) 확인용 탐색/검증 스크립트."""
import argparse
import json
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(HERE)
IPHONE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1")


def unlock(page, base, password):
    page.goto(base, wait_until="domcontentloaded", timeout=180_000)
    page.wait_for_selector("#lockform", timeout=90_000)
    page.fill("#pw", password)
    page.click("#go")
    page.wait_for_selector("text=알림장", timeout=180_000)
    page.wait_for_timeout(1200)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--password", required=True)
    ap.add_argument("--tag", default="deep")
    ap.add_argument("--dump", action="store_true")
    args = ap.parse_args()
    outdir = os.path.join(WS, "_shots")
    os.makedirs(outdir, exist_ok=True)

    errors = []
    res = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                            is_mobile=True, has_touch=True, user_agent=IPHONE_UA, locale="ko-KR")
        page = ctx.new_page()
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))

        unlock(page, args.base, args.password)

        if args.dump:
            items = page.evaluate("""() => Array.from(document.querySelectorAll('button,a,[role=tab],.tab,.tile'))
              .filter(el => el.offsetParent !== null)
              .slice(0, 80)
              .map(el => ({tag: el.tagName, cls: (el.className||'').toString().slice(0,40),
                           txt: (el.innerText||'').trim().slice(0,30)}))""")
            res["dump"] = items

        # 1) 교사용 탭
        tabs = page.evaluate("""() => Array.from(document.querySelectorAll('*')).filter(e =>
             e.children.length === 0 && (e.textContent||'').trim() === '교사용').map(e => e.tagName+'.'+(e.className||''))""")
        res["teacher_tab_candidates"] = tabs
        page.get_by_text("교사용", exact=True).first.click()
        page.wait_for_timeout(1500)
        ttext = page.inner_text("body")
        res["teacher_portal"] = {k: (k in ttext) for k in ("교사용", "교사 자료", "교사자료", "원아 명단", "보육일지", "운영일지")}
        page.screenshot(path=os.path.join(outdir, f"{args.tag}_teacher.png"))

        # 2) 교사 자료(문서) 열기
        opened_docs = {}
        for label in ("교사 자료", "교사자료", "교직원 문서"):
            loc = page.get_by_text(label, exact=False).first
            if loc.count():
                try:
                    loc.click()
                    page.wait_for_timeout(1500)
                    opened_docs[label] = True
                    break
                except Exception as e:
                    opened_docs[label] = f"click-fail: {e}"
        ttext2 = page.inner_text("body")
        res["docs_view"] = {
            "opened": opened_docs,
            "has_doc_rows": ("문서" in ttext2),
            "text_len": len(ttext2),
        }
        page.screenshot(path=os.path.join(outdir, f"{args.tag}_docs.png"))

        # 3) A4 인쇄 경로 — 인쇄/A4 버튼 존재 여부와 인쇄용 CSS
        btns = page.evaluate("""() => Array.from(document.querySelectorAll('button,a'))
            .filter(el => el.offsetParent !== null)
            .map(el => (el.innerText||'').trim()).filter(t => t && /인쇄|A4|PDF/.test(t))""")
        res["print_buttons"] = sorted(set(btns))[:20]
        res["print_css"] = page.evaluate("""() => Array.from(document.styleSheets).some(s => {
            try { return Array.from(s.cssRules).some(r => r.cssText && r.cssText.includes('@media print')); }
            catch(e){ return false; } })""")

        # 4) 인쇄 미리보기(A4) PDF 생성 — 실제 A4 인쇄가 되는지 증거
        try:
            page.emulate_media(media="print")
            page.wait_for_timeout(300)
            page.pdf(path=os.path.join(outdir, f"{args.tag}_a4.pdf"), format="A4", print_background=True)
            page.emulate_media(media="screen")
            res["a4_pdf"] = True
        except Exception as e:
            res["a4_pdf"] = f"fail: {e}"

        # 5) 원아 명단 확인: 교사용 화면에서 반/원아 데이터 노출
        res["roster_present"] = page.evaluate("""() => {
            const t = document.body.innerText;
            return ['꽃잎반','새싹반','잎새반','풀잎반'].filter(x => t.includes(x)).length; }""")

        res["console_errors"] = errors
        b.close()

    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.exit(main())
