# -*- coding: utf-8 -*-
r"""대사 파일 전체(DATA 21~58, 파일 번호 k = 항목 21+k, 표 MAIN_L 0x060E50FC)를 VM 문법으로 함께 걷기.
  다른 파일로의 이동·호출(절대 위치)은 그 파일의 시작점으로 넣는다. 결과: 파일별 Parser(덮인 구간 cov, 참조 refs)
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vm, vmtest

FIRST, LAST = 21, 59


def walk(strict=False):
    codes = {}
    for i in range(FIRST, LAST + 1):
        e, h0, h1 = vmtest.entry(i)
        codes[i] = e[4:4 + h0]
    P = {i: vm.Parser(codes[i], vmtest.M) for i in codes}
    pending = {i: [('proc', 0)] for i in codes}
    errs = {}
    changed = True
    while changed:
        changed = False
        for i in codes:
            if not pending[i]:
                continue
            ent = pending[i]; pending[i] = []
            p = P[i]
            if not hasattr(p, 'cov'):
                p.cov = []; p.seen = set()
            p.todo = list(ent)
            try:
                p.program_more()
            except Exception as ex:
                errs.setdefault(i, []).append(str(ex))
            for kind, f, t in p.far:
                j = FIRST + f
                if j in codes and (kind, t) not in P[j].__dict__.get('seen', set()):
                    pending[j].append((kind, t)); changed = True
            p.far = []
    return P, codes, errs


def gaps(p, n):
    cov = sorted(p.cov); g = []; o = []; x = 0
    for a, b in cov:
        if a > x: g.append((x, a))
        if a < x: o.append((a, min(x, b)))
        x = max(x, b)
    if x < n: g.append((x, n))
    return g, o


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    P, codes, errs = walk()
    tg = 0; tr = 0
    for i in codes:
        g, o = gaps(P[i], len(codes[i]))
        s = sum(b - a for a, b in g); tg += s; tr += len(P[i].refs)
        print(i, 'refs', len(P[i].refs), '빈틈', len(g), s, 'B 겹침', len(o), ('오류 ' + errs[i][0]) if i in errs else '', ' '.join('%X-%X' % x for x in g[:5]))
    print('합: refs', tr, '빈틈', tg, 'B')


def fill_gaps(P, codes):
    """빈틈을 단위(mlist·blk·09절차·T)로 «정확히» 메울 수 있으면 메움(되짚기 탐색). 못 메운 빈틈을 돌려줌."""
    sys.setrecursionlimit(20000)
    left = {}
    for i in codes:
        p = P[i]; n = len(codes[i])
        g, _o = gaps(p, n)
        for a, b in g:
            memo = {}

            def tile(x):
                if x == b:
                    return []
                if x in memo:
                    return memo[x]
                memo[x] = None
                for kind in ('blk', 'mcall', 'mlist', 'proc', 'T'):
                    q = vm.Parser(p.c, vmtest.M)
                    try:
                        y = q.unit(kind, x)[-1][1]
                    except Exception:
                        continue
                    if x < y <= b:
                        rest = tile(y)
                        if rest is not None:
                            memo[x] = [(kind, x, y)] + rest
                            return memo[x]
                return None
            units = tile(a)
            if units is None:
                left.setdefault(i, []).append((a, b)); continue
            for kind, x, y in units:
                p.unit(kind, x); p.cov.append((x, y))
        left.setdefault(i, [])
    return left
