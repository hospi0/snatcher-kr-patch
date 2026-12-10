# -*- coding: utf-8 -*-
r"""글자 없는 음성 장면 다시 받아쓰기 — 고유명사 힌트(initial_prompt)·앞 문맥 이어 받기 (2026-12-10, asr_all.py 바탕)
  12-10 하스피 «깁슨이 … 몰아붙였다 다음에 대사 하나 더» → A0·A1·C1·D4 가 «글자 있는 음성»으로 잘못 분류돼 자막이 빠짐.
  C:\claude\utils\whisper-venv\Scripts\python.exe -I tools\asr_prompt.py A0 A1 C1 D4  → work/asr_p/SDAIF_<이름>.json [{s,e,t}]
"""
import json, os, subprocess, sys
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
from faster_whisper import WhisperModel
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FF = r'C:\claude\utils\ffmpeg-9.0.1-essentials_build\bin\ffmpeg.exe'
od = os.path.join(ROOT, 'work', 'asr_p'); os.makedirs(od, exist_ok=True)
PROMPT = ('ギリアン・シード、メタルギア、ミカ、ハリー、ジャン・ジャック・ギブスン、ナポレオン、ベンソン、カトリーヌ、ジェイミー、'
          'ジャンカー、スナッチャー、ネオ・コウベ・シティ、キョウト・サミット、リトル・ジョン、核、おやじさん。')
m = WhisperModel('large-v3', device='cuda', compute_type='float16')
for n in sys.argv[1:]:
    f = 'SDAIF_%s.AIF' % n
    r = subprocess.run([FF, '-v', 'error', '-i', os.path.join(ROOT, 'work', 'iso', f), '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True)
    a = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768
    segs, _ = m.transcribe(a, language='ja', beam_size=5, initial_prompt=PROMPT, condition_on_previous_text=True,
                           vad_filter=True, vad_parameters=dict(min_silence_duration_ms=300))
    res = [{'s': round(s.start, 2), 'e': round(s.end, 2), 't': s.text.strip()} for s in segs]
    json.dump(res, open(os.path.join(od, f[:-4] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(f, '%.1f초' % (len(a) / 16000), len(res), flush=True)
