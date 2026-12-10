# -*- coding: utf-8 -*-
r"""DATA 항목 그림 전부 그리기 — 일본어 그림 글자 찾기용 모음판 (2026-12-07 하스피 «전부 그려서 일본어 그림 목록 뽑아줘 영어 빼고»)
  묶음 형식: 머리 {u32 종류<<24, u32 크기}… FF×8 → 구획 차례. 1 팔레트(RGB555 BE, 0x200 단위) · 0 VDP2 문자(16×16 256색, 칸 4개) ·
            3 = 문자 구획(0)이 있으면 맵, 없으면 VDP1 스프라이트 화소 · 2 = 장면표({u16 2000, u8 폭, u8 높이, u16, u16 화소/8, s16 x, s16 y} 12 B 항목)
  스프라이트는 장면표에서 «그럴듯한 12 B 항목»을 모두 훑어 (화소 위치·폭·높이)별로 하나씩 그림(위치 무시, 낱장).
  python tools/gfxsurvey.py → work/gfx/survey/NNN.png(항목별) · sheet_NN.png(모음판)
"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'work', 'gfx', 'survey')


def sections(d):
    out = []; o = 0
    while o + 8 <= len(d) and d[o:o + 8] != b'\xff' * 8:
        t, n = struct.unpack_from('>II', d, o)
        if t & 0xFFFFFF or (t >> 24) > 3 or n > len(d):
            return None
        out.append((t >> 24, n)); o += 8
        if len(out) > 8:
            return None
    base = o + 8; res = []
    for t, n in out:
        res.append((t, base, n)); base += n
    return res if base <= len(d) + 0x800 else None


def rgb(pal):
    return np.stack([(pal & 31) << 3, ((pal >> 5) & 31) << 3, ((pal >> 10) & 31) << 3], -1).astype(np.uint8)


def cells(px, cw=30):
    nch = len(px) // 256
    if nch == 0:
        return None
    ch = np.frombuffer(px[:nch * 256], np.uint8).reshape(nch, 2, 2, 8, 8).transpose(0, 1, 3, 2, 4).reshape(nch, 16, 16)
    cw = min(cw, nch); rows = (nch + cw - 1) // cw
    img = np.zeros((rows * 16, cw * 16), np.uint8)
    for k in range(nch):
        img[k // cw * 16:k // cw * 16 + 16, k % cw * 16:k % cw * 16 + 16] = ch[k]
    return img


def sprites(tab, pxlen):
    """장면표에서 그럴듯한 스프라이트 항목 (src, w, h)"""
    found = []
    for o in range(0, len(tab) - 11, 2):
        f, w, h, bank, src, x, y = struct.unpack_from('>HBBHHhh', tab, o)
        if f & 0xFF or not (8 <= w <= 320 and w % 8 == 0 and 4 <= h <= 240) or src * 8 + w * h > pxlen:
            continue
        if not (-320 <= x <= 640 and -240 <= y <= 480):
            continue
        found.append((src * 8, w, h))
    return sorted(set(found))


def render(d):
    s = sections(d)
    if not s:
        return None
    pal = next(((o, n) for t, o, n in s if t == 1), None)
    P = rgb(np.frombuffer(d[pal[0]:pal[0] + min(pal[1], 0x200)], '>u2').astype(int)) if pal else None
    if P is None or len(P) < 256:
        P2 = np.zeros((256, 3), np.uint8); P2[:, :] = np.arange(256)[:, None]
        if P is not None: P2[:len(P)] = P
        P = P2
    imgs = []
    has0 = any(t == 0 for t, _, _ in s)
    tab = next((d[o:o + n] for t, o, n in s if t == 2), b'')
    for t, o, n in s:
        if t == 0:
            im = cells(d[o:o + n])
            if im is not None: imgs.append(im)
        elif t == 3 and not has0:
            px = d[o:o + n]
            sp = sprites(tab, n) if tab else []
            # 겹치는 후보 거르기: 같은 src 는 가장 큰 것 하나
            best = {}
            for src, w, h in sp:
                if src not in best or w * h > best[src][0] * best[src][1]:
                    best[src] = (w, h)
            tiles = [np.frombuffer(px[src:src + w * h], np.uint8).reshape(h, w) for src, (w, h) in sorted(best.items())]
            if not tiles and n >= 64 * 16:
                w = 64; tiles = [np.frombuffer(px[:n // w * w], np.uint8).reshape(-1, w)]
            if tiles:
                # 줄 바꿈 배치(폭 480)
                W = 480; x = y = rh = 0; pos = []
                for tl in tiles:
                    h, w = tl.shape
                    if x + w > W: x = 0; y += rh + 2; rh = 0
                    pos.append((x, y)); x += w + 2; rh = max(rh, h)
                img = np.zeros((y + rh, W), np.uint8)
                for tl, (x, y) in zip(tiles, pos):
                    h, w = tl.shape; img[y:y + h, x:x + min(w, W)] = tl[:, :W]
                imgs.append(img)
            break
    if not imgs:
        return None
    W = max(i.shape[1] for i in imgs); H = sum(i.shape[0] + 4 for i in imgs)
    out = np.zeros((H, W, 3), np.uint8); out[:] = (40, 0, 40); y = 0
    for i in imgs:
        out[y:y + i.shape[0], :i.shape[1]] = P[i]; y += i.shape[0] + 4
    return out


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    os.makedirs(OUT, exist_ok=True)
    dd = os.path.join(ROOT, 'work', 'dec'); done = []
    for f in sorted(os.listdir(dd)):
        if not f.endswith('.bin') and not f.endswith('.raw'):
            continue
        n = int(f.split('.')[0]); d = open(os.path.join(dd, f), 'rb').read()
        if d[:4] not in (b'\x01\0\0\0', b'\x02\0\0\0', b'\x03\0\0\0'):
            continue
        im = render(d)
        if im is None:
            print('못 그림', n); continue
        Image.fromarray(im).save(os.path.join(OUT, '%03d.png' % n)); done.append((n, im))
    # 모음판: 폭 1440, 항목 번호 표시
    k = 0; SW = 1440
    while done:
        sheet = Image.new('RGB', (SW, 1080), (90, 90, 90)); dr = ImageDraw.Draw(sheet); x = y = rh = 0; used = 0
        for n, im in done:
            h, w = im.shape[:2]
            if w > SW: im = im[:, :SW]; w = SW
            if h > 1080 - 14: im = im[:1080 - 14]; h = im.shape[0]
            if x + w > SW: x = 0; y += rh + 16; rh = 0
            if y + h + 14 > 1080:
                break
            sheet.paste(Image.fromarray(im), (x, y + 14)); dr.text((x + 2, y), str(n), fill=(255, 255, 0))
            x += w + 6; rh = max(rh, h + 14); used += 1
        if used == 0:
            used = 1
        sheet.save(os.path.join(OUT, 'sheet_%02d.png' % k)); print('모음판', k, [n for n, _ in done[:used]]); k += 1
        done = done[used:]
