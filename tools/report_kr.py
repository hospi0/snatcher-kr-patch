# -*- coding: utf-8 -*-
r"""«스내처에 관한 고찰» 보고서 13쪽 한글화 (2026-12-07 하스피 «전부 해야지»)
  같은 글이 두 벌: 267 = 스프라이트판(장면 0~12, 검은 상자 스프라이트 위 흰 글자, 장면 6·7 은 팔레트 뱅크 2·3)
                  268~280 = VDP2 셀판(쪽마다 240×128, 16×16 칸 가로 15 / 279 만 가로 30)
  흰 글자 화소를 바탕(검정)으로 지우고 갈무리9(화소 글꼴, 한글 10px 간격, 줄 12px) 로 다시 짬.
  줄마다 쓸 수 있는 폭 = 두 판 모두에서 «검은 바탕(그림 아님)» 이고 스프라이트판은 스프라이트 안 — 두 판 같은 배치.
  python tools/report_kr.py → work/gfx/jp/267_kr.bin · 268~280_kr.bin + 미리보기 work/gfx/미리보기_일본어그림/267_보고서.png
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import sprfr as S, jpgfx as J, gfxsurvey as g

FONT = ImageFont.truetype(r'C:\claude\utils\font\Galmuri-v2.40.3\Galmuri9.ttf', 10)
LH = 12; X0 = 20; X1 = 226

# 쪽마다 [(문단, 들여쓰기 px, 매단 들여쓰기 px)] — 매단 = 둘째 줄부터 시작 x 더함(（１）항목)
# 규칙: 부호 뒤 공백 없음
KO = [
    [('【스내처에 관한 고찰】', 12, 0), ('', 0, 0), ('왜 스내처는 겨울이 되면 나타나는가?', 10, 0), ('왜 스내처는 야행성인가?', 0, 0), ('나는 이 의문의 해답을 얻었다.', 0, 0)],
    [('스내처의 드라큘라 같은 습성은 모두 태양 광선을 피하기 위해 생긴 것이다.', 10, 0),
     ('스내처가 태양 광선을 싫어하는 이유,그것은 스내처의 불완전한 인공 피부에 있다.', 10, 0)],
    [('그들의 인공 피부는 자외선(중파장 자외선,장파장 자외선)을 오래 쬐면 인공 피부 기저층의 멜라노사이트(멜라닌 과립)가 이상 증식해,악성 흑색종(멜라노마)과 비슷한 일종의 피부암 증상을 일으킨다.', 10, 0)],
    [('사람으로 치면 「햇볕에 타는 것」이 목숨을 앗아 가는 것이다.', 10, 0)],
    [('이 자외선과 인공 피부의 관계야말로 스내처를 몰아붙일 열쇠가 될 것이다.', 10, 0),
     ('그들의 인공 피부가 완전히 자리 잡기까지는 적어도 반년이 걸린다.', 10, 0)],
    [('이상으로 스내처를 가려낼 몇 가지 방법을 생각할 수 있다.', 10, 0), ('', 0, 0),
     ('피부 상태를 조사한다.피부가 악성 흑색종으로 변했는지 살핀다.', 36, 36, '(1)')],
    [('냄새를 맡는다.', 24, 24, '(2)'), ('피부가 암으로 변했다면 암세포에서 분비되는 특유의 악취가 난다.', 16, 16)],
    [('꽃가루를 조사한다.', 24, 24, '(3)'),
     ('스내처는 스노·스기(설삼)라는 특수한 삼나무가 자라는 지역에 숨어 있는 것으로 보인다.그래서 그들이 나타난 현장에서는 반드시 이 꽃가루가 확인된다.', 24, 24)],
    [('스노·스기는 알레르겐이 되어 목의 통증이나 재채기 등을 일으킨다.', 10, 0)],
    [('자외선 차단제 「선스크린」의 소지.', 36, 36, '(4)'),
     ('스내처는 자외선으로부터 피부를 지키려고 한겨울에도 자외선 차단제를 바른다.', 36, 36)],
    [('자외선 차단제는 선번을 일으키는 중파장 자외선과 선탠을 일으키는 장파장 자외선을 막아 주기 때문이다.', 10, 0)],
    [('이 가운데 (1),(4)는 꽤 유력한 단서가 될 것이다.', 10, 0),
     ('또 예방뿐 아니라 암으로 변한 인공 피부의 관리도 받고 있을 것이다.', 10, 0)],
    [('……나는 그 병원을 마침내 찾아냈다.', 0, 0), ('', 0, 0), ('PS.', 0, 0),
     ('바운티 헌터인 랜덤·해질이라는 남자를 조심해라!', 0, 0)],
]


def label_gap(row, xs):
    return False


def adv(c):
    if '\uac00' <= c <= '\ud7a3': return 10
    if c == ' ': return 5
    if c in '「」【】『』（）': return 10
    return int(round(FONT.getlength(c))) + 1


def glyph(c):
    im = Image.new('L', (16, 16)); ImageDraw.Draw(im).text((0, 0), c, font=FONT, fill=255)
    return np.asarray(im) > 127


def is_bg(rgb):
    r, gg, b = rgb[..., 0].astype(int), rgb[..., 1].astype(int), rgb[..., 2].astype(int)
    return (np.maximum(np.maximum(r, gg), b) < 60)


def is_text(rgb):
    r, gg, b = rgb[..., 0].astype(int), rgb[..., 1].astype(int), rgb[..., 2].astype(int)
    mx = np.maximum(np.maximum(r, gg), b); mn = np.minimum(np.minimum(r, gg), b)
    return (mx >= 60) & (mx - mn < 48)


def picture_mask(rgb):
    """사진(색 있는 덩어리) 둘레 3px 까지 — 흰 테두리 보호"""
    r, gg, b = rgb[..., 0].astype(int), rgb[..., 1].astype(int), rgb[..., 2].astype(int)
    col = (np.maximum(np.maximum(r, gg), b) - np.minimum(np.minimum(r, gg), b)) >= 48
    m = np.zeros(col.shape, bool)
    ys, xs = np.nonzero(col)
    if len(ys) > 30:
        # 색 화소가 몰린 상자(큰 덩어리) — 글자는 색이 없음
        m[max(0, ys.min() - 3):ys.max() + 4, max(0, xs.min() - 3):xs.max() + 4] = True
    return m


def layout(page, avail_rows, y0):
    """→ [(글자, x, y)], 쓴 줄 수 · avail_rows(r, 시작 x) = 그 줄에서 쓸 수 있는 오른쪽 끝 · 넘치면 예외"""
    out = []; r = 0
    for para in page:
        txt, ind, hang = para[:3]; label = para[3] if len(para) > 3 else None
        if txt == '':
            r += 1; continue
        x = X0 + ind; start = x
        while avail_rows(r, start) <= start + 12:          # 못 쓰는 줄 건너뜀
            r += 1; assert r < 9, ('쪽 넘침', txt[:20])
        if label:
            lx = X0 + 4 if label != '(3)' else 25
            for c in label:
                out.append((c, lx, y0 + r * LH)); lx += adv(c)
        for wi, w in enumerate(txt.split(' ')):
            piece = w if x == start else ' ' + w
            if x + sum(adv(c) for c in piece) > avail_rows(r, start):
                r += 1; start = x = X0 + hang; piece = w
                while avail_rows(r, start) <= start + 12:
                    r += 1; assert r < 9, ('쪽 넘침', txt[:20])
            for c in piece:
                if c != ' ': out.append((c, x, y0 + r * LH))
                x += adv(c)
        r += 1
    return out, r


def page_cells(n):
    d = bytearray(open(os.path.join(ROOT, 'work', 'dec', '%03d.bin' % n), 'rb').read())
    s = g.sections(bytes(d)); pal = next(o for t, o, k in s if t == 1); co, ck = next((o, k) for t, o, k in s if t == 0)
    P = g.rgb(np.frombuffer(bytes(d[pal:pal + 0x200]), '>u2').astype(int))
    cw = 30 if ck > 0x7800 else 15
    return d, P, co, ck, cw


def cell_off(co, cw, Y, X):
    ch = (Y // 16) * cw + X // 16; return co + ch * 256 + (Y % 16 // 8) * 128 + (X % 16 // 8) * 64 + (Y % 8) * 8 + X % 8


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    ds = S.load(267); d0s = bytes(ds); frames, Pall, px = S.parse(ds)
    prev = []
    for p in range(13):
        n = 268 + p; dc, Pc, co, ck, cw = page_cells(n); d0c = bytes(dc)
        im = g.cells(bytes(dc[co:co + ck]), cw)[:128, :240]; rgbc = Pc[im]
        ents = frames[p]; pb = S.pbase(ents[0]); Ps = Pall[pb:pb + 256]
        idx, oe, oy, ox, under = J.canvas(ds, ents)
        sidx = idx[:128, :240]; rgbs = Ps[np.clip(sidx, 0, 255)]; owns = oe[:128, :240] >= 0
        # 글줄 시작 y (셀판 첫 글자 행)
        tc = is_text(rgbc) & ~picture_mask(rgbc); ys = np.nonzero(tc.any(1))[0]; y0 = ys.min() - 1
        # 줄별 쓸 수 있는 오른쪽 끝: 두 판 모두 바탕/글자이고 그림 아님, 스프라이트 안
        okc = (is_bg(rgbc) | is_text(rgbc)) & ~picture_mask(rgbc)
        oks = owns & ~picture_mask(rgbs)              # 스프라이트 사각 안이면 검은 바탕을 새로 깔 수 있음
        ok = okc & oks

        y0 = max(y0, min(e['y'] for e in ents) - 1)

        def avail(r, xs, ok=ok, y0=y0):
            if y0 + r * LH + 12 > 128: return xs
            yy = slice(y0 + r * LH + 1, y0 + r * LH + 12); row = ok[yy].all(0); x = xs
            if xs >= 2 and label_gap(row, xs): pass
            while x < X1 and row[x]: x += 1
            return x
        if os.environ.get('DBG'):
            print(p, y0, [(r, avail(r, 20), avail(r, 56)) for r in range(9)])
        lay, nrows = layout(KO[p], avail, y0)
        for which, dd, d0, rgb, base_idx, own in (('s', ds, d0s, rgbs, sidx, owns), ('c', dc, d0c, rgbc, im, np.ones_like(owns))):
            tmask = is_text(rgb) & ~picture_mask(rgb) & own
            new = base_idx.copy()
            # 바탕 번호 = 가장 흔한 어두운 번호
            vals, cnts = np.unique(base_idx[is_bg(rgb) & own & (base_idx > 0)], return_counts=True); bgi = int(vals[cnts.argmax()])
            Pl = Ps if which == 's' else Pc
            new[tmask] = bgi
            if which == 's':                          # 스프라이트판: 사각 안(그림 빼고) 전부 검은 바탕
                new[own & ~picture_mask(rgb)] = bgi
            wi = int(np.argmin(((Pl.astype(int) - np.array([232, 232, 248])) ** 2).sum(1)))   # 흰 글자 번호
            for c, x, y in lay:
                gm = glyph(c); gy, gx = np.nonzero(gm)
                Y = gy + y; X = gx + x; okp = (Y < 128) & (X < 240)
                new[Y[okp], X[okp]] = wi
            ch = np.argwhere((new != base_idx))
            for yy, xx in ch:
                v = int(new[yy, xx])
                if which == 's':
                    if not own[yy, xx]: continue
                    e = ents[oe[yy, xx]]; dd[e['src'] + oy[yy, xx] * e['w'] + ox[yy, xx]] = v
                else:
                    dd[cell_off(co, cw, yy, xx)] = v
        open(os.path.join(ROOT, 'work', 'gfx', 'jp', '%03d_kr.bin' % n), 'wb').write(bytes(dc))
        # 미리보기(셀판 원본 | 셀판 한글 | 스프라이트판 한글)
        a = Image.fromarray(Pc[g.cells(d0c[co:co + ck], cw)[:128, :240]])
        b = Image.fromarray(Pc[g.cells(bytes(dc[co:co + ck]), cw)[:128, :240]])
        c_ = Image.fromarray(S.render(bytes(ds), ents, Pall)[:128, :240])
        prev.append((p, a, b, c_)); print('쪽', p, '줄', nrows, '글자', len(lay))
    open(os.path.join(ROOT, 'work', 'gfx', 'jp', '267_kr.bin'), 'wb').write(bytes(ds))
    z = 2; fnt = ImageFont.truetype(J.FONTS['G'], 16)
    sh = Image.new('RGB', (3 * 240 * z + 24, 13 * (128 * z + 26)), (60, 60, 60)); dr = ImageDraw.Draw(sh)
    for p, a, b, c_ in prev:
        y = p * (128 * z + 26)
        dr.text((4, y + 3), '보고서 %d쪽 — 원본 | 한글(셀판 %d번) | 한글(스프라이트판 267 장면 %d)' % (p + 1, 268 + p, p), font=fnt, fill=(255, 255, 0))
        for k, im in enumerate((a, b, c_)):
            sh.paste(im.resize((240 * z, 128 * z), Image.NEAREST), (k * (240 * z + 12), y + 24))
    sh.save(os.path.join(J.PREV, '267_보고서.png'))
