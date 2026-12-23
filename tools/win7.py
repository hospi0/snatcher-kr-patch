# -*- coding: utf-8 -*-
r"""가우디 창(창 번호 7) 조판 — 한 줄 14칸 × 4줄 (2026-12-23)
  0x060B45C4: 창 7 은 14칸(다른 창 20칸)을 찍는 순간 저절로 다음 줄. 4줄을 넘으면 글자 칸 밖(+0x568 = 그림 동작 대기 수)을 덮어
  «사용 종료»의 대기(내장 2·3)가 끝나지 않음 → 화면이 멈춘 채 못 나감.
  ▸ 꽉 찬 14칸 줄 뒤에는 ￥ 를 넣지 않는다(저절로 넘어감, 넣으면 빈 줄).
  손 고침 = work/tr/win7.tsv (id \t KO \t 까닭) — 자동으로 4줄에 안 들어가는 글을 다듬은 것
  python tools/win7.py → ko.tsv 에 적용해 본 결과(넘침 목록)"""
import collections, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
W, ROWS = 14, 4
TAG = re.compile('＠.')


def windows():
    """id → 그 문자열이 찍히는 창 번호 집합 (F1 둘째 인자 앞의 즉값 A0 ww, F0 은 바로 앞 F1 의 창)"""
    import rebuild, vmtest, vmpool
    refs = collections.defaultdict(list)
    for l in open(os.path.join(ROOT, 'work', 'text', 'refs.tsv'), encoding='utf-8').read().splitlines()[1:]:
        i, p, v, k = l.split('\t'); refs[int(i)].append((int(p, 16), int(v, 16), k))
    win = collections.defaultdict(set)
    for i, R in refs.items():
        e, h0, h1 = vmtest.entry(i); c = e[4:4 + h0]; pool = e[4 + h0:4 + h0 + h1]; cur = None
        for p, v, k in sorted(R):
            s = '%d_%04X' % (i, vmpool.ref_pos(pool, v))
            if k == 'F1.1': cur = c[p - 1] if c[p - 2] == 0xA0 else None
            if k in ('F1.1', 'F0.0'): win[s].add(cur)
    return win


def n(s): return len(TAG.sub('', s))


def grid(s):
    """엔진처럼 찍기 → 줄 목록(태그 뺌, 5줄 이상이면 그대로 늘어남)"""
    rows = ['']
    for ch in TAG.sub('', s):
        if ch == '￥': rows.append(''); continue
        rows[-1] += ch
        if len(rows[-1]) == W: rows.append('')
    if len(rows) > 1 and rows[-1] == '' and not s.endswith('￥'): rows.pop()
    return rows


def segs(s, jp=None):
    """￥ 와 «줄 머리 ▽» 에서 나눔. jp: 그 ▽ 가 원문에서 줄 머리인지"""
    if jp is None: jp = s
    head = []; r = 0
    for ch in TAG.sub('', jp):                      # 원문 ▽ 마다 열
        if ch == '￥': r = 0; continue
        if ch == '▽': head.append(r == 0)
        r = (r + 1) % W
    out = ['']; k = 0; i = 0
    while i < len(s):
        ch = s[i]
        if ch == '＠': out[-1] += s[i:i + 2]; i += 2; continue
        if ch == '￥': out.append(''); i += 1; continue
        if ch == '▽':
            if (k >= len(head) or head[k]) and n(out[-1]): out.append('')
            k += 1
        out[-1] += ch; i += 1
    return out


def lead(s):
    """머리 (태그+공백) 과 나머지"""
    m = re.match(r'((?:＠.|　)*)(.*)$', s, re.S)
    return m.group(1), m.group(2)


