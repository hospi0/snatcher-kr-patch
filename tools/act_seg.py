# -*- coding: utf-8 -*-
r"""ACT 긴 줄 구간 시각 받아쓰기 (2026-12-09) — whisper-venv python -I tools\act_seg.py 번호… → work/act/seg_<번호>.tsv (시작·끝·받아쓰기)"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from act_clips import table
from act_asr import raw, decode, SR
sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from faster_whisper import WhisperModel
m = WhisperModel('large-v3', device='cuda', compute_type='float16')
T = {r[0]: r for r in table()}
for n in map(int, sys.argv[1:]):
    _, act, sec, ln, _ = T[n]
    a = decode(raw('ACT%d' % act)[sec * 2324:sec * 2324 + ln])
    segs, _ = m.transcribe(a.astype(np.float32), language='ja', beam_size=5, vad_filter=False, condition_on_previous_text=False)
    with open(os.path.join(ROOT, 'work', 'act', 'seg_%d.tsv' % n), 'w', encoding='utf-8') as f:
        for s in segs:
            f.write('%.2f\t%.2f\t%s\n' % (s.start, s.end, s.text.strip()))
            print('%.2f\t%.2f\t%s' % (s.start, s.end, s.text.strip()), flush=True)
