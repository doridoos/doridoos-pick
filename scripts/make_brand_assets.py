#!/usr/bin/env python3
"""단가연구소 브랜드 이미지 생성 (Pillow + Pretendard OTF, 한글 깨짐 0).

출력:
  - work/pick-hub/assets/og.png        (1200×630 OG 이미지)
  - downloads/unitlab-profile.png      (800×800 프로필 이미지 — 유튜브·X 리브랜딩용)

사용법: python3 work/pick-hub/scripts/make_brand_assets.py
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent          # work/pick-hub
WS = ROOT.parent.parent                                 # /workspace
FONT_DIR = WS / "work" / "yt-doridoos"
OUT_OG = ROOT / "assets" / "og.png"
OUT_PROFILE = WS / "downloads" / "unitlab-profile.png"

BRAND = "단가연구소"
HANDLE = "doridoos"
TAGLINE = "사기 전에 딱 1분"
TAGLINE2 = "번호 누르면 바로 비교표 & 링크"
DOMAIN = "pick.doridoos.store"

WHITE = (255, 255, 255, 255)
ICE = (207, 227, 255, 255)
BLUE = (125, 175, 255, 255)
BLUE_STRONG = (61, 139, 255)
MINT = (46, 230, 182)


def font(weight, size):
    return ImageFont.truetype(str(FONT_DIR / f"Pretendard-{weight}.otf"), size)


def gradient_bg(w, h, c_tl, c_br, c_tr=None, c_bl=None):
    tl = np.array(c_tl, dtype=np.float64)
    br = np.array(c_br, dtype=np.float64)
    tr = np.array(c_tr if c_tr is not None else c_tl, dtype=np.float64)
    bl = np.array(c_bl if c_bl is not None else c_br, dtype=np.float64)
    xs = np.linspace(0, 1, w)[None, :, None]
    ys = np.linspace(0, 1, h)[:, None, None]
    top = tl * (1 - xs) + tr * xs
    bot = bl * (1 - xs) + br * xs
    return top * (1 - ys) + bot * ys


def add_radial(arr, cx, cy, radius, color, strength):
    h, w, _ = arr.shape
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / radius
    fall = np.clip(1 - d, 0, 1) ** 2
    col = np.array(color, dtype=np.float64)
    glow = fall[..., None] * col[None, None, :] * strength
    return 255 - (255 - arr) * (255 - np.clip(glow, 0, 255)) / 255


def to_img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def vgradient_fill(size, mask, c1, c2):
    w, h = size
    g = to_img(gradient_bg(w, h, c1, c2, c_tr=c1, c_bl=c2)).convert("RGBA")
    g.putalpha(mask)
    return g


def draw_d_won_mark(canvas, cx, cy, radius):
    """원형 D+₩ 마크 — 사이트 로고(assets/logo.png)와 같은 결."""
    W, H = canvas.size
    S = 2  # supersample factor for crisp edges
    w, h = W * S, H * S

    def sc(v):
        return int(round(v * S))

    layer = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # disc fill (radial-ish: disc + top-left highlight)
    r = radius
    d.ellipse([sc(cx - r), sc(cy - r), sc(cx + r), sc(cy + r)], fill=(11, 26, 49, 255))
    inner = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    idraw = ImageDraw.Draw(inner)
    idraw.ellipse([sc(cx - r * 0.72), sc(cy - r * 0.78), sc(cx + r * 0.28), sc(cy + r * 0.22)],
                  fill=(38, 92, 178, 110))
    inner = inner.filter(ImageFilter.GaussianBlur(radius=sc(r * 0.22)))
    mask = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mask).ellipse([sc(cx - r), sc(cy - r), sc(cx + r), sc(cy + r)], fill=255)
    inner.putalpha(Image.composite(inner.getchannel("A"), Image.new("L", inner.size, 0), mask))
    layer = Image.alpha_composite(layer, inner)

    # outer ring
    d = ImageDraw.Draw(layer)
    d.ellipse([sc(cx - r), sc(cy - r), sc(cx + r), sc(cy + r)], outline=BLUE_STRONG + (235,), width=sc(2.4))

    # D
    fD = font("Black", sc(r * 1.42))
    md = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(md).text((sc(cx - r * 0.16), sc(cy - r * 0.02)), "D", font=fD, fill=255, anchor="mm")
    d_img = vgradient_fill((W * S, H * S), md, (255, 255, 255), (176, 222, 255))
    layer = Image.alpha_composite(layer, d_img)

    # badge (mint → blue) with ₩
    br = r * 0.30
    bx, by = cx + r * 0.36, cy + r * 0.26
    bm = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(bm).ellipse([sc(bx - br), sc(by - br), sc(bx + br), sc(by + br)], fill=255)
    badge = vgradient_fill((W * S, H * S), bm, (100, 238, 200), (44, 152, 255))
    layer = Image.alpha_composite(layer, badge)
    # soften badge edge with glow inside disc
    glow = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([sc(bx - br * 1.15), sc(by - br * 1.15), sc(bx + br * 1.15), sc(by + br * 1.15)],
                                 fill=(40, 225, 175, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=sc(r * 0.07)))
    layer = Image.alpha_composite(glow, layer)

    fW = font("Black", sc(br * 1.38))
    mw = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(mw).text((sc(bx), sc(by + br * 0.04)), "₩", font=fW, fill=255, anchor="mm")
    won = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    won.paste((9, 22, 40, 255), mask=mw)
    layer = Image.alpha_composite(layer, won)

    layer = layer.resize((W, H), Image.LANCZOS)
    canvas.alpha_composite(layer)
    return canvas


def base_canvas(w, h, ring_center=None, ring_radii=()):
    arr = gradient_bg(w, h, (8, 19, 37), (17, 38, 66), c_tr=(11, 25, 47), c_bl=(14, 33, 58))
    arr = add_radial(arr, w * 0.14, h * 0.10, w * 0.80, (45, 110, 230), 0.30)
    arr = add_radial(arr, w * 0.92, h * 1.02, w * 0.70, (30, 215, 170), 0.22)
    img = to_img(arr).convert("RGBA")

    if ring_center and ring_radii:
        ring = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        rd = ImageDraw.Draw(ring)
        cx, cy = ring_center
        for rad, alpha in ring_radii:
            rd.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(120, 170, 255, alpha), width=2)
        img = Image.alpha_composite(img, ring)
    return img


def text_layer(size, text, fnt, xy, anchor="la"):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).text(xy, text, font=fnt, fill=255, anchor=anchor)
    return m


def make_og(out=OUT_OG):
    W, H = 1200, 630
    mark_cx, mark_cy, mark_r = 1052, 315, 150
    img = base_canvas(W, H, (mark_cx, mark_cy), [(mark_r + 100, 22), (mark_r + 185, 14), (mark_r + 290, 9)])

    # left text block
    x = 84
    # 브랜드명
    f_brand = font("Black", 100)
    mb = text_layer((W, H), BRAND, f_brand, (x, 142), anchor="la")
    img = Image.alpha_composite(img, vgradient_fill((W, H), mb, (255, 255, 255), (212, 233, 255)))

    d = ImageDraw.Draw(img, "RGBA")
    # doridoos 공식 링크허브
    f_sub = font("SemiBold", 34)
    d.text((x + 3, 262), f"{HANDLE} 공식 링크허브", font=f_sub, fill=(125, 175, 255, 255))

    # 태그라인
    f_t1 = font("ExtraBold", 60)
    d.text((x, 322), TAGLINE, font=f_t1, fill=(248, 251, 255, 255))
    f_t2 = font("Medium", 33)
    d.text((x + 2, 406), TAGLINE2, font=f_t2, fill=(205, 220, 240, 255))

    # 도메인
    f_dom = font("Medium", 25)
    d.text((x + 2, 538), DOMAIN, font=f_dom, fill=(112, 152, 212, 255))

    img = draw_d_won_mark(img, mark_cx, mark_cy, mark_r)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out, "PNG", optimize=True)
    print("saved", out, img.size)


def make_profile(out=OUT_PROFILE):
    W = H = 800
    cx, cy = W / 2, H / 2
    img = base_canvas(W, H, (int(cx), int(cy)), [(382, 30), (330, 20), (255, 14)])

    # 원형 안에 들어오도록 세로 스택 구성 (유튜브·X 프로필은 원형 크롭)
    # 상단: D+₩ 마크
    img = draw_d_won_mark(img, cx, 268, 104)

    d = ImageDraw.Draw(img, "RGBA")
    # 브랜드명
    f_brand = font("Black", 112)
    mb = text_layer((W, H), BRAND, f_brand, (cx, 470), anchor="mm")
    img = Image.alpha_composite(img, vgradient_fill((W, H), mb, (255, 255, 255), (212, 233, 255)))
    d = ImageDraw.Draw(img, "RGBA")

    # 태그라인
    f_t = font("Bold", 34)
    d.text((cx, 552), TAGLINE, font=f_t, fill=(125, 235, 205, 255), anchor="mm")
    f_dom = font("Medium", 24)
    d.text((cx, 604), DOMAIN, font=f_dom, fill=(150, 186, 235, 235))

    out.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out, "PNG", optimize=True)
    print("saved", out, img.size)


if __name__ == "__main__":
    make_og()
    make_profile()
