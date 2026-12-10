# -*- coding: utf-8 -*-
r"""스프라이트 묶음(형식 03/01, 구획 2 = 장면표)의 장면(프레임) 풀이·그리기 — 일본어 그림 한글화용(2026-12-07)
  장면표: u16 nA, u16 nB, +0x10 부터 u32×nA(동작표), 그 뒤 16 정렬 자리부터 u32×nB = 장면 위치(표 기준)
  장면: {u16 개수, 0×6, 개수 × 12 B {u16 2000, u8 폭, u8 높이, u16 뱅크, u16 화소/8, s16 x, s16 y}}
  python tools/sprfr.py N… → work/gfx/jp/fr_NNN.png (장면마다 320×224, 번호·스프라이트 상자 표시)
"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import gfxsurvey as g


def load(n):
    return bytearray(open(os.path.join(ROOT, 'work', 'dec', '%03d.bin' % n), 'rb').read())


def parse(d):
    s = g.sections(bytes(d))
    tab = next((o, k) for t, o, k in s if t == 2)
    pal = next((o, k) for t, o, k in s if t == 1)
    px = next((o, k) for t, o, k in s if t == 3)
    tb = tab[0]
    nA, nB = struct.unpack_from('>HH', d, tb)
    fo = 0x10 + ((4 * nA + 15) // 16) * 16
    frames = []
    for k in range(nB):
        so = struct.unpack_from('>I', d, tb + fo + 4 * k)[0]
        if so == 0 or so >= tab[1]:
            frames.append([]); continue
        c = struct.unpack_from('>H', d, tb + so)[0]; ents = []
        for j in range(c):
            e = tb + so + 8 + 12 * j
            f, w, h, bank, src, x, y = struct.unpack_from('>HBBHHhh', d, e)
            ents.append(dict(at=e, w=w, h=h, bank=bank, src=px[0] + src * 8, x=x, y=y))
        frames.append(ents)
    P = g.rgb(np.frombuffer(bytes(d[pal[0]:pal[0] + pal[1]]), '>u2').astype(int))   # 뱅크 여럿이면 이어 붙음(0x200 씩)
    return frames, P, px


def pbase(e):
    """스프라이트 뱅크 → 팔레트 시작 번호 (0x0100 = 첫 판, 0x0200 = 둘째 …)"""
    return max(0, e['bank'] // 256 - 1) * 256


def sprite(d, e):
    return np.frombuffer(bytes(d[e['src']:e['src'] + e['w'] * e['h']]), np.uint8).reshape(e['h'], e['w'])


def render(d, ents, P, W=320, H=224):
    img = np.zeros((H, W, 3), np.uint8); img[:] = (40, 40, 60)
    for e in ents:
        a = sprite(d, e); ys, xs = np.nonzero(a)
        X = xs + e['x']; Y = ys + e['y']; ok = (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
        img[Y[ok], X[ok]] = P[(a[ys[ok], xs[ok]].astype(int) + pbase(e)) % len(P)]
    return img


if __name__ == '__main__':
    os.makedirs(os.path.join(ROOT, 'work', 'gfx', 'jp'), exist_ok=True)
    for n in map(int, sys.argv[1:]):
        d = load(n); frames, P, px = parse(d)
        fr = [f for f in frames if f]
        cols = 4; sh = Image.new('RGB', (cols * 324, ((len(fr) + cols - 1) // cols) * 228), (90, 90, 90))
        for k, ents in enumerate(fr):
            im = Image.fromarray(render(d, ents, P)); dr = ImageDraw.Draw(im)
            dr.text((2, 2), '%d' % frames.index(ents), fill=(255, 255, 0))
            sh.paste(im, (k % cols * 324, k // cols * 228))
        sh.save(os.path.join(ROOT, 'work', 'gfx', 'jp', 'fr_%03d.png' % n)); print(n, len(frames), len(fr))
