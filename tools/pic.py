# -*- coding: utf-8 -*-
r"""DATA 그림 형식 «01000000» (풀린 항목, work/dec/NNN.bin) 그리기 (2026-12-06)
  머리 0x18: u32 0x01000000 · u32 팔레트 바이트(0x200) · u32 0 · u32 화소 바이트 · FF×8 → 팔레트(RGB555 BE) → 화소
  화소 = 256색 16×16 문자(8×8 칸 4개 좌상·우상·좌하·우하, 칸 64 B), 줄 순서. 0x1E000 = 480×256(가로 30문자) · 0x7800 = 240×128(가로 15문자)
  python tools/pic.py <항목…>   → work/pic/NNN.png
"""
import os, struct, sys
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def decode(d, cw=None):
    t, pb, _, n = struct.unpack_from('>IIII', d, 0)
    cw = cw or (15 if n == 0x7800 else 30)          # 0x7800 = 240×128 / 0x1E000 = 480×256
    pal = np.frombuffer(d[0x18:0x18 + pb], '>u2').astype(int)
    rgb = np.stack([(pal & 31) << 3, ((pal >> 5) & 31) << 3, ((pal >> 10) & 31) << 3], -1).astype(np.uint8)
    px = np.frombuffer(d[0x18 + pb:0x18 + pb + n], np.uint8)
    nch = len(px) // 256; ch = px[:nch * 256].reshape(nch, 2, 2, 8, 8)        # 문자, 칸y, 칸x, y, x
    ch = ch.transpose(0, 1, 3, 2, 4).reshape(nch, 16, 16)
    rows = (nch + cw - 1) // cw
    img = np.zeros((rows * 16, cw * 16), np.uint8)
    for k in range(nch):
        img[k // cw * 16:k // cw * 16 + 16, k % cw * 16:k % cw * 16 + 16] = ch[k]
    return rgb[np.minimum(img.astype(int), len(rgb) - 1)], img


if __name__ == '__main__':
    od = os.path.join(ROOT, 'work', 'pic'); os.makedirs(od, exist_ok=True)
    for a in sys.argv[1:]:
        d = open(os.path.join(ROOT, 'work', 'dec', '%03d.bin' % int(a)), 'rb').read()
        Image.fromarray(decode(d)[0]).save(os.path.join(od, '%03d.png' % int(a)))
