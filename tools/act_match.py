# -*- coding: utf-8 -*-
r"""ACT 줄 받아쓰기(work/act/clips.tsv) ↔ 대사 표(work/text/jp.tsv) 대조 (2026-12-09)
  점수 = 받아쓰기 2글자 조각 중 가장 잘 맞는 대사 줄(앞뒤 줄 이어 붙인 것 포함)에 든 비율
  python tools/act_match.py → work/act/match.tsv (번호·ACT·섹터·초·점수·받아쓰기·대사id·대사)
"""
import collections, os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def norm(t):
    t = re.sub(r'＠.', '', t).replace('￥', '')
    t = t.replace('ＪＵＮＫＥＲ', 'ジャンカー').replace('JUNKER', 'ジャンカー')
    return re.sub(r'[\s、。・！？!?「」『』（）()…ー〜~,.\-　▽]', '', t)


def bg(t):
    return set(t[i:i + 2] for i in range(len(t) - 1))


rows = [l.split('\t') for l in open(os.path.join(ROOT, 'work', 'text', 'jp.tsv'), encoding='utf-8').read().splitlines()[1:]]
J = [(r[0], r[3]) for r in rows]
B = [bg(norm(t)) for _, t in J]
B2 = [B[i] | B[i + 1] if i + 1 < len(B) else B[i] for i in range(len(B))]   # 두 줄 이어진 경우
idx = collections.defaultdict(set)
for k, b in enumerate(B):
    for x in b: idx[x].add(k)
out = ['번호\tACT\t섹터\t초\t점수\t받아쓰기\t대사id\t대사']
for l in open(os.path.join(ROOT, 'work', 'act', 'clips.tsv'), encoding='utf-8').read().splitlines()[1:]:
    i, act, sec, ln, dur, t = (l.split('\t') + [''])[:6]
    q = bg(norm(t)); best = (0, -1)
    if q:
        cand = collections.Counter(k for x in q for k in idx[x])
        for k, _ in cand.most_common(30):
            for kk in (k, k - 1):
                if kk >= 0:
                    sc = len(q & B2[kk]) / len(q)
                    if sc > best[0]: best = (sc, kk)
    k = best[1]
    out.append('\t'.join([i, act, sec, dur, '%.2f' % best[0], t, J[k][0] if k >= 0 else '', J[k][1] if k >= 0 else '']))
open(os.path.join(ROOT, 'work', 'act', 'match.tsv'), 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
sc = [float(x.split('\t')[4]) for x in out[1:]]
print('줄 %d · 점수<0.5 %d · <0.3 %d' % (len(sc), sum(s < 0.5 for s in sc), sum(s < 0.3 for s in sc)))
