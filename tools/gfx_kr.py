# -*- coding: utf-8 -*-
r"""그림 글자 한글화 (2026-12-07 하스피 «그림글자 시작 캐스트 다 찾아서 한글화해 고해상도가 기본 · 캐스트는 이름말고 캐릭터명만»)
  DATA 394 (형식 03000000, tools/cast394.py) — 오프닝 «2042.12 ネオコウベシティ»·«キャスト»·배역 이름 8개 (성우 이름·스태프 장면 10~22 는 안 건드림)
  DATA 369 (형식 03000000: 3 맵 0x8200 · 1 팔레트 0x400 · 0 문자 0x1E000(16×16 256색, 가로 30문자) · 2) — 시작 고지문
  글자 = 4배 초과 표본 AA(나눔고딕) → 그 그림 팔레트 번호.
   394: 속 = 원본 그라데이션(글자 상자 안 u·v 1차식, 원본 글자에서 맞춤) · 테두리 = 글자 바깥 1px 고정(8방향) 파랑 20 · 속↔테두리 사이 AA 는 빈 팔레트 22~27 에 섞은 색 추가.
        줄의 스프라이트들은 원래 줄 가운데에 «붙여» 다시 놓음(장면표 x 고침, 폭·화소 자리 그대로) → 원본 화소 범위 밖 변경 0.
   369: 글자 칸(빨강 2 상자 y64~167 x16~295) 안 글자 화소(3~6)만 바탕 2 로 지우고 흰 글자 AA(2→3→4→5→6).
  python tools/gfx_kr.py  → work/gfx/394_kr.bin·369_kr.bin(풀린 항목) + 미리보기 work/gfx/미리보기_*.png
"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import cast394

FB = r'C:\claude\utils\font\nanum-gothic\NanumGothicBold.ttf'
FX = r'C:\claude\utils\font\nanum-gothic\NanumGothicExtraBold.ttf'
SS = 4
BOLD = 0         # 4배 해상도에서 속 획을 양쪽 2px(=0.5px) 굵힘
TRACK = 3        # 글자 사이 더 벌림(1배 px) — 테두리끼리 안 붙게, 원본 가나 간격과 비슷하게
OUT = os.path.join(ROOT, 'work', 'gfx')

# (장면, 줄 y) → 한글. 성우 이름(y 96, 장면 2~9)·스태프(10~22)는 원문 그대로.
CAST = {(0, 96): '네오 코베 시티',
        (1, 80): '캐스트',
        (2, 64): '길리언·시드',
        (3, 64): '메탈 기어 MK.II',
        (4, 64): '제이미·시드',
        (5, 64): '랜덤·해질',
        (6, 64): '미카·슬레이튼',
        (7, 64): '해리·벤슨',
        (8, 64): '장·자크·깁슨',
        (9, 64): '벤슨·커닝햄'}

DISCLAIMER = ['이 이야기는 픽션이며，',
              '등장하는 단체명·회사명·인명 등은',
              '가공의 것으로，실재하는',
              '단체·회사·인물 등과는',
              '일절 관계가 없습니다．']


def aa_mask(txt, fontpath, h, ss=SS, track=0):
    """«한» 잉크 높이 h(1배) 가 되게 ss 배 크기로 그린 마스크(0~1, ss 배 해상도) — 잉크 상자로 자르고 윗선 = «한» 윗선"""
    best = None
    for s in range(6 * ss, 80 * ss):
        f = ImageFont.truetype(fontpath, s); bx = f.getbbox('한')
        if bx[3] - bx[1] <= h * ss:
            best = f
        else:
            break
    f = best; bx = f.getbbox(txt); top = f.getbbox('한')[1]
    W_ = bx[2] - bx[0] + 4 * ss; H_ = (bx[3] - top) + 4 * ss
    W_ += track * ss * len(txt)
    im = Image.new('L', (W_, H_)); dr = ImageDraw.Draw(im); x = -bx[0] + 2 * ss
    for ch in txt:                                   # 글자 사이 track px 더 벌림(원본 가나 간격)
        dr.text((x, -top + 2 * ss), ch, font=f, fill=255); x += f.getlength(ch) + track * ss
    a = np.array(im).astype(float) / 255
    a = a[2 * ss:]                                   # 0행 = «한» 윗선
    xs = np.where(a.max(0) > 0.02)[0]; ys = np.where(a.max(1) > 0.02)[0]
    a = a[:ys.max() + 1, xs.min():xs.max() + 1]
    # ss 배수로 채움
    H2 = (a.shape[0] + ss - 1) // ss * ss; W2 = (a.shape[1] + ss - 1) // ss * ss
    out = np.zeros((H2, W2)); out[:a.shape[0], :a.shape[1]] = a
    return out


def down(a, ss=SS):
    return a.reshape(a.shape[0] // ss, ss, a.shape[1] // ss, ss).mean((1, 3))


def dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            sh = np.zeros_like(m)
            ys = slice(max(0, dy), m.shape[0] + min(0, dy)); yd = slice(max(0, -dy), m.shape[0] + min(0, -dy))
            xs = slice(max(0, dx), m.shape[1] + min(0, dx)); xd = slice(max(0, -dx), m.shape[1] + min(0, -dx))
            sh[ys, xs] = m[yd, xd]
            out = np.maximum(out, sh)
    return out


# ---------------- 394 ----------------
def sprite(d, e):
    return np.frombuffer(d[e['src']:e['src'] + e['w'] * e['h']], np.uint8).reshape(e['h'], e['w']).copy()


def line_canvas(d, ents):
    """줄 스프라이트들을 화면 좌표 캔버스로"""
    x0 = min(e['x'] for e in ents); x1 = max(e['x'] + e['w'] for e in ents); y0 = min(e['y'] for e in ents)
    c = np.zeros((16, x1 - x0), np.uint8)
    for e in ents:
        c[e['y'] - y0:e['y'] - y0 + e['h'], e['x'] - x0:e['x'] - x0 + e['w']] = sprite(d, e)
    return c, x0


def fit_gradient(d, scenes):
    """원본 글자(장면 0~9 이름·제목 줄)의 속 색 번호 = a + b·u + c·v (u,v = 글자 상자 안 0~1)"""
    X = []; Y = []
    for (k, y) in CAST:
        ents = [e for e in scenes[k] if e['y'] == y]
        c, _ = line_canvas(d, ents)
        ink = c > 0; cols = np.where(ink.any(0))[0]
        # 글자 나누기: 잉크 없는 열
        runs = []; s = None
        for x in range(c.shape[1] + 1):
            on = x < c.shape[1] and ink[:, x].any()
            if on and s is None: s = x
            if not on and s is not None: runs.append((s, x)); s = None
        for s, e_ in runs:
            g = c[:, s:e_]; ys = np.where((g > 0).any(1))[0]
            if e_ - s < 5: continue
            for yy in range(g.shape[0]):
                for xx in range(g.shape[1]):
                    v = g[yy, xx]
                    if 1 <= v <= 19:
                        X.append((1, xx / (e_ - s - 1), (yy - ys.min()) / max(1, ys.max() - ys.min()))); Y.append(v)
    X = np.array(X, float); Y = np.array(Y, float)
    coef = np.linalg.lstsq(X, Y, rcond=None)[0]
    res = np.abs(X @ coef - Y).mean()
    return coef, res


def build394():
    d = bytearray(open(os.path.join(ROOT, 'work', 'dec', '394.bin'), 'rb').read())
    pal, scenes, sec = cast394.parse(bytes(d))
    P = cast394.rgb(pal).astype(float)
    coef, res = fit_gradient(bytes(d), scenes)
    print('그라데이션 번호 = %.2f %+.2f·u %+.2f·v (평균 오차 %.2f)' % (coef[0], coef[1], coef[2], res))
    # 빈 팔레트 22~27 = 속(밝은 5·어두운 13)과 파랑 20 섞음
    po = sec[0][1]; blend = []
    for base in (5, 13):
        for w in (0.25, 0.5, 0.75):
            c = P[base] * (1 - w) + P[20] * w
            blend.append(c)
    for j, c in enumerate(blend):
        k = 22 + j
        assert struct.unpack_from('>H', d, po + 2 * k)[0] == 0, '팔레트 %d 비어 있지 않음' % k
        r, g, b = [int(round(v)) >> 3 for v in c]
        struct.pack_into('>H', d, po + 2 * k, (b << 10) | (g << 5) | r)
    pal2 = np.frombuffer(bytes(d[po:po + 512]), '>u2').astype(int); P2 = cast394.rgb(pal2).astype(float)
    cand = list(range(1, 21)) + list(range(22, 28))
    # 바꿀 줄의 스프라이트가 다른 줄에도 쓰이면 금지
    use = {}
    for k, ents in enumerate(scenes):
        for e in ents:
            use.setdefault(e['src'], set()).add((k, e['y']))
    previews = []
    for (k, y), txt in CAST.items():
        ents = sorted([e for e in scenes[k] if e['y'] == y], key=lambda e: e['x'])
        for e in ents:
            assert use[e['src']] == {(k, y)}, '스프라이트 공유 %s' % use[e['src']]
        old, ox0 = line_canvas(bytes(d), ents)
        ink = np.where((old > 0).any(0))[0]; inky = np.where((old > 0).any(1))[0]
        cx = ox0 + (ink.min() + ink.max() + 1) / 2
        W = sum(e['w'] for e in ents)
        nx0 = int(round(cx - W / 2))
        hfill = 12 if k in (0, 1) else 11                # 같은 무리 같은 크기: 제목 13 · 배역 이름 11(«한» 잉크 높이)
        m4 = aa_mask(txt, FX, hfill, track=TRACK)
        maxw = W - 2
        if m4.shape[1] // SS > maxw:
            m = np.array(Image.fromarray(m4.astype(np.float32), 'F').resize((maxw * SS, m4.shape[0]), Image.LANCZOS)).clip(0, 1)
            m4 = m
        fh, fw = m4.shape[0] // SS, m4.shape[1] // SS
        # 4배 캔버스: 테두리 1px 여유
        C = np.zeros(((fh + 4) * SS, (fw + 4) * SS)); C[2 * SS:2 * SS + m4.shape[0], 2 * SS:2 * SS + m4.shape[1]] = m4
        F = dilate(C, BOLD)                              # 4배에서 획 굵힘(원본 속 획 2px)
        O = dilate((F > 0.5).astype(float), SS)          # 바깥 1px(4배 4px) 고정 두께
        f = down(F); t = down(np.maximum(F, O))
        new = np.zeros((16, W), np.uint8)
        on = t >= 0.5; ry = np.where(on.any(1))[0]; rx = np.where(on.any(0))[0]
        f = f[ry.min():ry.max() + 1, rx.min():rx.max() + 1]; t = t[ry.min():ry.max() + 1, rx.min():rx.max() + 1]
        th, tw = t.shape; fw = tw - 2
        assert tw <= W and th <= 16, '줄 넘침 %s %dx%d' % (txt, tw, th)
        tx = (W - tw) // 2; ty = min(16 - th, max(0, inky.min() + (inky.max() - inky.min() + 1 - th) // 2))   # 원본 잉크 세로 가운데
        # 글자(음절)별 그라데이션 상자: 잉크 없는 열로 나눔
        colink = f.max(0) > 0.05; boxes = []; s = None
        for x in range(f.shape[1] + 1):
            on = x < f.shape[1] and colink[x]
            if on and s is None: s = x
            if not on and s is not None: boxes.append((s, x)); s = None
        rowink = np.where(f.max(1) > 0.05)[0]; vy0, vy1 = rowink.min(), rowink.max()
        for yy in range(t.shape[0]):
            for xx in range(t.shape[1]):
                if t[yy, xx] < 0.5:
                    continue
                w = min(1.0, f[yy, xx] / t[yy, xx] * 1.2)         # 속 색이 주가 되게(가는 획이 테두리 파랑에 묻히지 않게)
                bx = next(((a, b) for a, b in boxes if a <= xx < b), None)
                if bx is None:
                    bx = min(boxes, key=lambda ab: min(abs(xx - ab[0]), abs(xx - ab[1] + 1)))
                u = min(1, max(0, (xx - bx[0]) / max(1, bx[1] - bx[0] - 1)))
                v = min(1, max(0, (yy - vy0) / max(1, vy1 - vy0)))
                gi = int(round(min(19, max(1, coef[0] + coef[1] * u + coef[2] * v))))
                col = P2[gi] * w + P2[20] * (1 - w)
                Y, X = ty + yy, tx + xx
                assert 0 <= Y < 16 and 0 <= X < W, '줄 넘침 %s' % txt
                new[Y, X] = cand[int(((P2[cand] - col) ** 2).sum(1).argmin())]
        # 스프라이트로 나눠 쓰기 + 장면표 x 고침
        xo = 0
        for e in ents:
            blk = new[:e['h'], xo:xo + e['w']]
            d[e['src']:e['src'] + e['w'] * e['h']] = blk.tobytes()
            struct.pack_into('>h', d, e['at'] + 8, nx0 + xo)
            xo += e['w']
        previews.append((txt, old, new, P2))
        print('  %d·%d «%s» 속 %dpx 그림 %dx%d / 폭 %d · 스프라이트 %d개 x %d→%d' % (k, y, txt, hfill, tw, th, W, len(ents), ox0, nx0))
    # 범위 검사: 화소 구획에서 바뀐 바이트는 바꾼 줄 스프라이트 안에만
    orig = open(os.path.join(ROOT, 'work', 'dec', '394.bin'), 'rb').read()
    allowed = set()
    for (k, y) in CAST:
        for e in scenes[k]:
            if e['y'] == y:
                allowed.update(range(e['src'], e['src'] + e['w'] * e['h'])); allowed.update(range(e['at'] + 8, e['at'] + 10))
    allowed.update(range(po + 44, po + 56))
    bad = [i for i in range(len(orig)) if orig[i] != d[i] and i not in allowed]
    assert not bad, '범위 밖 변경 %d' % len(bad)
    open(os.path.join(OUT, '394_kr.bin'), 'wb').write(bytes(d))
    # 미리보기: 줄마다 원본 | 한글, 4배
    Hs = 24; Wm = max(max(o.shape[1], n.shape[1]) for _, o, n, _ in previews)
    sheet = np.zeros((Hs * len(previews), (Wm + 16) * 2, 3), np.uint8); sheet[:] = (24, 24, 56)
    for i, (txt, o, n, P_) in enumerate(previews):
        for j, a in enumerate((o, n)):
            rgb = P_[a].astype(np.uint8); mask = a > 0
            ox = j * (Wm + 16) + 8 + (Wm - a.shape[1]) // 2
            reg = sheet[i * Hs + 4:i * Hs + 20, ox:ox + a.shape[1]]
            reg[mask] = rgb[mask]
    Image.fromarray(sheet).resize((sheet.shape[1] * 4, sheet.shape[0] * 4), Image.NEAREST).save(os.path.join(OUT, '미리보기_캐스트_원본왼쪽_한글오른쪽.png'))
    return bytes(d)


# ---------------- 369 ----------------
def cells_to_img(px):
    ch = np.frombuffer(px, np.uint8).reshape(480, 2, 2, 8, 8).transpose(0, 1, 3, 2, 4).reshape(480, 16, 16)
    img = np.zeros((256, 480), np.uint8)
    for k in range(480):
        img[k // 30 * 16:k // 30 * 16 + 16, k % 30 * 16:k % 30 * 16 + 16] = ch[k]
    return img


def img_to_cells(img):
    ch = np.zeros((480, 16, 16), np.uint8)
    for k in range(480):
        ch[k] = img[k // 30 * 16:k // 30 * 16 + 16, k % 30 * 16:k % 30 * 16 + 16]
    return ch.reshape(480, 2, 8, 2, 8).transpose(0, 1, 3, 2, 4).tobytes()


def build369():
    d = bytearray(open(os.path.join(ROOT, 'work', 'dec', '369.bin'), 'rb').read())
    sec = cast394.sections(bytes(d))
    pal = np.frombuffer(bytes(d[sec[1][1]:sec[1][1] + sec[1][2]]), '>u2').astype(int); P = cast394.rgb(pal).astype(float)
    po, pn = sec[2][1], sec[2][2]
    img = cells_to_img(bytes(d[po:po + pn])); old = img.copy()
    assert img_to_cells(img) == bytes(d[po:po + pn])
    Y0, Y1, X0, X1 = 64, 167, 16, 295
    box = img[Y0:Y1 + 1, X0:X1 + 1]
    assert set(np.unique(box).tolist()) <= {1, 2, 3, 4, 5, 6}         # 1·2 = 같은 빨강
    box[box >= 3] = 2
    ramp = [2, 3, 4, 5, 6]
    tops = [68, 88, 108, 128, 148]
    for t, txt in zip(tops, DISCLAIMER):
        m = down(aa_mask(txt, FB, 13, track=1))
        maxw = X1 - 2 - (X0 + 3)
        if m.shape[1] > maxw:
            m = np.array(Image.fromarray(m.astype(np.float32), 'F').resize((maxw, m.shape[0]), Image.LANCZOS)).clip(0, 1)
            print('  옆으로 좁힘 «%s»' % txt)
        x = X0 + 3
        for yy, xx in zip(*np.where(m >= 0.08)):
            Y, X = t + yy, x + xx
            bg = img[Y, X] if img[Y, X] in (1, 2) else 2
            assert Y0 <= Y <= Y1 and X0 <= X <= X1, '상자 밖 %s' % txt
            col = P[6] * m[yy, xx] + P[2] * (1 - m[yy, xx])
            r = ramp[int(((P[ramp] - col) ** 2).sum(1).argmin())]
            img[Y, X] = bg if r == 2 else r
        print('  «%s» 폭 %d 높이 %d' % (txt, m.shape[1], m.shape[0]))
    ch = np.argwhere(old != img)
    assert ch[:, 0].min() >= Y0 and ch[:, 0].max() <= Y1 and ch[:, 1].min() >= X0 and ch[:, 1].max() <= X1
    d[po:po + pn] = img_to_cells(img)
    open(os.path.join(OUT, '369_kr.bin'), 'wb').write(bytes(d))
    a = np.concatenate([P[old[:240, :320]], np.zeros((240, 8, 3)), P[img[:240, :320]]], 1).astype(np.uint8)
    Image.fromarray(a).resize((a.shape[1] * 4, a.shape[0] * 4), Image.NEAREST).save(os.path.join(OUT, '미리보기_고지문_원본왼쪽_한글오른쪽.png'))
    return bytes(d)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    os.makedirs(OUT, exist_ok=True)
    build394(); build369()
