# -*- coding: utf-8 -*-
"""狂野毛笔强调字：样张生成脚本（确定性）。

复现「写了／没写」对照卡的强调字方案：
- 连续「没写」条目共用一枚竖排狂野毛笔字（志莽行书资产，警示红），只写一遍；
- 资产缺失时退回程序化毛边字（华文行楷＋洇墨＋飞白＋溅墨＋微旋转）；
- 字后垫浅红爆炸射线与两圈波纹；
- 「写了」用绿底白字小圆胶囊，作安静的陪衬。

用法:
    python wild_brush_demo.py -o 样张.jpg [--assets 资产目录]
"""
import argparse
import math
import os

from PIL import Image, ImageDraw, ImageFont, ImageFilter

W = 1242
CREAM = (253, 246, 236)
CARD = (255, 255, 255)
LINE = (232, 223, 211)
INK = (43, 38, 34)
GRAY = (140, 132, 124)
ORANGE = (232, 131, 58)
ORANGE_L = (253, 233, 214)
TAG_GREEN = (27, 105, 72)
TAG_RED = (185, 44, 38)
TAG_RED_L = (250, 232, 230)
RED_DARK = (150, 32, 27)

HEI = "C:/Windows/Fonts/msyhbd.ttc"
ART = "C:/Windows/Fonts/STXINGKA.TTF"

ITEMS = [
    "写了：主张物业服务费 5000余元及违约金，要求收到本函后 7 日内支付",
    "写了：称业主「已构成严重违约」，并提示将考虑民事诉讼等法律手段",
    "没写：地库标识、会所门、人脸门禁、防火门等此前反复反映的问题",
    "没写：12345 工单督办后「将」「正在」却无时间表的答复",
    "在先未履约事实只字未提，却要求限期付清全额物业费",
]


def f(size, bold=True):
    return ImageFont.truetype(HEI, size)


def fa(size):
    return ImageFont.truetype(ART, size)


def wrap(d, text, font, maxw):
    lines, cur = [], ""
    for chch in text:
        if d.textlength(cur + chch, font=font) > maxw and cur:
            lines.append(cur)
            cur = chch
        else:
            cur += chch
    if cur:
        lines.append(cur)
    return lines


def text_block(d, x, y, text, font, fill, maxw, leading):
    for ln in wrap(d, text, font, maxw):
        d.text((x, y), ln, font=font, fill=fill)
        y += font.size + leading
    return y


def load_assets(asset_dir, hgt):
    """加载逐字资产并按统一高度缩放。"""
    out = []
    for i in (1, 2):
        p = os.path.join(asset_dir, f"_brush_{i}.png")
        im = Image.open(p).convert("RGBA")
        r = hgt / im.height
        out.append(im.resize((max(1, int(im.width * r)), hgt), Image.Resampling.LANCZOS))
    return out