def wrap(body, first, cont):
    """낱말 접기: 첫 줄 폭 first, 이어지는 줄 들여쓰기 cont"""
    rows = []; cur = ''; lim = first
    P = '，．？！）』」：・～％'
    toks = []                                       # (낱말, 앞에 공백)
    for m in re.finditer(r'( ?)(　*(?:＠.|[^ 　])+|　+)', body):
        w = m.group(2); sp = m.group(1); st = 0
        for q in range(1, len(w)):
            if w[q] == '（' and w[q - 1] not in '（『「《＠' and w[q - 2] != '＠' or w[q - 1] in P and w[q] not in P and w[q - 1:q + 1] != '：' and w[q] != '＠' and not (w[q - 1] in '）』」％' and '가' <= w[q] <= '힣') \
                    and not (w[q - 1] in '．：，' and '０' <= w[q] <= '９'):
                toks.append((w[st:q], sp)); sp = ''; st = q
        toks.append((w[st:], sp))
    for w, sp in toks:
        sep = sp if cur else ''
        if n(cur + sep + w) <= lim: cur += sep + w; continue
        if cur: rows.append(cur); lim = W - cont; w = w.lstrip('　')
        while n(w) > lim:                           # 14칸 넘는 낱말
            q = 0; c = 0
            while c < lim:
                if w[q] == '＠': q += 2; continue
                q += 1; c += 1
            rows.append(w[:q]); w = w[q:]; lim = W - cont
        cur = w
    if cur: rows.append(cur)
    return [rows[0]] + ['　' * cont + r for r in rows[1:]] if rows else ['']


def layout(jp, ko):
    if ko.count('￥') > jp.count('￥'):              # 번역자가 20칸 기준으로 넣은 줄바꿈 → 이어 붙임(칸 맞춤 줄·▽·색 태그 앞은 남김)
        ko = re.sub(r'(?<![▽　：])￥(?![　▽＠・『])', lambda m: '' if m.start() and ko[m.start() - 1] in '，．？！' else ' ', ko)
    js, ks = segs(jp), segs(ko, jp)
    rows = []
    for a, s in enumerate(ks):
        h, b = lead(s); ind = h.count('　'); tags = h.replace('　', '')
        j = js[a] if len(js) == len(ks) else ''
        jh, jb = lead(j); jin = jh.count('　')
        if n(b) + ind <= W and not (jin >= 3 and n(j) == W): rows.append(s); continue
        if jin >= 3 and n(j) == W and n(b) <= W: rows.append(tags + '　' * (W - n(b)) + b); continue   # 오른끝 맞춤
        if ind and n(b) <= W and '『' in b: rows.append(tags + '　' * ((W - n(b)) // 2) + b); continue   # 제목 가운데
        c = 0
        r = wrap(b, W - ind, c); r[0] = h + r[0]; rows += r
    out = ''
    for a, r in enumerate(rows):
        out += r
        if a < len(rows) - 1 and n(r) != W: out += '￥'
    return out, rows


def hand():
    p = os.path.join(ROOT, 'work', 'tr', 'win7.tsv'); d = {}
    if os.path.exists(p):
        for l in open(p, encoding='utf-8').read().splitlines()[1:]:
            i, k = l.split('\t')[:2]; d[i] = k
    return d


def apply(res, jptxt):
    """tr_merge 가 부름: res 안 창 7 글을 14칸으로. → (바뀐 수, 넘침 [(id, 줄들)])"""
    H = hand(); ch = 0; over = []
    for i, w in windows().items():
        if 7 not in w: continue
        assert w == {7}, ('창 7 과 다른 창을 같이 씀', i, w)
        src = H.get(i, res[i])
        t, rows = layout(jptxt[i], src)
        assert re.sub('[￥ 　]', '', t) == re.sub('[￥ 　]', '', src), (i, t, src)
        if len(grid(t)) > ROWS: over.append((i, jptxt[i], src, grid(t)))
        ch += t != res[i]; res[i] = t
    return ch, over


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    import winover
    jp = winover.load(os.path.join(ROOT, 'work/text/jp.tsv'), 3); ko = winover.load(os.path.join(ROOT, 'work/tr/ko.tsv'), 1)
    c, o = apply(ko, jp)
    print('바뀜', c, '넘침', len(o))
    if '-v' in sys.argv:
        for i, j, s, g in o: print(i, len(g), '|', j, '|', s, '|', '/'.join(g[ROWS:]))
    if '-a' in sys.argv:
        for i, w in windows().items():
            if 7 in w: print(i, '/'.join(grid(ko[i])), '  ||', '/'.join(grid(jp[i])))
