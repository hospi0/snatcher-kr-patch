# -*- coding: utf-8 -*-
r"""글자판 칸 → 문자 표 (2026-12-06)
  글꼴 = DATA.BIN 항목 0 (tools/lz.py 로 풂) = VDP1 VRAM 0x25C08000 에 그대로 올라감.
         16×14, 4bpp 텍스처(0x70 B) 한 장에 1bpp 글자 4개 — 글자 k = 텍스처 k//4 의 비트 k%4(니블, 왼 화소가 위 니블)
  코드 → 칸: MAIN_L.BIN 표, 칸 = u16 @ (0x060F6C70 − 코드×2) (코드 0x6000‥0x7FFF)
  판독: 사이버돌 tools/ocrmap.py 의 모양 대조(MS고딕·메이리오·유고딕 32px, 상자 정규화 상관 + 가로세로 비 감점)
        + 글자판이 SJIS(JIS) 순서라는 점으로 «순서 제약 DP»(칸을 건너뛸 수 있음 — 뒤에 덧붙인 칸 대비)
  → work/charmap.tsv (칸 · 문자 · 점수 · DP밖이면 표시 · 1등 · 2등) , work/codemap.tsv (코드 · 칸 · 문자)
  python tools/charmap.py
"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import lz

N = 1880
SKIP = 0.45          # DP 에서 칸 하나 건너뛸 때 감점
# 그림을 보고 확정한 손 교정(2026-12-06, work/survey/rev_*.png). 1873~ 은 JIS 순서 밖에 덧붙은 칸(다른 글씨체).
FIX = {10: '＿', 12: 'ー', 37: '▽', 157: 'べ',
       996: '唱', 1238: '駄', 1298: '築', 1415: '等', 1513: '箱', 1587: '怖', 1753: '愉',
       1873: '擱', 1874: '机', 1875: '旗', 1876: '既', 1877: '期', 1878: '棋', 1879: '棄'}


def atlas():
    f = lz.decompress(lz.entry(0))
    out = np.zeros((N, 14, 16), np.uint8)
    a = np.frombuffer(f, np.uint8).reshape(-1, 14, 8)
    nib = np.zeros((a.shape[0], 14, 16), np.uint8)
    nib[:, :, 0::2] = a >> 4; nib[:, :, 1::2] = a & 15
    for k in range(N):
        out[k] = (nib[k // 4] >> (k % 4)) & 1
    return out


def candidates():
    chars = []
    for hi in list(range(0x81, 0x85)) + list(range(0x88, 0xA0)) + list(range(0xE0, 0xEB)):
        for lo in range(0x40, 0xFD):
            if lo == 0x7F:
                continue
            try:
                ch = bytes([hi, lo]).decode('cp932')
            except UnicodeDecodeError:
                continue
            chars.append(ch)
    return chars          # SJIS 순서 = JIS 순서


def norm(img, size=14):
    ys, xs = np.nonzero(img > 0.2)
    if len(ys) == 0:
        return np.zeros(size * size, np.float32), 1.0
    crop = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32) * 255
    h, w = crop.shape
    im = Image.fromarray(crop.astype(np.uint8)).resize((size, size), Image.BILINEAR)
    v = np.asarray(im, np.float32).reshape(-1)
    v -= v.mean(); v /= (np.linalg.norm(v) + 1e-6)
    return v, (w + 1) / (h + 1)


def scores(raw, chars):
    G, GA = zip(*[norm(raw[i].astype(np.float32)) for i in range(N)])
    G = np.stack(G); GA = np.array(GA)
    S = None
    for path in (r'C:\Windows\Fonts\msgothic.ttc', r'C:\Windows\Fonts\meiryo.ttc', r'C:\Windows\Fonts\YuGothM.ttc'):
        F = ImageFont.truetype(path, 32)
        R = []; RA = []
        for ch in chars:
            im = Image.new('L', (44, 44)); ImageDraw.Draw(im).text((4, 2), ch, font=F, fill=255)
            v, ar = norm(np.array(im) / 255.0); R.append(v); RA.append(ar)
        R = np.stack(R); RA = np.array(RA)
        s1 = G @ R.T - 0.3 * np.abs(np.log(GA[:, None] / RA[None, :]))
        S = s1 if S is None else np.maximum(S, s1)
    return S


def dp(S, live):
    """best[j+1] = 마지막으로 쓴 후보가 j 일 때 최고점, best[0] = 아직 없음. 칸마다 «후보 j 배정»(앞 후보 < j) 또는 «건너뜀(−SKIP)»."""
    n, m = S.shape
    NEG = -1e18
    best = np.full(m + 1, NEG); best[0] = 0.0
    took = np.zeros((n, m + 1), bool)
    frm = np.zeros((n, m + 1), np.int32)
    for i in range(n):
        if not live[i]:
            continue
        # 앞쪽 최댓값과 그 위치: pm[j] = max best[0..j]
        pm = np.maximum.accumulate(best)
        pos = np.arange(m + 1); is_new = np.r_[True, best[1:] > pm[:-1]]
        pa = np.maximum.accumulate(np.where(is_new, pos, 0))
        take = np.full(m + 1, NEG); take[1:] = pm[:-1] + S[i]   # 후보 j(=칸 j+1): 앞 상태 0..j
        skip = best - SKIP
        t = take > skip
        took[i] = t; frm[i, 1:] = pa[:-1]
        best = np.where(t, take, skip)
    j = int(np.argmax(best)); res = [None] * n
    for i in range(n - 1, -1, -1):
        if not live[i]:
            continue
        if took[i, j]:
            res[i] = j - 1; j = int(frm[i, j])
    return res


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    raw = atlas()
    live = raw.reshape(N, -1).any(1)
    chars = candidates()
    S = scores(raw, chars)
    res = dp(S, live)
    top = np.argsort(-S, axis=1)[:, :2]
    rows = []
    for k in range(N):
        if not live[k]:
            rows.append((k, '　', 0, '', '', '')); continue
        a, b = top[k]
        if k in FIX:
            ch = FIX[k]; sc = 1.0; flag = '손교정'
        elif res[k] is not None:
            ch = chars[res[k]]; sc = S[k, res[k]]; flag = ''
        else:
            ch = chars[a]; sc = S[k, a]; flag = 'DP밖'
        rows.append((k, ch, sc, flag, chars[a], chars[b]))
    with open(os.path.join(ROOT, 'work', 'charmap.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('칸\t문자\t점수\t비고\t1등\t2등\n')
        for r in rows:
            f.write('%d\t%s\t%.3f\t%s\t%s\t%s\n' % r)
    main_l = open(os.path.join(ROOT, 'work', 'iso', 'MAIN_L.BIN'), 'rb').read()
    with open(os.path.join(ROOT, 'work', 'codemap.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('코드\t칸\t문자\n')
        for code in range(0x6000, 0x8000):
            k = struct.unpack_from('>H', main_l, 0x060F6C70 - code * 2 - 0x060B0000)[0]
            if k < N:
                f.write('%04X\t%d\t%s\n' % (code, k, rows[k][1]))
    sc = [r[2] for r in rows if r[3] == '' and r[2]]
    dis = sum(1 for r in rows if r[3] == '' and r[2] and r[1] != r[4])
    print('칸 %d · DP 배정 %d · DP밖 %d · 1등과 다른 DP 배정 %d · 점수 중간값 %.3f' % (
        N, len(sc), sum(1 for r in rows if r[3] == 'DP밖'), dis, float(np.median(sc))))


if __name__ == '__main__':
    main()
