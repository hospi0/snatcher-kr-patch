# -*- coding: utf-8 -*-
r"""ACT 대사 음성 «줄» 단위 받아쓰기 (2026-12-09)
  줄 표 = MAIN_L 0x060EB5A8 + 번호×12 {u8 ACT, u8 0, u16 시작 섹터, u32 길이(B), u16 ?, u8 0x0A, u8 0}, 1,041줄(ACT 1~3)
  재생 = 0x060BD3BC(R4 = 번호) → 0x060EA2C0 = 시작 섹터, 진행 0x060FABB4(섹터), 4섹터씩 GFS 읽기
  whisper-venv python -I tools\act_clips.py → work/act/clips.tsv (번호·ACT·섹터·길이·초·받아쓰기)
"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from act_asr import raw, decode, SR
sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def table():
    m = open(os.path.join(ROOT, 'work', 'iso', 'MAIN_L.BIN'), 'rb').read(); o = 0x060EB5A8 - 0x060B0000; out = []
    for i in range(2000):
        r = m[o + i * 12:o + i * 12 + 12]
        if r[0] not in (1, 2, 3): break
        out.append((i, r[0], struct.unpack_from('>H', r, 2)[0], struct.unpack_from('>I', r, 4)[0], struct.unpack_from('>H', r, 8)[0]))
    return out


if __name__ == '__main__':
    from faster_whisper import WhisperModel
    m = WhisperModel('large-v3', device='cuda', compute_type='float16')
    R = {k: raw('ACT%d' % k) for k in (1, 2, 3)}
    od = os.path.join(ROOT, 'work', 'act'); os.makedirs(od, exist_ok=True)
    out = open(os.path.join(od, 'clips.tsv'), 'w', encoding='utf-8'); out.write('번호\tACT\t섹터\t길이\t초\t받아쓰기\n')
    for i, act, sec, ln, x in table():
        b = R[act][sec * 2324:sec * 2324 + ln]
        a = decode(b); n = int(len(a) * 16000 / SR)
        y = np.concatenate([np.zeros(8000, np.float32), np.interp(np.arange(n) * SR / 16000, np.arange(len(a)), a).astype(np.float32), np.zeros(8000, np.float32)])
        segs, _ = m.transcribe(y, language='ja', beam_size=5, vad_filter=False, condition_on_previous_text=False)
        t = ''.join(s.text.strip() for s in segs)
        out.write(f'{i}\t{act}\t{sec}\t{ln}\t{len(a) / SR:.2f}\t{t}\n'); out.flush()
        if i % 50 == 0 or i == 199: print(i, act, sec, '%.1f초' % (len(a) / SR), t, flush=True)
