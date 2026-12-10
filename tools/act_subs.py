# -*- coding: utf-8 -*-
r"""ACT 대사 음성 번역(work/vsub/act_ko.tsv: 번호 \t 번역, 조각은 « / ») → 자막표 work/vsub/act_subs.tsv (2026-12-09)
  시간 = 줄 길이(work/act/clips.tsv 초)를 조각 글자 수 비율로 나눔. 음성 열 = «ACT-섹터» (vsub.load_subs 가 열쇠로 바꿈)
  python tools/act_subs.py
"""
import os, sys
sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
clips = {}
for l in open(os.path.join(ROOT, 'work', 'act', 'clips.tsv'), encoding='utf-8').read().splitlines()[1:]:
    c = (l.split('\t') + [''])[:6]; clips[int(c[0])] = c
out = ['음성\t시작\t끝\t받아쓰기\t번역']; n = 0
for l in open(os.path.join(ROOT, 'work', 'vsub', 'act_ko.tsv'), encoding='utf-8').read().splitlines()[1:]:
    if not l.strip(): continue
    i, ko = l.split('\t', 1); i = int(i); ko = ko.strip()
    if not ko: continue
    seg = os.path.join(ROOT, 'work', 'vsub', 'act_seg_%d.tsv' % i)
    if os.path.exists(seg):  # 긴 줄: 구간 시각 파일(시작 끝 번역) 그대로
        _, act, sec, ln, dur, jp = clips[i]
        for k, sl in enumerate(open(seg, encoding='utf-8').read().splitlines()[1:]):
            if not sl.strip(): continue
            a, b, p = sl.split('\t', 2)
            out.append('\t'.join(['%s-%s' % (act, sec), '%.2f' % float(a), '%.2f' % (float(b) + 0.3), jp[:40] if k == 0 else '(이어서)', p.strip()])); n += 1
        continue
    _, act, sec, ln, dur, jp = clips[i]; dur = float(dur)
    parts = [p.strip() for p in ko.split(' / ') if p.strip()]
    tot = sum(len(p) for p in parts); t = 0.0
    for k, p in enumerate(parts):
        e = dur if k == len(parts) - 1 else t + dur * len(p) / tot
        out.append('\t'.join(['%s-%s' % (act, sec), '%.2f' % t, '%.2f' % (e + (0.5 if k == len(parts) - 1 else 0)), jp if k == 0 else '(이어서)', p]))
        t = e; n += 1
open(os.path.join(ROOT, 'work', 'vsub', 'act_subs.tsv'), 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
print('act_subs.tsv %d줄' % n)
