#!/usr/bin/env python3
"""배포 확인 이미지 합성 — downloads/초곡샬레_플랫폼_웹배포.png"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(HERE)
SHOTS = os.path.join(WS, "_shots", "final")
FONT = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"
OUT = os.path.join(WS, "..", "..", "downloads", "초곡샬레_플랫폼_웹배포.png")

CREAM = (250, 247, 240)
INK = (43, 51, 58)
MUTED = (120, 113, 95)
SAGE = (95, 122, 97)
SAGE_DEEP = (68, 92, 70)
TERRA = (201, 109, 81)


def f(size):
    return ImageFont.truetype(FONT, size)


def shadowed(im, radius, blur=18, alpha=60, pad=28):
    w, h = im.size
    canvas = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    d.rounded_rectangle([pad, pad + 6, pad + w, pad + h + 6], radius=radius, fill=(36, 48, 60, alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(sh)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w, h], radius=radius, fill=255)
    canvas.paste(im, (pad, pad), mask)
    return canvas


def main():
    phones = [("m1_lock.png", "① 잠금 화면 — 비밀번호 필요"),
              ("m2_wrong.png", "② 틀린 비밀번호는 차단"),
              ("m3_home.png", "③ 잠금 해제 → 홈 (15종 업무)"),
              ("m5_roster.png", "④ 원아 출석명단 · 8학급 31명")]
    pcs = [("pc1_lock.png", "PC 잠금 화면"), ("pc2_open.png", "PC 잠금 해제")]

    pw, ph = 335, 726
    gap = 30
    margin = 64
    W = margin * 2 + pw * 4 + gap * 3
    header_h = 200

    imgs = []
    for name, cap in phones:
        im = Image.open(os.path.join(SHOTS, name)).convert("RGB").resize((pw, ph), Image.LANCZOS)
        imgs.append((shadowed(im, 30), cap))

    pcs_imgs = []
    pcw = int((W - margin * 2 - gap) / 2)
    pch = int(900 * pcw / 1440)
    for name, cap in pcs:
        im = Image.open(os.path.join(SHOTS, name)).convert("RGB").resize((pcw, pch), Image.LANCZOS)
        pcs_imgs.append((shadowed(im, 14, blur=14, alpha=48, pad=22), cap))

    rows_h = imgs[0][0].size[1] + 46 + pcs_imgs[0][0].size[1] + 46
    H = header_h + rows_h + margin

    canvas = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(canvas)

    # 배경 워시
    wash = Image.new("RGB", (W, H), CREAM)
    wd = ImageDraw.Draw(wash)
    wd.ellipse([-300, -420, 700, 380], fill=(243, 236, 222))
    wash = wash.filter(ImageFilter.GaussianBlur(120))
    canvas = Image.blend(canvas, wash, 0.85)
    d = ImageDraw.Draw(canvas)

    # 헤더
    d.text((margin, 58), "초곡샬레어린이집 · 아이폰 앱 배포 완료", font=f(44), fill=INK)
    d.text((margin + 2, 120), "AES-256-GCM 암호화 잠금 · 홈 화면에 추가해 앱처럼 사용",
           font=f(24), fill=MUTED)
    d.rounded_rectangle([margin, 160, margin + 810, 160 + 2], radius=1, fill=(226, 217, 200))
    d.text((margin, 168), "jini7965-netizen.github.io/chogok-chalet-app", font=f(22), fill=SAGE_DEEP)

    # 아이폰 4장
    x = margin
    y = header_h
    for img, cap in imgs:
        canvas.paste(img, (x - 28, y - 28), img)
        tw = d.textlength(cap, font=f(21))
        d.text((x + pw / 2 - tw / 2, y + ph + 18), cap, font=f(21), fill=INK)
        x += pw + gap

    # PC 2장
    y2 = header_h + imgs[0][0].size[1] + 46
    x = margin
    for img, cap in pcs_imgs:
        canvas.paste(img, (x - 22, y2 - 22), img)
        d.text((x + pcw / 2 - d.textlength(cap, font=f(20)) / 2, y2 + pch + 14),
               cap, font=f(20), fill=MUTED)
        x += pcw + gap

    canvas.save(OUT, optimize=True)
    print(OUT, canvas.size)


if __name__ == "__main__":
    main()
