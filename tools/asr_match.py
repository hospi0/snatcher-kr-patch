# -*- coding: utf-8 -*-
r"""받아쓰기(work/asr) ↔ 대사 표(work/text/jp.tsv) 대조 — 줄마다 가장 비슷한 대사(2글자 겹침 비율)
  python tools/asr_match.py → work/asr/_match.tsv (파일·시각·받아쓰기·점수·대사id·대사) + 파일별 요약
"""
import collections, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8')


def norm(t):
    t = re.sub(r'＠.', '', t).replace('￥', '')
    return re.sub(r'[\s、。・！？!?「」『』（）()…ー〜~,.\-　]', '', t)


def bg(t):
    return set(t[i:i + 2] for i in range(len(t) - 1))


rows = [l.split('\t') for l in open(os.path.join(ROOT, 'work', 'text', 'jp.tsv'), encoding='utf-8').read().splitlines()[1:]]
J = [(r[0], r[3], bg(norm(r[3]))) for r in rows]
idx = collections.defaultdict(set)
for k, (_, _, b) in enumerate(J):
    for x in b: idx[x].add(k)
HALL = {'ご視聴ありがとうございました', 'BGM', 'おやすみなさい', 'ありがとうございました'}
out = ['파일\t시작\t끝\t받아쓰기\t점수\t대사id\t대사']; summ = []
ad = os.path.join(ROOT, 'work', 'asr')
for f in sorted(x for x in os.listdir(ad) if x.endswith('.json')):
    segs = json.load(open(os.path.join(ad, f), encoding='utf-8')); good = bad = 0; badsec = 0
    for s in segs:
        t = s['t'].strip(); n = norm(t)
        if not n or t in HALL or len(n) < 3:
            continue
        b = bg(n); cand = collections.Counter()
        for x in b:
            for k in idx.get(x, ()): cand[k] += 1
        best = (0, None)
        for k, c in cand.most_common(30):
            sc = c / len(b)
            if sc > best[0]: best = (sc, k)
        sc, k = best
        if sc >= 0.5: good += 1
        else: bad += 1; badsec += s['e'] - s['s']
        out.append('%s\t%.1f\t%.1f\t%s\t%.2f\t%s\t%s' % (f[:-5], s['s'], s['e'], t, sc, J[k][0] if k is not None else '', J[k][1] if k is not None else ''))
    summ.append((f[:-5], good, bad, badsec))
open(os.path.join(ad, '_match.tsv'), 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
for f, g, b, s in summ:
    if b: print('%-10s 맞음 %3d  없음 %3d (%.0f초)' % (f, g, b, s))
print('합: 맞음', sum(x[1] for x in summ), '없음', sum(x[2] for x in summ), '(%.0f초)' % sum(x[3] for x in summ))
