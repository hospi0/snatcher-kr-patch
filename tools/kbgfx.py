# -*- coding: utf-8 -*-
r"""한글 자판 그림 (그림 310, 2026-12-08 하스피 배치 승인 «ㄱㄱ»)
  장면 57 = 자판 판(키 56 + OK) · 장면 0~55 = 키마다 커서 올린 밝은 키(16×16) · 키 번호 = 키 표 번호(0x060E5294).
  빈 판: 판 = 키 55(빈 키) 자리 화소를 키 자리마다 복사 · 밝은 키 = 장면 55 스프라이트(빈 키) 통째 복사 → 그 위에 자모 한 색.
  자모 = Galmuri9 + 가로 1px 굵게(원본 가나 = 세로획 2px·가로획 1px). 판 글자 색 63 · 밝은 키 글자 색 23(원본 글자 번호).
  python tools/kbgfx.py → work/gfx/jp/310_kr.bin + 미리보기 work/gfx/미리보기_한글자판_원본위_한글아래.png
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import sprfr as S, jpgfx as J

FONT = r'C:\claude\utils\font\Galmuri-v2.40.3\Galmuri9.ttf'
LAYOUT = ('ㄱㄴㄷㄹㅁ' 'ㅂㅅㅇㅈㅊ' 'ㅋㅌㅍㅎ ' 'ㄲㄸㅃㅆㅉ'          # 키 0~19
          'ㅏㅑㅓㅕㅗ' 'ㅛㅜㅠㅡㅣ' 'ㅐㅒㅔㅖ ' '     '            # 키 20~39
          'ㅘㅙㅚㅝㅞ' 'ㅟㅢ   ' '   ←→' ' ')                     # 키 40~55 (← → = 원본 그대로, 55 = 빈 키)
assert len(LAYOUT) == 56
BLANK, PANEL_FG, HL_FG = 55, 63, 23


def glyph(c):
    f = ImageFont.truetype(FONT, 10); im = Image.new('L', (16, 16)); ImageDraw.Draw(im).text((2, 0), c, font=f, fill=255)
    a = np.asarray(im) > 127; ys, xs = np.nonzero(a); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    if a.shape[1] + 1 > 9: return a                         # 넓은 겹모음은 굵게 안 함(키 안 폭 10)
    b = np.zeros((a.shape[0], a.shape[1] + 1), bool); b[:, :-1] |= a; b[:, 1:] |= a     # 가로 1px 굵게
    return b


def build():
    d = S.load(310); fr, P, px = S.parse(d); out = bytearray(d)
    panel = fr[57]; idx, oe, oy, ox, under = J.canvas(d, panel)
    def put(Y, X, v):                                       # 판 화면 좌표 → 주인 스프라이트 화소
        e = panel[oe[Y, X]]; out[e['src'] + oy[Y, X] * e['w'] + ox[Y, X]] = v
    bx, by = fr[BLANK][0]['x'], fr[BLANK][0]['y']
    hl_blank = S.sprite(d, fr[BLANK][0]).copy()
    for k, c in enumerate(LAYOUT):
        if c in '←→' or k == BLANK: continue
        x0, y0 = fr[k][0]['x'], fr[k][0]['y']
        for dy in range(14):                                # ① 판: 빈 키 화소 복사
            for dx in range(15):                            # 키 간격 15 — 16 이면 빈 키 오른쪽 이웃(OK 칸 테두리)까지 옮김
                put(y0 + dy, x0 + dx, idx[by + dy, bx + dx])
        e = fr[k][0]; a = hl_blank.copy()                   # ② 밝은 키: 빈 키 통째
        if c != ' ':
            g = glyph(c); gh, gw = g.shape
            ty = 3 + (9 - gh) // 2; tx = 3 + (10 - gw) // 2     # 키 안 글자 자리(원본 가나 잉크 = 키 안 3~11행·3~12열)
            ys, xs = np.nonzero(g)
            for yy, xx in zip(ys, xs):
                put(y0 + ty + yy, x0 + tx + xx, PANEL_FG); a[ty + yy, tx + xx] = HL_FG
        out[e['src']:e['src'] + e['w'] * e['h']] = a.tobytes()
    return d, out, fr, P


def preview(d, out, fr, P):
    def scene(buf, k): return S.render(buf, fr[k], P)[152:224]
    a = scene(d, 57); b = scene(out, 57)
    hl = lambda buf: np.hstack([np.pad(S.render(buf, fr[k], P)[fr[k][0]['y']:fr[k][0]['y'] + 16, fr[k][0]['x']:fr[k][0]['x'] + 16],
                                       ((0, 0), (0, 4), (0, 0))) for k in range(56)])
    h0, h1 = hl(d), hl(out)
    W = max(a.shape[1], h0.shape[1])
    pad = lambda m: np.pad(m, ((0, 6), (0, W - m.shape[1]), (0, 0)))
    img = np.vstack([pad(a), pad(b), pad(h0[:, :W]), pad(h1[:, :W])])
    p = os.path.join(ROOT, 'work', 'gfx', '미리보기_한글자판_원본위_한글아래.png')
    Image.fromarray(img).resize((img.shape[1] * 4, img.shape[0] * 4), Image.NEAREST).save(p); return p


if __name__ == '__main__':
    d, out, fr, P = build()
    open(os.path.join(ROOT, 'work', 'gfx', 'jp', '310_kr.bin'), 'wb').write(out)
    print(preview(d, out, fr, P))
