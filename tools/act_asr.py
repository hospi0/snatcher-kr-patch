# -*- coding: utf-8 -*-
r"""ACT1~3.CAT(트랙 2 form2, 4비트 IMA ADPCM 상위 니블 먼저, 16kHz 모노 추정) 풀기·받아쓰기 (2026-12-09)
  whisper-venv python -I tools\act_asr.py → work/act/ACTn.json [{s,e,t,sec0,sec1}] (sec = 파일 안 섹터, 2,324 B = 4,648 표본)
  ⚠코덱·표본율은 받아쓰기 품질로 고른 값(코드 확인 전). 자막 열쇠는 섹터.
"""
import json, os, sys
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T2 = r'D:\hospi\My Documents\한글패치\SS\ss\Snatcher (Japan)\Snatcher (Japan) (Track 2).bin'
ACT = {'ACT1': (225, 4843), 'ACT2': (225 + 4843, 8337), 'ACT3': (225 + 4843 + 8337, 228775 - 217125)}   # 트랙 2 안 섹터, 섹터 수
SR = 16000; SPS = 4648   # 말 빠르기로 16kHz 추정(12-09) — 코드 확인 전
STEP = [7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767]
IDX = [-1, -1, -1, -1, 2, 4, 6, 8] * 2


def raw(name):
    a, n = ACT[name]; f = open(T2, 'rb'); f.seek(2352 * a); out = bytearray()
    for i in range(n): s = f.read(2352); out += s[24:24 + 2324]
    return bytes(out)


def decode(b):
    a = np.frombuffer(b, np.uint8); nib = np.stack([a >> 4, a & 15], 1).reshape(-1)
    p = 0; i = 0; o = np.empty(len(nib), np.float32)
    for k, n in enumerate(nib.tolist()):
        st = STEP[i]; d = st >> 3
        if n & 1: d += st >> 2
        if n & 2: d += st >> 1
        if n & 4: d += st
        p = p - d if n & 8 else p + d
        p = -32768 if p < -32768 else 32767 if p > 32767 else p
        i += IDX[n]; i = 0 if i < 0 else 88 if i > 88 else i; o[k] = p
    o -= np.convolve(o, np.ones(511) / 511, 'same')        # 직류 흐름 제거
    return o / 32768


if __name__ == '__main__':
    from faster_whisper import WhisperModel
    m = WhisperModel('large-v3', device='cuda', compute_type='float16')
    od = os.path.join(ROOT, 'work', 'act'); os.makedirs(od, exist_ok=True)
    for name in sys.argv[1:] or ACT:
        x = decode(raw(name)); np.save(os.path.join(od, name + '_32k.npy'), x.astype(np.float16))
        y = np.interp(np.arange(int(len(x) * 16000 / SR)) * SR / 16000, np.arange(len(x)), x).astype(np.float32)
        segs, _ = m.transcribe(y, language='ja', beam_size=5, vad_filter=False, condition_on_previous_text=False)
        res = []
        for s in segs:
            res.append({'s': round(s.start, 2), 'e': round(s.end, 2), 't': s.text.strip(), 'p': round(s.no_speech_prob, 2),
                        'sec0': int(s.start * SR / SPS), 'sec1': int(s.end * SR / SPS)})
        json.dump(res, open(os.path.join(od, name + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        print(name, '%.0f초' % (len(x) / SR), len(res), '줄', flush=True)
