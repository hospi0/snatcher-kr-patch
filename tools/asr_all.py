# -*- coding: utf-8 -*-
r"""음성 SDAIF_*.AIF 전부 받아쓰기 (2026-12-06) — whisper-venv 로 실행
  C:\claude\utils\whisper-venv\Scripts\python.exe -I tools\asr_all.py   → work/asr/<이름>.json [{s,e,t}]
"""
import json, os, subprocess, sys, wave
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
from faster_whisper import WhisperModel
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FF = r'C:\claude\utils\ffmpeg-9.0.1-essentials_build\bin\ffmpeg.exe'
od = os.path.join(ROOT, 'work', 'asr'); os.makedirs(od, exist_ok=True)
m = WhisperModel('large-v3', device='cuda', compute_type='float16')
names = sorted(f for f in os.listdir(os.path.join(ROOT, 'work', 'iso')) if f.startswith('SDAIF_') and f.endswith('.AIF'))
for f in names:
    out = os.path.join(od, f[:-4] + '.json')
    if os.path.exists(out): continue
    r = subprocess.run([FF, '-v', 'error', '-i', os.path.join(ROOT, 'work', 'iso', f), '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True)
    a = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768
    segs, _ = m.transcribe(a, language='ja', beam_size=5, condition_on_previous_text=False, vad_filter=True)
    res = [{'s': round(s.start, 2), 'e': round(s.end, 2), 't': s.text} for s in segs]
    json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f, '%.1f초' % (len(a) / 16000), len(res), flush=True)
