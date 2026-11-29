#!/usr/bin/env python3
"""초곡샬레어린이집 앱 아이콘 생성 — 따뜻한 세이지 그린 + 크림 + 테라코타.
1024 캔버스에서 그린 뒤 512/192/180 으로 다운스케일(수퍼샘플링).
"""
import math
from PIL import Image, ImageDraw, ImageFilter

S = 1024
SS = 2
W = S * SS

CREAM = (250, 247, 240)
SAGE_TOP = (122, 150, 118)
SAGE_BOT = (60, 84, 64)
TERRA = (201, 109, 81)
TERRA_LT = (224, 138, 107)


def gradient(size):
    img = Image.new("RGB", (size, size))
    d = ImageDraw.Draw(img)
    top, bot = SAGE_TOP, SAGE_BOT
    for y in range(size):
        t = y / (size - 1)
        t = t ** 1.15
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        d.line([(0, y), (size, y)], fill=c)
    return img


def radial_glow(size, cx, cy, r, color, alpha):
    layer = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(layer)
    steps = 40
    for i in range(steps, 0, -1):
        rr = r * i / steps
        a = int(alpha * (1 - i / steps) ** 1.6)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=a)
    glow = Image.new("RGB", (size, size), color)
    return layer, glow


def rounded_polygon(points, radius, size):
    """꼭짓점을 둥글게 만든 다각형 마스크."""
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    d.polygon(points, fill=255)
    for p in points:
        d.ellipse([p[0] - radius, p[1] - radius, p[0] + radius, p[1] + radius], fill=255)
    return m


def leaf(size, cx, cy, w, h, angle, color):
    """회전한 잎 하나를 (size,size) 레이어에 그림."""
    pad = int(max(w, h) * 1.6)
    lay = Image.new("RGBA", (pad * 2, pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse([pad - w / 2, pad - h / 2, pad + w / 2, pad + h / 2], fill=color + (255,))
    lay = lay.rotate(angle, resample=Image.BICUBIC, expand=False)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(lay, (int(cx) - pad, int(cy) - pad), lay)
    return out


def build():
    base = gradient(W).convert("RGBA")

    # 위쪽 따뜻한 빛
    mask, glow = radial_glow(W, W * 0.22, W * 0.10, W * 0.75, (255, 246, 226), 70)
    base = Image.composite(glow, base, mask)

    # ---- 집 (오각형 실루엣) ----
    left, right = 0.228 * W, 0.772 * W
    apex_y, eave_y, base_y = 0.243 * W, 0.482 * W, 0.752 * W
    rr = 0.058 * W
    house = Image.new("L", (W, W), 0)
    dh = ImageDraw.Draw(house)
    dh.polygon([(0.5 * W, apex_y), (right, eave_y), (right, base_y - rr),
                (left, base_y - rr), (left, eave_y)], fill=255)
    dh.rounded_rectangle([left, base_y - 2 * rr, right, base_y], radius=rr, fill=255)
    ar = 0.026 * W
    dh.ellipse([0.5 * W - ar, apex_y - ar, 0.5 * W + ar, apex_y + ar], fill=255)
    base.paste(Image.new("RGBA", (W, W), CREAM + (255,)), (0, 0), house)

    # ---- 문 (테라코타 아치) ----
    door = Image.new("L", (W, W), 0)
    dd = ImageDraw.Draw(door)
    dx0, dx1 = 0.437 * W, 0.563 * W
    dy0, dy1 = 0.585 * W, 0.760 * W
    r = (dx1 - dx0) / 2
    dd.rounded_rectangle([dx0, dy0, dx1, dy1], radius=r, fill=255)
    dd.rectangle([dx0, dy0 + r, dx1, dy1], fill=255)
    door_img = Image.new("RGBA", (W, W), TERRA + (255,))
    base.paste(door_img, (0, 0), door)

    # ---- 새싹 ----
    stem = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ds = ImageDraw.Draw(stem)
    ds.line([(0.5 * W, 0.300 * W), (0.5 * W, 0.185 * W)],
            fill=TERRA_LT + (255,), width=int(0.030 * W))
    base = Image.alpha_composite(base, stem)

    base = Image.alpha_composite(base, leaf(W, 0.428 * W, 0.220 * W, 0.096 * W, 0.160 * W, 42, TERRA_LT))
    base = Image.alpha_composite(base, leaf(W, 0.572 * W, 0.182 * W, 0.086 * W, 0.144 * W, -36, TERRA_LT))

    # 아주 옅은 비네트로 가장자리 정리
    vig = Image.new("L", (W, W), 0)
    dv = ImageDraw.Draw(vig)
    dv.rectangle([0, 0, W, W], fill=40)
    dv.ellipse([-0.18 * W, -0.18 * W, 1.18 * W, 1.18 * W], fill=0)
    vig = vig.filter(ImageFilter.GaussianBlur(0.06 * W))
    dark = Image.new("RGBA", (W, W), (30, 45, 33, 255))
    base = Image.composite(dark, base, vig)

    out = {}
    big = base.convert("RGB").resize((S, S), Image.LANCZOS)
    for name, size in (("icon-512.png", 512), ("icon-192.png", 192), ("apple-touch-icon.png", 180)):
        out[name] = big.resize((size, size), Image.LANCZOS)
    return out


if __name__ == "__main__":
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    dst = os.path.join(os.path.dirname(here))
    for name, im in build().items():
        im.save(os.path.join(dst, name), optimize=True)
        print(name, im.size)
