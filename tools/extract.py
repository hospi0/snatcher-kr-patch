# -*- coding: utf-8 -*-
r"""대사 추출기 (2026-12-06) — VM 문법으로 코드를 «도달 가능한 곳 전부» 걸어 모은 문자열 참조 기준.
  파일 = DATA 항목 21~59 (항목 59 는 문자열 없는 코드). 검산: 풀 문자열 12,725개 전부 참조됨·빈틈 0·겹침 0·엉뚱한 참조 0.
  풀 문자열 = u16 글자 코드(work/codemap.tsv)… + 00. 0x7F71 = 줄바꿈 → ￥ 로 적음.
  출력 work/text/jp.tsv : id(항목_풀위치16진) · 참조 수 · 참조 종류(F1=대사 출력, M=선택지, F0=그 밖 내장 함수) · 원문
        work/text/refs.tsv: 항목 · 코드 위치 · v · 종류 (재조립에서 u16 v 를 고쳐 쓸 자리)
  python tools/extract.py        (추출 → work/text)
  python tools/extract.py tsv    (번역 TSV → my files/tsv/snatcher_NNN.tsv, 18KB)
"""
import collections, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import vmall, vmpool, vmtest

NL = 0x7F71


def codemap():
    cm = {}
    for l in open(os.path.join(ROOT, 'work', 'codemap.tsv'), encoding='utf-8').read().splitlines()[1:]:
        a, k, ch = l.split('\t'); cm[int(a, 16)] = ch
    return cm


def decode(pool, s, cm):
    out = []; x = s
    while x < len(pool) and pool[x] != 0:
        v = struct.unpack_from('>H', pool, x)[0]
        out.append('￥' if v == NL else cm.get(v, '{%04X}' % v)); x += 2
    return ''.join(out)


def collect():
    P, codes, errs = vmall.walk(); left = vmall.fill_gaps(P, codes)
    if errs or any(left.values()):
        sys.exit('⛔ 걷기 오류/빈틈: %s %s' % (errs, {k: v for k, v in left.items() if v}))
    return P, codes


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    cm = codemap(); P, codes = collect()
    od = os.path.join(ROOT, 'work', 'text'); os.makedirs(od, exist_ok=True)
    rows = []; refrows = []; miss = 0
    for i in codes:
        e, h0, h1 = vmtest.entry(i); pool = e[4 + h0:4 + h0 + h1]
        starts = vmpool.pool_starts(pool)
        by = collections.defaultdict(list)
        for pos, v, k in P[i].refs:
            s = vmpool.ref_pos(pool, v); by[s].append((pos, k))
            refrows.append('%d\t%X\t%X\t%s' % (i, pos, v, k))
        for s in starts:
            if s not in by:
                miss += 1; continue
            rs = sorted(by[s]); kinds = sorted(set(k.split('.')[0] for _, k in rs))
            rows.append((i, rs[0][0], '%d_%04X' % (i, s), len(rs), ','.join(kinds), decode(pool, s, cm)))
    if miss:
        sys.exit('⛔ 참조 없는 문자열 %d' % miss)
    rows.sort()
    with open(os.path.join(od, 'jp.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('id\t참조\t종류\t원문\n')
        for r in rows:
            f.write('%s\t%d\t%s\t%s\n' % r[2:])
    with open(os.path.join(od, 'refs.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('항목\t위치\tv\t종류\n' + '\n'.join(refrows) + '\n')
    txt = [r[5] for r in rows]; chars = sum(len(t.replace('￥', '')) for t in txt)
    kc = collections.Counter(r[4] for r in rows)
    print('문자열 %d · 고유 %d · 글자 %d · 참조 %d · 종류 %s' % (len(rows), len(set(txt)), chars, len(refrows), dict(kc)))


if __name__ == '__main__' and len(sys.argv) == 1:
    main()


SPLIT = 18 * 1024


def write_tsv():
    """work/text/jp.tsv → my files/tsv/snatcher_NNN.tsv (같은 원문은 한 줄로 합침, 위치 = 첫 id(xN), 18KB 단위)"""
    rows = [l.split('\t') for l in open(os.path.join(ROOT, 'work', 'text', 'jp.tsv'), encoding='utf-8').read().splitlines()[1:]]
    first = {}; cnt = collections.Counter()
    for rid, n, k, t in rows:
        cnt[t] += 1; first.setdefault(t, (rid, k))
    od = os.path.join(ROOT, 'my files', 'tsv'); os.makedirs(od, exist_ok=True)
    for f in os.listdir(od):
        if f.startswith('snatcher_') and f.endswith('.tsv'):
            os.remove(os.path.join(od, f))
    head = '번호\t위치\tJP\tKO\n'; files = []; cur = head; no = 0; seen = set()
    for rid, n, k, t in rows:
        if t in seen:
            continue
        seen.add(t); no += 1
        pos = rid + ('(x%d)' % cnt[t] if cnt[t] > 1 else '')
        line = '%05d\t%s\t%s\t\n' % (no, pos, t)
        if len((cur + line).encode('utf-8')) > SPLIT and cur != head:
            files.append(cur); cur = head
        cur += line
    files.append(cur)
    for i, c in enumerate(files, 1):
        open(os.path.join(od, 'snatcher_%03d.tsv' % i), 'w', encoding='utf-8', newline='\n').write(c)
    print('번역 TSV %d줄(같은 원문 합침) → my files/tsv/snatcher_001~%03d.tsv' % (no, len(files)))


if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'tsv':
    write_tsv()
