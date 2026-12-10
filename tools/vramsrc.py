# -*- coding: utf-8 -*-
r"""스테이트 VRAM(VDP1·VDP2)의 64 B 조각을 DATA 항목(work/dec, 풀린 것·날것)·ISO 파일에서 찾아 출처 지도 만들기.
  python tools/vramsrc.py <스테이트이름> [VDP2_VRAM|VDP1_VRAM]
"""
import collections, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8')
name = sys.argv[1]; tag = sys.argv[2] if len(sys.argv) > 2 else 'VDP2_VRAM'
V = open(os.path.join(ROOT, 'work', 'mem', name, tag + '.bin'), 'rb').read()
CH = 64
want = {}
for a in range(0, len(V), CH):
    b = V[a:a + CH]
    if len(set(b)) >= 6:
        want.setdefault(b, []).append(a)
src = {}
dd = os.path.join(ROOT, 'work', 'dec')
files = [(f, open(os.path.join(dd, f), 'rb').read()) for f in sorted(os.listdir(dd))]
iso = os.path.join(ROOT, 'work', 'iso')
files += [('ISO:' + f, open(os.path.join(iso, f), 'rb').read()) for f in sorted(os.listdir(iso)) if f not in ('DATA.BIN',) and os.path.getsize(os.path.join(iso, f)) < 8 << 20]
for f, d in files:
    for b, addrs in want.items():
        if b in src: continue
        k = d.find(b)
        if k >= 0:
            src[b] = (f, k)
runs = collections.OrderedDict()
for a in range(0, len(V), CH):
    b = V[a:a + CH]
    if b in src:
        f, k = src[b]; runs.setdefault(f, []).append((a, k))
tot = sum(1 for b in want)
print('뚜렷한 조각', sum(len(v) for v in want.values()), '찾음', sum(len(want[b]) for b in src))
for f, l in runs.items():
    print('%-16s 조각 %4d  VRAM %05X~%05X  파일 %X~%X' % (f, len(l), l[0][0], l[-1][0] + CH, min(k for _, k in l), max(k for _, k in l) + CH))
miss = [a for b, addrs in want.items() if b not in src for a in addrs]
miss.sort()
print('못 찾음', len(miss), ' '.join('%05X' % a for a in miss[:30]))
