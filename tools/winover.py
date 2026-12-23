# -*- coding: utf-8 -*-
r"""대사 창 버퍼 넘침 검사 (2026-12-23 제보: 가우디 역사 자료를 본 뒤 끄기가 안 됨)
  0x060B45C4: 칸 = 0x060F24B0+0x3FA + 줄×0x50 + 열×4. 20번째 글자를 찍으면 바로 줄+1(한계 검사 없음), ￥ 는 줄+1 이 정확히 4 일 때만 밀어 올림(0x060B4730).
  → 가운데 줄이 20칸이면 줄이 하나 더 생기고, 줄 4 이상에 찍히면 +0x53A~ = 0x554·0x556·0x56A(창 번호)·0x58C(글 포인터) 를 덮음.
  python tools/winover.py [ko.tsv]   원문·번역 모두 셈"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def over(s, W=20):
    """→ (버퍼 밖에 찍힌 [(줄, 열, 글자)], 빈 줄로 새는 «20칸+￥» 수)"""
    s = re.sub('＠.', '', s); r = c = 0; out = []; blank = 0; full = False
    for ch in s:
        if ch == '￥':
            blank += full; r += 1; c = 0; full = False
            if r == 4: r = 3
            continue
        if r > 3: out.append((r, c, ch))
        c += 1; full = False
        if c == W: r += 1; c = 0; full = True
    return out, blank


def load(p, col):
    d = {}
    for l in open(p, encoding='utf-8').read().splitlines()[1:]:
        f = l.split('\t'); d[f[0]] = f[col]
    return d


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    jp = load(os.path.join(ROOT, 'work/text/jp.tsv'), 3); kind = load(os.path.join(ROOT, 'work/text/jp.tsv'), 2)
    ko = load(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'work/tr/ko.tsv'), 1)
    import win7
    wd = {i: 14 if 7 in w else 20 for i, w in win7.windows().items()}
    for name, d in (('원문', jp), ('번역', ko)):
        o = [i for i in wd if over(d[i], wd[i])[0]]; b = [i for i in wd if over(d[i], wd[i])[1]]
        print(name, '버퍼 밖', len(o), '· 가운데 20칸 줄', len(b))
        for i in o: print('  ', i, kind[i], len(over(d[i], wd[i])[0]), '칸', d[i])
        if name == '번역':
            for i in b:
                if i not in o: print('   (빈 줄만)', i, kind[i], d[i])
