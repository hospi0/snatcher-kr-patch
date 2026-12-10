# -*- coding: utf-8 -*-
"""VM 전체 걷기 → 풀 문자열 참조 검사(참조 없는 문자열·엉뚱한 참조)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vmall, vmtest


def pool_starts(pool):
    st = []; x = 0
    while x < len(pool):
        while x < len(pool) and pool[x] == 0: x += 1
        if x >= len(pool): break
        st.append(x)
        while x < len(pool) and pool[x] != 0: x += 1
    return st


def ref_pos(pool, v):
    s = 2 * v - 1
    if 0 <= s < len(pool) and pool[s] == 0: s += 1
    return s


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    P, codes, errs = vmall.walk(); left = vmall.fill_gaps(P, codes)
    T = [0, 0, 0, 0, 0]
    for i in codes:
        e, h0, h1 = vmtest.entry(i); pool = e[4 + h0:4 + h0 + h1]
        refs = set(ref_pos(pool, v) for pos, v, k in P[i].refs)
        S = set(pool_starts(pool))
        m = sorted(S - refs); br = sorted(refs - S); g = left[i]; gs = sum(b - a for a, b in g)
        T[0] += len(S); T[1] += len(m); T[2] += len(br); T[3] += gs; T[4] += len(P[i].refs)
        if m or br or g or i in errs:
            print(i, '문자열', len(S), '참조없음', len(m), '엉뚱', len(br), '빈틈', gs, ' '.join('%X-%X' % x for x in g[:4]), errs.get(i, [''])[0])
    print('합: 문자열', T[0], '참조없음', T[1], '엉뚱', T[2], '빈틈', T[3], 'B · refs', T[4])
