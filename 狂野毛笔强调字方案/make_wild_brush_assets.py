# -*- coding: utf-8 -*-
"""狂野毛笔强调字：资产制作脚本。

把任意 2 字词（如「没写」）用 ink-name-art 技能的真实毛笔字体（志莽行书，
SIL OFL 1.1 开源）渲染成浓墨透明底 PNG，再拆字、填充警示色，输出逐字
透明底资产，供图文生成器竖排叠加使用。

用法:
    python make_wild_brush_assets.py 没写 -o 输出目录 [--color 185,44,38] [--seed 3]

依赖:
    - 用户级技能 ink-name-art（水墨名字艺术字）已安装
    - numpy + Pillow（anaconda python 均可）

产物:
    输出目录/_brush_1.png, _brush_2.png, ...（按词序逐字，透明底，警示色）
"""
import argparse
import os
import subprocess
import sys
import tempfile

from PIL import Image

RED = (185, 44, 38)


def find_ink_name_art():
    """定位 ink-name-art 技能的 make_ink_name.py。"""
    candidates = [
        os.path.expanduser(r"~/.workbuddy/skills/ink-name-art/scripts/make_ink_name.py"),
        os.path.expanduser(r"~/.workbuddy/skills/ink-name-art/scripts/make_ink_name.py"),
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    return None


def split_by_alpha_gaps(img, expect):
    """按 alpha 列空隙把横排字图拆成 expect 个单字图（自左向右）。"""
    import numpy as np
    w, h = img.size
    col_has = (np.array(img.getchannel("A")) > 8).any(axis=0)
    # 找出所有空隙带，取最长的 expect-1 个作为切点
    gaps = []
    x = 0
    while x < w:
        if not col_has[x]:
            x2 = x
            while x2 < w and not col_has[x2]:
                x2 += 1
            gaps.append((x2 - x, x, x2))
            x = x2
        else:
            x += 1
    gaps.sort(reverse=True)
    cuts = sorted(mid for _, l, r in gaps[:expect - 1] for mid in [(l + r) // 2])
    bounds = [0] + cuts + [w]
    out = []
    for i in range(expect):
        part = img.crop((bounds[i], 0, bounds[i + 1], h))
        bb = part.getchannel("A").getbbox()
        out.append(part.crop(bb) if bb else part)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("text", help="两个字，如「没写」")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--color", default="185,44,38", help="警示色 R,G,B")
    ap.add_argument("--seed", type=int, default=3, help="ink-name-art 墨迹种子")
    args = ap.parse_args()

    color = tuple(int(v) for v in args.color.split(","))
    script = find_ink_name_art()
    if not script:
        print("未找到 ink-name-art 技能，请先安装（search_and_install_skills: ink-name-art）")
        return 1

    os.makedirs(args.out, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        cmd = [sys.executable, script, args.text, "-o", td,
               "--styles", "05", "--seed", str(args.seed)]
        print("RUN", " ".join(cmd))
        subprocess.run(cmd, check=True)
        src = None
        for fn in os.listdir(td):
            if fn.endswith(".png"):
                src = os.path.join(td, fn)
        if not src:
            print("ERROR: ink-name-art 未产出 PNG")
            return 1
        im = Image.open(src).convert("RGBA")
        # alpha 即形状：整图填充警示色，保留墨迹浓淡纹理
        solid = Image.new("RGBA", im.size, color + (255,))
        solid.putalpha(im.getchannel("A"))
        bb = solid.getchannel("A").getbbox()
        solid = solid.crop(bb)
        chars = split_by_alpha_gaps(solid, len(args.text))
        for i, ch in enumerate(chars, 1):
            p = os.path.join(args.out, f"_brush_{i}.png")
            ch.save(p)
            print("SAVED", p, ch.size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
