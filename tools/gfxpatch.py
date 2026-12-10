# -*- coding: utf-8 -*-
r"""그림 한글화 항목 → DATA.BIN 제자리 넣기 (2026-12-07 하스피 «현재까지 모두 통과 빌더 연결해»)
  넣는 것: work/gfx/394_kr.bin·369_kr.bin(gfx_kr.py) + work/gfx/jp/NNN_kr.bin(jpgfx.py·report_kr.py)
  항목이 원래 압축이면 lz.compress_opt 로 다시 압축(캐시 work/gfx/cache/NNN_<md5>.lz) → 원래 섹터 수 안이어야 함, 목차 크기(u16 반워드) 고침.
  무압축이면 크기 같아야 함. 원래 섹터 범위 밖 변경 0 은 poc.py 가 검사.
  python tools/gfxpatch.py  → 검사만(넣을 항목·압축 크기·자리)
"""
import hashlib, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import lz

TOC = 0x362F4
# 통과한 것만(2026-12-07): 미완 357·363~368·454·497·262 는 빼 둠
JP = [237, 238, 250, 252, 253, 261, 361, 362, 363, 364, 365, 366, 375, 489] + list(range(267, 281))
GFX = [394, 369]
CACHE = os.path.join(ROOT, 'work', 'gfx', 'cache')


def sources():
    out = {}
    for n in GFX:
        out[n] = os.path.join(ROOT, 'work', 'gfx', '%03d_kr.bin' % n)
    for n in JP:
        out[n] = os.path.join(ROOT, 'work', 'gfx', 'jp', '%03d_kr.bin' % n)
    return out


def packed(n, new, raw):
    """원래 압축 여부에 맞춰 넣을 바이트"""
    try:
        comp_orig = lz.decompress(raw) is not None and struct.unpack_from('>I', raw, 0)[0] < 0x200000
    except Exception:
        comp_orig = False
    dec = open(os.path.join(ROOT, 'work', 'dec', '%03d.bin' % n), 'rb').read()
    if comp_orig and lz.decompress(raw) == dec:
        os.makedirs(CACHE, exist_ok=True)
        cp = os.path.join(CACHE, '%03d_%s.lz' % (n, hashlib.md5(new).hexdigest()[:12]))
        if os.path.exists(cp):
            c = open(cp, 'rb').read()
        else:
            c = lz.compress_opt(new)
            if len(c) % 2: c += b'\0'
            assert lz.decompress(c) == new
            open(cp, 'wb').write(c)
        return c, True
    assert raw == dec, '항목 %d 무압축인데 풀린 파일과 다름' % n
    assert len(new) == len(raw), '항목 %d 무압축 크기 바뀜' % n
    return new, False


def apply(new_data, main_l):
    """new_data·main_l 고쳐 씀 → 허용 섹터 집합"""
    allowed = set(); rep = []
    for n, p in sources().items():
        new = open(p, 'rb').read()
        s, h = struct.unpack_from('>HH', main_l, TOC + n * 4)
        raw = bytes(new_data[s * 2048:s * 2048 + h * 2])
        dec = open(os.path.join(ROOT, 'work', 'dec', '%03d.bin' % n), 'rb').read()
        if new == dec:
            continue
        b, comp = packed(n, new, raw)
        secs = (h * 2 + 2047) // 2048
        if len(b) > secs * 2048:
            sys.exit('⛔ 그림 항목 %d 압축 %d B > 자리 %d B' % (n, len(b), secs * 2048))
        new_data[s * 2048:(s + secs) * 2048] = b + bytes(secs * 2048 - len(b))
        struct.pack_into('>H', main_l, TOC + n * 4 + 2, len(b) // 2)
        allowed |= set(range(s, s + secs))
        rep.append('%d(%s %d/%d)' % (n, '압축' if comp else '무압축', len(b), secs * 2048))
    print('그림 항목 %d개: %s' % (len(rep), ' '.join(rep)))
    return allowed


def verify(d2, m2):
    for n, p in sources().items():
        new = open(p, 'rb').read(); raw = lz.entry(n, d2, m2)
        dec = open(os.path.join(ROOT, 'work', 'dec', '%03d.bin' % n), 'rb').read()
        if new == dec: continue
        got = raw if len(raw) == len(new) and raw == new else lz.decompress(raw)
        assert got == new, '그림 항목 %d 되읽기 불일치' % n


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    d = bytearray(open(os.path.join(ROOT, 'work', 'iso', 'DATA.BIN'), 'rb').read())
    m = bytearray(open(os.path.join(ROOT, 'work', 'iso', 'MAIN_L.BIN'), 'rb').read())
    apply(d, m); verify(bytes(d), bytes(m)); print('✅ 검사 통과(되읽기 일치)')
