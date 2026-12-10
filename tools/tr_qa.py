# -*- coding: utf-8 -*-
r"""번역 TSV 받기 검사 (2026-12-07 하스피 «병합규칙 → ㄱㄱ») — 넣기 전 전수 검사·보고만(고치지 않음)
  받은 것: my files/Download/snatcher_NNN[_ko].tsv (번호·위치·JP·KO) ↔ 원본 my files/tsv/snatcher_NNN.tsv 대조
  대사 창: 본문 3줄 × 19칸(줄 끝 。？！ 등은 20번째 칸에 걸림 — 원문 분포: 가운데 줄 최대 19·마지막 줄 20은 전부 부호),
           원문은 ￥ 없이 길면 엔진이 19칸에서 자동으로 접음 → 한글은 빌더가 띄어쓰기 자리에서 접는다(낱말 안 끊김).
  선택지(M): 강조 막대 10칸(선택지.png 실측) · 원문이 더 길면 원문 길이.
  python tools/tr_qa.py → work/review/qa_*.tsv + 요약
"""
import collections, glob, os, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, '..', 'samsp-rpg-kr-patch', 'tools'))
REV = os.path.join(ROOT, 'work', 'review')
W, HANG, LINES, MENU = 19, '。、？！）」』…・ー，．,.?!)~～', 3, 10
TAG = re.compile(r'＠.')


def translit(s):
    import importlib.util
    sp = importlib.util.spec_from_file_location('nc', os.path.join(ROOT, '..', 'samsp-rpg-kr-patch', 'tools', 'name_check.py'))
    m = importlib.util.module_from_spec(sp)
    src = open(sp.origin, encoding='utf-8').read().replace('import extract as X', '')
    exec(compile(src, sp.origin, 'exec'), m.__dict__)
    return m.translit(s)


def load(pat):
    out = {}
    for p in sorted(glob.glob(pat)):
        k = int(re.search(r'snatcher_(\d+)', os.path.basename(p)).group(1))
        raw = open(p, 'rb').read()
        bom = raw.startswith(b'\xef\xbb\xbf')
        lines = raw.decode('utf-8-sig').split('\n')
        out[k] = (p, bom, [l.rstrip('\r') for l in lines])
    return out


def cells(s):
    return len(TAG.sub('', s))


def wrap(seg):
    """띄어쓰기 자리에서 19칸 접기(부호는 20번째 칸 허용) → 줄 목록 · 한 낱말이 19칸 넘으면 그 자리에서 끊음"""
    words = TAG.sub('', seg).split(' '); lines = []; cur = ''
    for w in words:
        cand = (cur + ' ' + w) if cur else w
        lim = W + (1 if cand and cand[-1] in HANG else 0)
        if len(cand) <= lim:
            cur = cand; continue
        if cur: lines.append(cur)
        cur = w
        while cur and len(cur) > W + (1 if cur[-1] in HANG else 0):
            lines.append(cur[:W]); cur = cur[W:]
    lines.append(cur)
    return lines


