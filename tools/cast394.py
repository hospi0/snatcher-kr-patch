# -*- coding: utf-8 -*-
r"""DATA 394 = 날짜·장소 자막·캐스트 그림 글자 묶음(형식 03000000)
  머리 {u32 종류, u32 크기}… FF×8 → 구획: 1 팔레트(0x200) · 2 장면표(0x6E0) · 3 VDP1 화소(0x16600, VDP1 0x65000 에 실림) · 3 (0x5F00)
  장면표: +0x70 부터 u32 장면 위치 23개 → {u16 개수, 0×6, 개수 × {u16 2000, u8 폭, u8 높이, u16 0100, u16 화소/8, u16 x, u16 y}}
  python tools/cast394.py → work/gfx/394_장면.png (원본 장면 23개 모음)
"""
import os, struct, sys
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sections(d):
    out = []; o = 0
    while d[o:o + 8] != b'\xff' * 8:
        out.append(struct.unpack_from('>II', d, o)); o += 8
    base = o + 8; res = []
    for t, n in out:
        res.append((t, base, n)); base += n
    return res


def parse(d):
    sec = sections(d)
    pal = np.frombuffer(d[sec[0][1]:sec[0][1] + sec[0][2]], '>u2').astype(int)
    tb = sec[1][1]; px = sec[2][1]
    scenes = []
    for k in range(23):
        so = struct.unpack_from('>I', d, tb + 0x70 + 4 * k)[0]
        if so == 0: break
        n = struct.unpack_from('>H', d, tb + so)[0]
        ents = []
        for j in range(n):
            e = tb + so + 8 + 12 * j
            f, w, h, bank, src, x, y = struct.unpack_from('>HBBHHhh', d, e)
            ents.append(dict(at=e, w=w, h=h, src=px + src * 8, x=x, y=y))
        scenes.append(ents)
    return pal, scenes, sec


def rgb(pal):
    return np.stack([(pal & 31) << 3, ((pal >> 5) & 31) << 3, ((pal >> 10) & 31) << 3], -1).astype(np.uint8)


def render(d, ents, pal):
    img = np.zeros((224, 320, 3), np.uint8); img[:] = (40, 40, 60); P = rgb(pal)
    for e in ents:
        a = np.frombuffer(d[e['src']:e['src'] + e['w'] * e['h']], np.uint8).reshape(e['h'], e['w'])
        for yy in range(e['h']):
            for xx in range(e['w']):
                c = a[yy, xx]
                X, Y = e['x'] + xx, e['y'] + yy
                if c and 0 <= X < 320 and 0 <= Y < 224: img[Y, X] = P[c]
    return img


if __name__ == '__main__':
    d = open(os.path.join(ROOT, 'work', 'dec', '394.bin'), 'rb').read()
    pal, scenes, sec = parse(d)
    print(sec, len(scenes))
    sheet = Image.new('RGB', (320 * 4, 224 * ((len(scenes) + 3) // 4)))
    for k, ents in enumerate(scenes):
        im = Image.fromarray(render(d, ents, pal))
        from PIL import ImageDraw
        ImageDraw.Draw(im).text((4, 4), str(k), fill=(255, 255, 0))
        sheet.paste(im, (k % 4 * 320, k // 4 * 224))
    sheet.save(os.path.join(ROOT, 'work', 'gfx', '394_장면.png'))