def brush_char(ch, size, color, seed=0):
    """程序化兜底：行楷实心笔画＋洇墨晕边＋细飞白＋溅墨＋微旋转。"""
    import random
    rng = random.Random(seed)
    pad = size // 2
    w, h = size + pad * 2, size + pad * 2
    core = Image.new("L", (w, h), 0)
    ImageDraw.Draw(core).text((pad, pad), ch, font=fa(size), fill=255)
    aura = core.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2))
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    layer.paste(Image.new("RGBA", (w, h), tuple(color) + (110,)), (0, 0), aura)
    layer.paste(Image.new("RGBA", (w, h), tuple(color) + (255,)), (0, 0), core)
    ld = ImageDraw.Draw(layer)
    for _ in range(3):
        x0 = rng.randint(pad, layer.width - pad)
        y0 = rng.randint(pad, layer.height - pad)
        ln = rng.randint(size // 5, size // 3)
        dx, dy = rng.choice([(1, 0), (1, 1), (1, -1), (0, 1)])
        ld.line([(x0, y0), (x0 + dx * ln, y0 + dy * ln // 2)],
                fill=(255, 255, 255, 170), width=rng.randint(2, 3))
    for _ in range(3):
        r = rng.randint(2, 5)
        x0 = rng.randint(pad // 2, layer.width - pad // 2)
        y0 = rng.randint(pad // 2, layer.height - pad // 2)
        ld.ellipse([x0, y0, x0 + r, y0 + r], fill=tuple(color) + (rng.randint(120, 200),))
    layer = layer.rotate(rng.uniform(-7, 7), expand=True, resample=Image.Resampling.BICUBIC)
    bb = layer.getbbox()
    return layer.crop(bb) if bb else layer


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--assets", default=os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"))
    args = ap.parse_args()

    H = 1500
    im = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(im)

    # 标题区
    d.rounded_rectangle([72, 60, 300, 104], radius=16, fill=INK)
    d.text((92, 68), "强调字方案 · 样张", font=f(24), fill=(255, 255, 255))
    d.text((72, 124), "函里写了什么，没写什么", font=fa(56), fill=INK)

    # 清单白卡
    top, bot = 230, 1300
    d.rounded_rectangle([72, top, W - 72, bot], radius=22, fill=CARD, outline=LINE, width=3)

    # 连续「没写」分组
    runs = {}
    k = 0
    while k < len(ITEMS):
        if ITEMS[k].startswith("没写："):
            j = k
            while j < len(ITEMS) and ITEMS[j].startswith("没写："):
                j += 1
            for t in range(k, j):
                runs[t] = (k, j - k, t == k)
            k = j
        else:
            k += 1

    gap = (bot - top - 60) // len(ITEMS)
    cy = top + 30
    run_tx = {}
    tag_right = 380
    for i, it in enumerate(ITEMS):
        d.text((108, cy), "%02d" % i, font=f(34), fill=ORANGE)
        if it.startswith("写了："):
            tx = tag_pill(d, 180, cy - 6, "写了")
            text_block(d, tx + 14, cy, it[3:], f(32), INK, W - tx - 86, 10)
        elif it.startswith("没写："):
            g0, glen, is_head = runs[i]
            if is_head:
                span_top, span_bot = cy - 14, cy + (glen - 1) * gap + gap - 18
                vfs = max(150, min(210, int((span_bot - span_top) * 0.9)))
                try:
                    l1, l2 = load_assets(args.assets, vfs)
                    l1 = l1.rotate(-6, expand=True, resample=Image.Resampling.BICUBIC)
                    l2 = l2.rotate(5, expand=True, resample=Image.Resampling.BICUBIC)
                except Exception:
                    l1 = brush_char("没", int(vfs * 0.62), TAG_RED, seed=9100 + g0)
                    l2 = brush_char("写", int(vfs * 0.62), TAG_RED, seed=9200 + g0)
                step = int(vfs * 0.88)
                block_h = step + l2.height
                px = 196
                py = span_top + max(-24, min(6, (span_bot - span_top - block_h) // 2))
                # 垫底：浅红爆炸射线＋两圈波纹
                ccx = px + int(max(l1.width, l2.width + vfs // 5) * 0.52)
                ccy = py + block_h // 2
                rr0 = vfs * 0.72
                for k2 in range(14):
                    ang = k2 * (2 * math.pi / 14) + ((k2 * 37) % 11) / 55.0
                    r1 = rr0 + vfs * (0.18 + ((k2 * 53) % 7) / 7.0 * 0.5)
                    hw = 0.10
                    d.polygon([
                        (ccx + rr0 * math.cos(ang - hw), ccy + rr0 * math.sin(ang - hw)),
                        (ccx + r1 * math.cos(ang), ccy + r1 * math.sin(ang)),
                        (ccx + rr0 * math.cos(ang + hw), ccy + rr0 * math.sin(ang + hw)),
                    ], fill=TAG_RED_L)
                for rr in (int(rr0 * 1.3), int(rr0 * 1.55)):
                    d.ellipse([ccx - rr, ccy - rr, ccx + rr, ccy + rr],
                              outline=(246, 213, 207), width=3)
                im.paste(l1, (px, py), l1)
                im.paste(l2, (px + vfs // 5, py + step), l2)
                run_tx[g0] = max(px + l1.width, px + vfs // 5 + l2.width) + 22
            tx = run_tx[g0]
            text_block(d, tx, cy, it[3:], f(32), RED_DARK, W - tx - 72, 10)
        else:
            text_block(d, 180, cy, it, f(32), INK, W - 252, 10)
        cy += gap

    # 底注
    d.text((72, bot + 24), "狂野毛笔强调字方案 · 志莽行书（SIL OFL 1.1）＋程序化爆炸射线/波纹 · 确定性可复现",
           font=f(22, False) if False else ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 22), fill=GRAY)

    im.save(args.out, quality=95)
    print("SAVED", args.out, im.size)


def tag_pill(d, x, y, label):
    ft = f(30)
    w = int(d.textlength(label, font=ft)) + 36
    d.rounded_rectangle([x, y, x + w, y + 52], radius=18, fill=TAG_GREEN)
    d.text((x + 18, y + 6), label, font=ft, fill=(255, 255, 255))
    return x + w


if __name__ == "__main__":
    main()
