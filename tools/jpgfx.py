# -*- coding: utf-8 -*-
r"""일본어 그림 글자 한글화 엔진 (2026-12-07 하스피 «전부 해야지 일본어만 뽑아서 깔끔하게 미리보기 만들고 한글화해»)
  스프라이트 묶음(tools/sprfr.py) 의 «장면»을 화면처럼 합성 → 상자 안 일본어 화소만 지우고(바탕 한 색 / 주변 번지기) →
  4배 초과 표본 AA 한글(속·테두리·그림자) → 그 상자 «원래 색 번호» 중 가장 가까운 색으로 → 장면의 주인 스프라이트 화소에 되씀.
  상자 밖·스프라이트 밖 화소 변경 0 (검사). 같은 화소를 여러 장면이 쓰면 함께 바뀜.
  작업 = JOBS (tools/jpgfx_jobs.py) · python tools/jpgfx.py [번호…] → work/gfx/jp/NNN_kr.bin + 미리보기 work/gfx/미리보기_일본어그림/
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import sprfr as S

FD = r'C:\claude\utils\font'
FONTS = {'G': FD + r'\nanum-gothic\NanumGothicBold.ttf', 'GX': FD + r'\nanum-gothic\NanumGothicExtraBold.ttf',
         'G0': FD + r'\nanum-gothic\NanumGothic.ttf',
         'M': FD + r'\nanum-myeongjo\NanumMyeongjoExtraBold.ttf', 'H': FD + r'\blackhansans\BlackHanSans-Regular.ttf',
         'J': FD + r'\jua\Jua-Regular.ttf', 'P': FD + r'\nanum-pen\NanumPenScript-Regular.ttf',
         'D': FD + r'\dohyeon\DoHyeon-Regular.ttf'}
SS = 4
PIX = {'B7': (FD + r'\Galmuri-v2.40.3\Galmuri7.ttf', 8), 'B9': (FD + r'\Galmuri-v2.40.3\Galmuri9.ttf', 10),
       'B11': (FD + r'\Galmuri-v2.40.3\Galmuri11-Bold.ttf', 12)}       # 아주 작은 글자(8px 이하)만 — 화소 글꼴 원래 크기
PREV = os.path.join(ROOT, 'work', 'gfx', '미리보기_일본어그림')


def canvas(d, ents, W=320, H=224):
    """→ 보이는 번호, 주인(가장 위 덮는 스프라이트, 투명 화소 포함), 주인 안 좌표, 주인 아래 보이는 번호"""
    idx = np.full((H, W), -1, int); oe = np.full((H, W), -1, int); oy = np.zeros((H, W), int); ox = np.zeros((H, W), int)
    under = np.full((H, W), -1, int)
    for k, e in enumerate(ents):
        a = S.sprite(d, e).astype(int)
        Y0, X0 = e['y'], e['x']; ys = slice(max(0, Y0), min(H, Y0 + e['h'])); xs = slice(max(0, X0), min(W, X0 + e['w']))
        aa = a[ys.start - Y0:ys.stop - Y0, xs.start - X0:xs.stop - X0]
        under[ys, xs] = idx[ys, xs]
        v = idx[ys, xs]; idx[ys, xs] = np.where(aa > 0, aa, np.where(v >= 0, v, 0))
        oe[ys, xs] = k
        yy, xx = np.mgrid[ys, xs]; oy[ys, xs] = yy - Y0; ox[ys, xs] = xx - X0
    return idx, oe, oy, ox, under


def font_for(key, h):
    """«한» 잉크 높이가 h*SS 가 되는 글꼴"""
    best = None
    for s in range(4 * SS, 120 * SS):
        f = ImageFont.truetype(FONTS[key], s); bx = f.getbbox('한')
        if bx[3] - bx[1] <= h * SS: best = f
        else: break
    return best


def pix_cov(txt, key, track=0, vertical=False, vgap=1):
    if vertical:
        gs = [pix_cov(c, key) for c in txt if c != ' ']; W_ = max(g.shape[1] for g in gs)
        H_ = sum(g.shape[0] + int(vgap) for g in gs); a = np.zeros((H_, W_)); y = 0
        for g in gs:
            x = (W_ - g.shape[1]) // 2; a[y:y + g.shape[0], x:x + g.shape[1]] = g; y += g.shape[0] + int(vgap)
        return a[:y - int(vgap)]
    path, sz = PIX[key]; f = ImageFont.truetype(path, sz); top = f.getbbox('한')[1]
    W_ = int(f.getlength(txt) + track * len(txt)) + 8; im = Image.new('L', (W_, sz * 2)); dr = ImageDraw.Draw(im); x = 1
    for c in txt:
        dr.text((x, -top + 1), c, font=f, fill=255); x += f.getlength(c) + track
    a = (np.asarray(im) > 127).astype(float); ys, xs = np.nonzero(a)
    return a[1:ys.max() + 1, xs.min():xs.max() + 1]


def pix_wide(txt, key, xs=1.5, bold=1, track=0, space=None):
    """화소 글꼴을 글자마다 가로로 늘림(열 복제, 흐림 없음) + 가로 굵게 — 넓적한 굵은 원본(옵션 메뉴 가나)"""
    gs = []
    for c in txt:
        if c == ' ':
            gs.append(None); continue
        g = pix_cov(c, key); cols = [int(i / xs) for i in range(int(round(g.shape[1] * xs)))]; g = g[:, cols]
        if bold:
            g2 = np.zeros((g.shape[0], g.shape[1] + bold)); 
            for b in range(bold + 1): g2[:, b:b + g.shape[1]] = np.maximum(g2[:, b:b + g.shape[1]], g)
            g = g2
        gs.append((g, c in '~～-ー=＝'))
    gs = [None if t is None else t for t in gs]
    H_ = max(t[0].shape[0] for t in gs if t is not None); sp = space if space is not None else 5
    W_ = sum((t[0].shape[1] + track) if t is not None else sp for t in gs); a = np.zeros((H_, W_)); x = 0
    for t in gs:
        if t is None: x += sp; continue
        g, mid = t; y = (H_ - g.shape[0]) // 2 if mid else H_ - g.shape[0]   # 물결·줄표는 세로 가운데
        a[y:y + g.shape[0], x:x + g.shape[1]] = g; x += g.shape[1] + track
    return a[:, :x - track]


def text_cov(txt, key, h, track=0.0, vertical=False, vgap=1.0, wscale=1.0, bold=0):
    """→ 1배 해상도 덮임(0~1) 배열 — 0행 = «한» 윗선. track·vgap = 1배 px · bold = 4배 해상도에서 넓힐 px"""
    if key in PIX: return pix_cov(txt, key, track, vertical, vgap)
    f = font_for(key, h); top = f.getbbox('한')[1]; hb = f.getbbox('한')
    chars = list(txt)
    if not vertical:
        W_ = int(sum(f.getlength(c) for c in chars) + track * SS * len(chars)) + 8 * SS; H_ = int(h * 1.6 * SS) + 4 * SS
        im = Image.new('L', (W_, H_)); dr = ImageDraw.Draw(im); x = 2 * SS
        for c in chars:
            dr.text((x, -top + 2 * SS), c, font=f, fill=255); x += f.getlength(c) + track * SS
    else:
        cw = hb[2] - hb[0]; W_ = int(cw * 1.4) + 4 * SS; step = (hb[3] - hb[1]) + vgap * SS
        H_ = int(step * len(chars)) + 6 * SS
        im = Image.new('L', (W_, H_)); dr = ImageDraw.Draw(im); y = 2 * SS
        for c in chars:
            bb = f.getbbox(c); gw = bb[2] - bb[0]
            if c in '.,。、': dr.text((W_ / 2 - bb[0], y - top - (hb[3] - hb[1]) * 0.55), c, font=f, fill=255)
            elif '가' <= c <= '힣': dr.text(((W_ - f.getlength(c)) / 2, y - top), c, font=f, fill=255)   # 한글 = 글자 칸 가운데(세로줄 곧게)
            else: dr.text(((W_ - gw) / 2 - bb[0], y - top), c, font=f, fill=255)
            y += step if c not in ' ' else step / 2
    if bold:
        from PIL import ImageFilter
        im = im.filter(ImageFilter.MaxFilter(2 * bold + 1))
    if wscale != 1.0:
        im = im.resize((max(1, int(im.width * wscale)), im.height), Image.LANCZOS)
    a = np.asarray(im).astype(float) / 255
    ys, xs = np.nonzero(a > 0.02)
    a = a[:, xs.min() // SS * SS:(xs.max() // SS + 1) * SS]
    a = a[2 * SS:] if not vertical else a[ys.min() // SS * SS:]
    hh = a.shape[0] // SS * SS; ww = a.shape[1] // SS * SS
    a = a[:hh, :ww].reshape(hh // SS, SS, ww // SS, SS).mean((1, 3))
    ys = np.nonzero(a.max(1) > 0.02)[0]
    return a[:ys.max() + 1]


def dilate(a, r=1, diag=True):
    p = np.pad(a, r); o = np.zeros_like(a)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if not diag and dy and dx: continue
            o = np.maximum(o, p[r + dy:r + dy + a.shape[0], r + dx:r + dx + a.shape[1]])
    return o


def inpaint(rgb, mask, it=400):
    """mask 화소를 둘레에서 번져 채움(바깥부터 차례로 평균)"""
    img = rgb.astype(float).copy(); m = mask.copy(); H, W = m.shape
    for _ in range(it):
        if not m.any(): break
        acc = np.zeros_like(img); cnt = np.zeros((H, W))
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            sh = np.roll(np.roll(img, dy, 0), dx, 1); sm = np.roll(np.roll(~m, dy, 0), dx, 1)
            acc += sh * sm[..., None]; cnt += sm
        fill = m & (cnt > 0)
        img[fill] = acc[fill] / cnt[fill][:, None]; m = m & ~fill
    return img


def nearest(rgb, cand, P):
    C = P[cand].astype(float)
    d = ((rgb[..., None, :] - C[None, None]) ** 2).sum(-1)
    return np.array(cand)[d.argmin(-1)]


def run_job(d, P, frames, j, log):
    ents = frames[j['f']]; idx, oe, oy, ox, under = canvas(d, ents)
    if 'overlay' in j:                 # 덮개 스프라이트들(장면 안 차례) 빼고 그린 것 = 아래 층
        under = canvas(d, [e for k, e in enumerate(ents) if k not in j['overlay']])[0]
    x0, y0, x1, y1 = j['box']
    sub = idx[y0:y1, x0:x1].copy(); own = oe[y0:y1, x0:x1] >= 0
    # ── 지울 화소
    sub_rgb = P[np.clip(sub, 0, 255) % len(P)].astype(float)
    if 'sel' in j:                     # 색으로 고르기: sel(rgb 배열) → 참/거짓
        tm = j['sel'](sub_rgb) & (sub > 0)
    elif 'col' in j:                   # 이 색 번호들이 글자
        tm = np.isin(sub, j['col'])
    else:                              # 바탕 색(들) 아닌 것 = 글자
        bgs = j.get('bg')
        if bgs is None:
            vals, cnts = np.unique(sub[sub >= 0], return_counts=True); bgs = [int(vals[cnts.argmax()])]
        tm = ~np.isin(sub, bgs) & (sub >= 0)
        if j.get('bg0'): tm &= sub != 0
    if 'keep' in j:                    # 지우지 않을 상자(상자 좌표, 화면 기준)
        for kx0, ky0, kx1, ky1 in j['keep']:
            tm[max(0, ky0 - y0):ky1 - y0, max(0, kx0 - x0):kx1 - x0] = False
    if j.get('grow', 0): tm = dilate(tm.astype(float), j['grow']) > 0
    tm &= own
    cand = sorted(set(int(v) for v in np.unique(sub[sub >= 0])) | set(j.get('extra', [])))
    fill = j.get('fill', 'flat')
    if fill == 'clear':
        base_idx = sub.copy(); base_idx[tm] = 0; base_rgb = None
    elif fill == 'under':              # 덮개 스프라이트의 글자 → 아래 층이 보이게
        und = under[y0:y1, x0:x1]; base_idx = sub.copy(); base_idx[tm] = np.maximum(und[tm], 0)
        base_rgb = P[base_idx % len(P)].astype(float)
    elif fill == 'flat':
        if 'bgidx' in j: b = j['bgidx']
        else:
            vals, cnts = np.unique(sub[(~tm) & (sub >= 0)], return_counts=True); b = int(vals[cnts.argmax()])
        base_idx = sub.copy(); base_idx[tm] = b; base_rgb = P[base_idx % len(P)].astype(float)
    else:                              # 'inpaint'
        rr = inpaint(sub_rgb, tm); base_idx = sub.copy()
        base_idx[tm] = nearest(rr[tm][None], [c for c in cand if c not in j.get('col', [])], P)[0]
        base_rgb = P[base_idx % len(P)].astype(float); base_rgb[tm] = rr[tm]
    # ── 한글 덮임
    H_, W_ = sub.shape; cov = np.zeros((H_, W_));
    for ln in j['lines']:
        t, lx, ly, h = ln[:4]; o = ln[4] if len(ln) > 4 else {}
        if o.get('bmp') is not None:
            a = np.array(o['bmp'], float)
        elif o.get('wide'):
            a = pix_wide(t, o.get('font', j.get('font', 'B9')), **o['wide'])
        else:
          a = text_cov(t, o.get('font', j.get('font', 'G')), h, o.get('track', j.get('track', 0)), o.get('v', False), o.get('vgap', 1.0), o.get('ws', j.get('ws', 1.0)), o.get('bold', j.get('bold', 0)))
        if o.get('droprows'):
            a = np.delete(a, o['droprows'], 0)
        if o.get('fitw'):
            fw = o['fitw']; hi = Image.fromarray((a * 255).astype(np.uint8)).resize((fw * SS, a.shape[0] * SS), Image.LANCZOS)
            a = np.asarray(hi).astype(float).reshape(a.shape[0], SS, fw, SS).mean((1, 3)) / 255
        al = o.get('align', j.get('align', 'l'))
        X = lx - x0 - (a.shape[1] // 2 if al == 'c' else (a.shape[1] if al == 'r' else 0)); Y = ly - y0
        if o.get('valign') == 'c': Y -= a.shape[0] // 2
        hh, ww = a.shape
        if X < 0 or Y < 0 or X + ww > W_ or Y + hh > H_:
            log.append('넘침 %s %s (%d,%d,%d,%d) 상자 %s' % (j['n'], t, X + x0, Y + y0, ww, hh, j['box']))
        ys0, xs0 = max(0, -Y), max(0, -X)
        cov[max(0, Y):Y + hh, max(0, X):X + ww] = np.maximum(cov[max(0, Y):Y + hh, max(0, X):X + ww], a[ys0:ys0 + min(hh, H_ - max(0, Y)), xs0:xs0 + min(ww, W_ - max(0, X))])
    fg = j['fg']; out = base_rgb.copy() if base_rgb is not None else None
    if fill == 'clear':
        out = np.zeros((H_, W_, 3)); bgmask = base_idx > 0
        out[bgmask] = P[base_idx[bgmask] % len(P)]
    lay = np.zeros((H_, W_))                       # 새로 칠한 덮임(투명 바탕일 때 화소 정함)
    if 'sh' in j:                                  # 그림자 (dx, dy, 색)
        dx, dy, sc = j['sh']; s = np.zeros_like(cov); s[dy:, dx:] = cov[:H_ - dy, :W_ - dx]
        out = out * (1 - s[..., None]) + np.array(sc, float) * s[..., None]; lay = np.maximum(lay, s)
    if 'ol' in j:                                  # 테두리 (두께, 색) — 4배에서 둥글게 넓힌 덮임
        w_, oc = j['ol']; o_ = np.clip(dilate(cov, w_), 0, 1)
        out = out * (1 - o_[..., None]) + np.array(oc, float) * o_[..., None]; lay = np.maximum(lay, o_)
    if isinstance(fg[0], (list, tuple)):           # 세로 그라데이션 (위 색, 아래 색) — 글자 잉크 범위 기준
        ys = np.nonzero(cov.max(1) > 0.1)[0]; t = np.clip((np.arange(H_) - ys.min()) / max(1, ys.max() - ys.min()), 0, 1)
        fgc = np.array(fg[0], float)[None] * (1 - t[:, None]) + np.array(fg[1], float)[None] * t[:, None]
        fgc = np.repeat(fgc[:, None], W_, 1)
    else:
        fgc = np.broadcast_to(np.array(fg, float), (H_, W_, 3))
    out = out * (1 - cov[..., None]) + fgc * cov[..., None]; lay = np.maximum(lay, cov)
    ncand = [c for c in cand if c != 0] if fill == 'clear' else cand
    if j.get('avoid'): ncand = [c for c in ncand if c not in j['avoid']]
    new = nearest(out, ncand, P)
    if fill == 'clear':
        new = np.where(lay > j.get('cut', 0.35), new, base_idx)
    else:
        keepm = (lay < 0.06) & ~tm
        new = np.where(keepm, sub, new)
        new = np.where(lay < 0.06, base_idx, new)
    lost = int(((new != sub) & ~own).sum())
    if lost: log.append('스프라이트 밖 %s f%d %d 화소 버림' % (j['n'], j['f'], lost))
    new = np.where(own, new, sub)
    # ── 되쓰기
    uses = {}
    for e in ents: uses[e['src']] = uses.get(e['src'], 0) + 1
    ch = np.argwhere(new != sub); nw = 0; shared = 0
    for yy, xx in ch:
        Y, X = yy + y0, xx + x0; e = ents[oe[Y, X]]; v = int(new[yy, xx])
        if uses[e['src']] > 1 and not j.get('shared_ok'):
            shared += 1; continue
        if under[Y, X] >= 0 and v == under[Y, X]: v = 0                # 아래 층과 같으면 투명(덮개 스프라이트)
        d[e['src'] + oy[Y, X] * e['w'] + ox[Y, X]] = v; nw += 1
    if shared: log.append('여러 번 쓰인 스프라이트라 안 씀 %s f%d %d 화소' % (j['n'], j['f'], shared))
    return nw


def frame_img(d, P, ents, box, z=3):
    x0, y0, x1, y1 = box
    im = S.render(d, ents, P)[y0:y1, x0:x1]
    return Image.fromarray(im).resize(((x1 - x0) * z, (y1 - y0) * z), Image.NEAREST)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    import jpgfx_jobs as JJ
    os.makedirs(PREV, exist_ok=True); os.makedirs(os.path.join(ROOT, 'work', 'gfx', 'jp'), exist_ok=True)
    want = set(map(int, sys.argv[1:]))
    byn = {}
    for j in JJ.JOBS:
        if not want or j['n'] in want: byn.setdefault(j['n'], []).append(j)
    fnt = ImageFont.truetype(FONTS['G'], 16)
    for n, jobs in byn.items():
        d0 = bytes(S.load(n)); d = S.load(n); frames, P, px = S.parse(d); log = []
        bk = jobs[0].get('bank', 0)                      # 12-10: 팔레트 뱅크(361 메모 = 뱅크 1, 게임 colr 0x1600)
        if bk: P = P[256 * bk:256 * (bk + 1)]
        tot = sum(run_job(d, P, frames, j, log) for j in jobs)
        # 화소 구획 밖 변경 0 검사
        diff = np.nonzero(np.frombuffer(d0, np.uint8) != np.frombuffer(bytes(d), np.uint8))[0]
        assert len(diff) == 0 or (diff.min() >= px[0] and diff.max() < px[0] + px[1]), ('화소 구획 밖 변경', n)
        open(os.path.join(ROOT, 'work', 'gfx', 'jp', '%03d_kr.bin' % n), 'wb').write(bytes(d))
        # 미리보기: 장면마다 원본 | 한글 (3배)
        shown = []
        for j in jobs:
            key = (j['f'], tuple(j.get('view', j['box'])))
            if key in shown: continue
            shown.append(key)
        rows = []
        for f, vb in shown:
            a = frame_img(d0, P, frames[f], vb); b = frame_img(bytes(d), P, frames[f], vb)
            r = Image.new('RGB', (a.width * 2 + 12, a.height + 22), (70, 70, 70)); r.paste(a, (0, 22)); r.paste(b, (a.width + 12, 22))
            ImageDraw.Draw(r).text((4, 2), '%d번 장면 %d — 원본 | 한글' % (n, f), font=fnt, fill=(255, 255, 0)); rows.append(r)
        W = max(r.width for r in rows); H = sum(r.height + 6 for r in rows)
        sh = Image.new('RGB', (W, H), (50, 50, 50)); y = 0
        for r in rows: sh.paste(r, (0, y)); y += r.height + 6
        sh.save(os.path.join(PREV, '%03d.png' % n))
        print(n, '바뀐 화소', tot, '|', '; '.join(log) if log else '')
