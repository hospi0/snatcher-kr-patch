# -*- coding: utf-8 -*-
r"""대사 항목 재조립기 (2026-12-06)
  항목 = u16 h0 · u16 h1 · 코드 h0 · 풀 h1 · u32 지역 변수 기준값(꼬리 앞 4 B, 그대로) · 채움(4바이트 정렬).
  풀 다시 쌓기 = 원본과 같은 «빽빽한» 배치: 풀[0]=00, 문자열 시작 s 에서 u16 글자… + 00, 다음 문자열은 바로 다음 바이트.
    참조 v = (s+1)//2  (s 홀수 → 2v−1 = s 첫 바이트(≠0) / s 짝수 → 2v−1 = 앞 문자열 끝 00 → 2v = s)  ← 게임 규칙 0x060C… 과 같음
  같은 문자열(같은 바이트)은 한 파일 안에서 한 번만 쌓음(옵션 dedup) — 무변경 왕복은 원본 순서·중복 그대로.
  코드 쪽은 refs.tsv 자리의 u16 v 만 고쳐 씀 → 코드 길이 불변. 풀 상한 0x10000(코드 적재 0x202F8000 − 풀 0x202E8000).
  python tools/rebuild.py          → 무변경 왕복 검사(원본 바이트 그대로 + 텍스트에서 다시 인코딩한 것 둘 다)
"""
import collections, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import vmpool, vmtest

FIRST, LAST = 21, 59
POOL_MAX = 0x10000
NL = 0x7F71


def load_refs():
    R = collections.defaultdict(list)
    for l in open(os.path.join(ROOT, 'work', 'text', 'refs.tsv'), encoding='utf-8').read().splitlines()[1:]:
        i, pos, v, k = l.split('\t'); R[int(i)].append((int(pos, 16), int(v, 16)))
    return R


def load_jp():
    rows = {}
    for l in open(os.path.join(ROOT, 'work', 'text', 'jp.tsv'), encoding='utf-8').read().splitlines()[1:]:
        f = l.split('\t'); rows[f[0]] = f[3]
    return rows


def raw_string(pool, s):
    x = s
    while pool[x] != 0: x += 2
    return pool[s:x]


def build_entry(i, R, newbytes, dedup=False):
    """newbytes: 풀위치 s → 새 문자열 바이트(u16 글자들, 00 없이). 없으면 원본 바이트."""
    e, h0, h1 = vmtest.entry(i)
    code = bytearray(e[4:4 + h0]); pool = e[4 + h0:4 + h0 + h1]; tail = len(e) - (4 + h0 + h1)
    starts = vmpool.pool_starts(pool)
    if not starts:
        return bytes(e), {}
    if starts[0] != 1 or pool[0] != 0:
        raise ValueError('항목 %d 풀 머리 다름' % i)
    out = bytearray(b'\x00'); where = {}; seen = {}
    for s in starts:
        b = newbytes.get(s, raw_string(pool, s))
        if len(b) & 1 or any(b[k] == 0 for k in range(0, len(b), 2)):
            raise ValueError('항목 %d 문자열 %X 바이트 이상' % (i, s))
        if dedup and b in seen:
            where[s] = seen[b]; continue
        where[s] = len(out); seen.setdefault(b, len(out))
        out += b + b'\x00'
    if len(out) > POOL_MAX:
        raise ValueError('항목 %d 풀 %X > 0x10000' % (i, len(out)))
    for pos, v in R.get(i, []):
        s = vmpool.ref_pos(pool, v); ns = where[s]
        struct.pack_into('>H', code, pos, (ns + 1) // 2)
    body = struct.pack('>HH', h0, len(out)) + bytes(code) + bytes(out)
    # 12-10: 꼬리 앞 4 B = u32 BE «지역 변수 기준값»(0x060B9108 로 읽어 0x060FD150 에 둠, 변수 0xA000~0xDFFF 의 비트 자리) — 언제나 그대로.
    #   예전엔 정렬 채움으로 보고 1~3 B 로 잘라 → 22번 0xFFFF → 시작부터 «말한다» 메뉴가 뜸(하스피 제보)
    t = e[len(e) - tail:]
    if not newbytes and not dedup: return body + t, where
    return body + t[:4] + bytes((-(len(body) + 4)) % 4), where


def verify(i, R, newent, expect):
    """refs 자리마다 새 항목에서 풀어 낸 바이트 == expect[원래 풀위치]"""
    e, h0, h1 = vmtest.entry(i); pool = e[4 + h0:4 + h0 + h1]
    nh0, nh1 = struct.unpack_from('>HH', newent, 0)
    ncode = newent[4:4 + nh0]; npool = newent[4 + nh0:4 + nh0 + nh1]
    assert nh0 == h0 and ncode[:0] == b''
    bad = 0
    for pos, v in R.get(i, []):
        nv = struct.unpack_from('>H', ncode, pos)[0]
        if raw_string(npool, vmpool.ref_pos(npool, nv)) != expect(pool, vmpool.ref_pos(pool, v)):
            bad += 1
    # 참조 자리 밖 코드는 그대로여야 함
    mask = set()
    for pos, v in R.get(i, []): mask.update((pos, pos + 1))
    diff = sum(1 for k in range(h0) if k not in mask and ncode[k] != e[4 + k])
    return bad, diff


def encoder():
    """글자 → 코드: 원본 대사에서 가장 많이 쓰인 코드(같은 그림 여러 코드 대비)"""
    cm = {}
    for l in open(os.path.join(ROOT, 'work', 'codemap.tsv'), encoding='utf-8').read().splitlines()[1:]:
        a, k, ch = l.split('\t'); cm[int(a, 16)] = ch
    freq = collections.Counter()
    for i in range(FIRST, LAST + 1):
        e, h0, h1 = vmtest.entry(i); pool = e[4 + h0:4 + h0 + h1]
        for s in vmpool.pool_starts(pool):
            b = raw_string(pool, s)
            for k in range(0, len(b), 2): freq[struct.unpack_from('>H', b, k)[0]] += 1
    best = {}
    for v, n in freq.most_common():
        best.setdefault('￥' if v == NL else cm[v], v)
    return best, cm


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    R = load_refs(); jp = load_jp(); enc, cm = encoder()
    same = 0; tb = 0; td = 0; reenc = 0
    for i in range(FIRST, LAST + 1):
        e, h0, h1 = vmtest.entry(i)
        a, _ = build_entry(i, R, {})
        same += a == e
        if a != e: print('⛔ 항목 %d 무변경 재조립이 원본과 다름' % i)
        # 텍스트 → 다시 인코딩(대표 코드) → 참조마다 같은 «글자»로 풀리는지
        pool = e[4 + h0:4 + h0 + h1]; nb = {}
        for s in vmpool.pool_starts(pool):
            t = jp['%d_%04X' % (i, s)]
            nb[s] = b''.join(struct.pack('>H', enc[ch]) for ch in t)
            reenc += nb[s] != raw_string(pool, s)
        b, _ = build_entry(i, R, nb, dedup=True)
        def norm(p, s):
            r = raw_string(p, s)
            return b''.join(struct.pack('>H', enc['￥' if v == NL else cm[v]]) for v in struct.unpack('>%dH' % (len(r) // 2), r))
        bad, diff = verify(i, R, b, norm); tb += bad; td += diff
    print('무변경 재조립 = 원본 %d/%d · 다시 인코딩(중복 합침): 참조 어긋남 %d · 참조 밖 코드 변화 %d · 대표 코드와 다른 원문 문자열 %d'
          % (same, LAST - FIRST + 1, tb, td, reenc))


if __name__ == '__main__':
    main()
