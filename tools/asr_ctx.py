# -*- coding: utf-8 -*-
r"""빈 받아쓰기 음성을 앞 음성(문맥)과 이어 붙여 다시 (2026-12-09) — 앞 클립 뒤 0.5초 무음 + 대상
  whisper-venv python -I tools\asr_ctx.py [이름...] → work/asr_ctx/<이름>.json (대상 구간만, 시각은 대상 기준)
"""
import json, os, subprocess, sys
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
from faster_whisper import WhisperModel
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FF = r'C:\claude\utils\ffmpeg-9.0.1-essentials_build\bin\ffmpeg.exe'
src = os.path.join(ROOT, 'work', 'asr'); od = os.path.join(ROOT, 'work', 'asr_ctx'); os.makedirs(od, exist_ok=True)
def load(n):
    r = subprocess.run([FF, '-v', 'error', '-i', os.path.join(ROOT, 'work', 'iso', n + '.AIF'), '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768
allv = sorted(f[:-5] for f in os.listdir(src) if f.endswith('.json'))
txt = {n: json.load(open(os.path.join(src, n + '.json'), encoding='utf-8')) for n in allv}
want = sys.argv[1:] or [n for n in allv if not txt[n]]
m = WhisperModel('large-v3', device='cuda', compute_type='float16')
for n in want:
    i = allv.index(n); prev = next((allv[j] for j in range(i - 1, -1, -1) if txt[allv[j]]), None)
    ctx = load(prev)[-16000 * 8:] if prev else np.zeros(0, np.float32)
    a = load(n); off = (len(ctx) + 8000) / 16000
    full = np.concatenate([ctx, np.zeros(8000, np.float32), a])
    prompt = ''.join(x['t'] for x in txt[prev])[-100:] if prev else None
    segs, _ = m.transcribe(full, language='ja', beam_size=5, condition_on_previous_text=True, vad_filter=False, initial_prompt=prompt, word_timestamps=True)
    res = []
    for s in segs:
        w = [x for x in (s.words or []) if x.start >= off - 0.2]
        if w: res.append({'s': round(max(0, w[0].start - off), 2), 'e': round(w[-1].end - off, 2), 't': ''.join(x.word for x in w), 'p': round(s.no_speech_prob, 2)})
    json.dump(res, open(os.path.join(od, n + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(n, '%.1f초' % (len(a) / 16000), '앞=' + str(prev), ' / '.join(x['t'] for x in res), flush=True)
