# -*- coding: utf-8 -*-
r"""빈 받아쓰기(VAD 가 버림) 음성을 VAD 끄고 다시 (2026-12-09)
  C:\claude\utils\whisper-venv\Scripts\python.exe -I tools\asr_novad.py → work/asr_novad/<이름>.json
"""
import json, os, subprocess, sys
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
from faster_whisper import WhisperModel
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FF = r'C:\claude\utils\ffmpeg-9.0.1-essentials_build\bin\ffmpeg.exe'
src = os.path.join(ROOT, 'work', 'asr'); od = os.path.join(ROOT, 'work', 'asr_novad'); os.makedirs(od, exist_ok=True)
m = WhisperModel('large-v3', device='cuda', compute_type='float16')
for f in sorted(os.listdir(src)):
    if not f.endswith('.json') or json.load(open(os.path.join(src, f), encoding='utf-8')): continue
    out = os.path.join(od, f)
    if os.path.exists(out): continue
    r = subprocess.run([FF, '-v', 'error', '-i', os.path.join(ROOT, 'work', 'iso', f[:-5] + '.AIF'), '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True)
    a = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768
    segs, _ = m.transcribe(a, language='ja', beam_size=5, condition_on_previous_text=False, vad_filter=False)
    res = [{'s': round(s.start, 2), 'e': round(s.end, 2), 't': s.text} for s in segs]
    json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f, '%.1f초 peak %.2f' % (len(a) / 16000, float(np.abs(a).max()) if len(a) else 0), ' / '.join(x['t'] for x in res), flush=True)