def main():
    sys.stdout.reconfigure(encoding='utf-8'); os.makedirs(REV, exist_ok=True)
    got = load(os.path.join(ROOT, 'my files', 'Download', 'snatcher_*.tsv'))
    org = load(os.path.join(ROOT, 'my files', 'tsv', 'snatcher_*.tsv'))
    kind = {l.split('\t')[0]: l.split('\t')[2] for l in open(os.path.join(ROOT, 'work', 'text', 'jp.tsv'), encoding='utf-8').read().splitlines()[1:]}
    P = collections.defaultdict(list)          # 문제 종류 → (번호, 위치, 설명, JP, KO)
    rows = []
    for k in sorted(org):
        if k not in got:
            P['형식'].append((k, '', '파일 없음', '', '')); continue
        po, _, lo = org[k]; pg, bom, lg = got[k]
        if bom: P['형식'].append((k, '', 'BOM', '', ''))
        lo = [l for l in lo if l]; lg = [l for l in lg if l]
        if lg[0].split('\t') != lo[0].split('\t'):
            P['형식'].append((k, '', '머리 다름 %s' % lg[0], '', ''))
        if len(lg) != len(lo):
            P['형식'].append((k, '', '줄 수 %d ≠ 원본 %d (칸 안 실개행?)' % (len(lg), len(lo)), '', ''))
        go = {l.split('\t')[0]: l.split('\t') for l in lo[1:]}
        for l in lg[1:]:
            f = l.split('\t')
            if len(f) != 4:
                P['형식'].append((k, f[0] if f else '', '열 %d개' % len(f), '', l[:80])); continue
            n, pos, jp, ko = f
            o = go.get(n)
            if not o:
                P['형식'].append((n, pos, '원본에 없는 번호', jp, ko)); continue
            if o[1] != pos or o[2] != jp:
                P['형식'].append((n, pos, '위치·원문 바뀜(원본 %s)' % o[1], jp, ko))
            rows.append((n, o[1], o[2], ko))
    print('받은 파일 %d · 원본 %d · 줄 %d' % (len(got), len(org), len(rows)))

    hangul = collections.Counter(); other = collections.Counter(); spacefix = 0
    for n, pos, jp, ko in rows:
        id0 = pos.split('(')[0]; kd = kind.get(id0, '?')
        if not ko.strip():
            P['빈 번역'].append((n, pos, kd, jp, ko)); continue
        # 토큰
        for name, rx in (('색 태그 ＠', r'＠.'), ('▽', '▽'), ('「」', '[「」]'), ('『』', '[『』]'), ('《》', '[《》]')):
            a, b = re.findall(rx, jp), re.findall(rx, ko)
            if a != b:
                P['토큰'].append((n, pos, '%s 원문 %s ≠ 번역 %s' % (name, ''.join(a) or '-', ''.join(b) or '-'), jp, ko))
        if jp.count('￥') != ko.count('￥'):
            P['줄바꿈 수(참고)'].append((n, pos, '￥ 원문 %d · 번역 %d' % (jp.count('￥'), ko.count('￥')), jp, ko))
        # 남은 원문 글자
        left = re.findall(r'[ぁ-んァ-ヶ一-鿿々]', TAG.sub('', ko))
        if left: P['남은 가나·한자'].append((n, pos, ''.join(left), jp, ko))
        hz = re.findall(r'[（(][一-鿿々ぁ-んァ-ヶ]+[）)]', ko)
        if hz: P['한자 병기'].append((n, pos, ' '.join(hz), jp, ko))
        sp = re.findall(r'[。、，,．.？?！!…]+ +(?=\S)', ko)
        if sp: spacefix += len(sp)
        # 폭
        if kd == 'M':
            lim = max(MENU, cells(jp))
            if cells(ko) > lim: P['선택지 폭'].append((n, pos, '%d칸 > %d' % (cells(ko), lim), jp, ko))
            if '￥' in ko: P['선택지 폭'].append((n, pos, '선택지에 ￥', jp, ko))
        elif kd == 'F1':
            segs = ko.split('￥'); ls = [x for s in segs for x in wrap(s)]
            jl = sum(len(wrap(s)) for s in jp.split('￥'))
            if len(ls) > LINES:
                P['대사 줄 넘침'].append((n, pos, '%d줄(원문 %d줄) | %s' % (len(ls), jl, ' / '.join(ls)), jp, ko))
            for s in segs:
                for w_ in TAG.sub('', s).split(' '):
                    if len(w_) > W: P['긴 낱말'].append((n, pos, w_, jp, ko))
        else:
            segs = ko.split('￥'); ls = [x for s in segs for x in wrap(s)]
            jl = sum(len(wrap(s)) for s in jp.split('￥'))
            if len(ls) > max(jl, LINES):
                P['F0 줄(참고)'].append((n, pos, '%d줄(원문 %d줄)' % (len(ls), jl), jp, ko))
        for c in TAG.sub('', ko):
            if '가' <= c <= '힣': hangul[c] += 1
            elif c not in '￥ ': other[c] += 1
    # 같은 원문 다른 번역(번호 다른 줄 — 원본은 같은 원문 합침이므로 0 이어야)
    byjp = collections.defaultdict(set)
    for n, pos, jp, ko in rows: byjp[jp].add(ko)
    for jp, ks in byjp.items():
        if len(ks) > 1: P['같은 원문 다른 번역'].append(('', '', ' ‖ '.join(ks), jp, ''))

    # 이름: 원문 가타카나 낱말(3자+, 2줄+) 음역 ↔ 번역 변형
    names = collections.defaultdict(list)
    for n, pos, jp, ko in rows:
        for w_ in set(re.findall(r'[ァ-ヶー]{3,}', jp)): names[w_].append((n, ko))
    import difflib
    nm = []
    for w_, lst in names.items():
        if len(lst) < 2: continue
        exp = translit(w_)
        if len(exp) < 2: continue
        var = collections.Counter(); miss = []
        for n, ko in lst:
            best = None
            for x in re.findall(r'[가-힣]+', ko):
                for L in range(max(1, len(exp) - 1), len(exp) + 2):
                    y = x[:L]; r = difflib.SequenceMatcher(None, y, exp).ratio()
                    if best is None or r > best[0]: best = (r, y)
            if best and best[0] >= 0.5: var[best[1]] += 1
            else: miss.append(n)
        if var and (len(var) > 1 or var.most_common(1)[0][0] != exp):
            nm.append((w_, exp, len(lst), var.most_common(6), miss[:6]))
    nm.sort(key=lambda x: -x[2])

    # 말투(보고만): 화자 이름은 원문에 없음 → 문장 끝 존댓말/반말 비율만 큰 틀로
    for k_, v in P.items():
        with open(os.path.join(REV, 'qa_%s.tsv' % re.sub(r'[ ·()（）]', '_', k_)), 'w', encoding='utf-8') as f:
            f.write('번호\t위치\t설명\tJP\tKO\n')
            for r in v: f.write('\t'.join(map(str, r)) + '\n')
    with open(os.path.join(REV, 'qa_이름.tsv'), 'w', encoding='utf-8') as f:
        f.write('원문\t규칙 음역\t줄\t번역 변형\t못 찾은 번호\n')
        for r in nm: f.write('\t'.join(map(str, r)) + '\n')
    with open(os.path.join(REV, 'qa_글자.tsv'), 'w', encoding='utf-8') as f:
        f.write('글자\t횟수\n')
        for c, v in hangul.most_common(): f.write('%s\t%d\n' % (c, v))
        f.write('\n#기타\n')
        for c, v in other.most_common(): f.write('%s\t%d\t%s\n' % (c, v, unicodedata.name(c, '?')))
    print('— 요약 —')
    for k_, v in P.items(): print('%s: %d' % (k_, len(v)))
    print('이름 변형·규칙 다름: %d' % len(nm))
    print('부호 뒤 공백(빌더가 지움): %d곳' % spacefix)
    print('한글 음절 %d종 · 기타 글자 %d종(반각 %d종)' % (len(hangul), len(other), sum(1 for c in other if ord(c) < 0x100)))
    for r in nm[:40]: print('  이름', r[0], '→', r[1], r[2], r[3])


if __name__ == '__main__':
    main()
