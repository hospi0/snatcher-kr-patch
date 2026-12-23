# -*- coding: utf-8 -*-
r"""번역 병합 (2026-12-08 하스피 «병합 빌드 설치 ㄱ») — my files/Download/snatcher_*.tsv → work/tr/ko.tsv (id \t KO)
  my files 는 읽기만. 기록: work/tr/merge_log.tsv (번호·id·무엇·전·후)
  순서(줄마다):
    ① 입력 대조 문자열(가나 자판 퀴즈·인물 검색·번호 입력 — work/text/input_ids.txt + 항목 25 선택지)은 원문 그대로(입력 퀴즈 결정 전)
    ② 손 고침 work/tr/manual.tsv(3줄·10칸 넘침 줄임) 이김
    ③ 빈 번역 → 원문 그대로(9줄, my files/snatcher_빈번역_9줄.tsv 받을 때까지)
    ④ 이름 표기(하스피 12-08: 1 제안대로 · 2 네오 고베·교토 그대로 · 3 ＪＵＮＫＥＲ 원문) — 원문에 그 말이 있는 줄만, 뒤 조사 받침 맞춤
    ⑤ 괄호 되돌리기(원문 「」『』 자리에 번역자가 '·"·『』 로 바꾼 것) ⑥ 한자 병기 «(漢字)» 지움
    ⑦ 반각 → 게임 전각(…→・・・, ...→・・・, ~→～) ⑧ 문장부호 뒤 공백 지움
    ⑨ 대사(F1): 번역자 ￥ 무시하고 띄어쓰기·부호 뒤에서 19칸으로 다시 접음(줄 끝 부호는 20번째 칸) / 선택지(M): ￥ 지움 / F0: ￥ 그대로
  python tools/tr_merge.py   → ko.tsv + 요약(남은 넘침·토큰 어긋남)
"""
import collections, glob, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
OUT = os.path.join(ROOT, 'work', 'tr')
W, LINES = 19, 3
HANG = '。、？！）」』・ー，．～'
TAG = re.compile(r'＠.')
_PSP = re.compile(r'([。、，．？！・…」』）～：；])([ 　]+)(?=(＠Ｃ|\S|$))')


class _PunctSp:
    """부호 뒤 공백 지우기 — 단 원문 채움 칸은 남김(메모리 feedback_punct_space_rule_spares_fill_fields):
    전각 공백 2칸 이상(대기·정렬) · ＠Ｃ 앞·줄 끝 전각(액션 장면 대기) · ▽ 데이터베이스 줄의 전각(칸 정렬)"""
    def sub(self, rep, s):
        db = '▽' in s
        def f(m):
            sp = m.group(2)
            if '　' in sp and (len(sp) >= 2 or m.group(3) in ('＠Ｃ', '') or db):
                return m.group(1) + sp.replace(' ', '')
            return m.group(1)
        return _PSP.sub(f, s)


PUNCT_SP = _PunctSp()

# 원문 낱말 → (새 표기, [옛 표기]) — 옛 표기는 «그 원문이 있는 줄»에서만
TERMS = [
    (('ギリアン',), '질리언', ['질리안', '길리안', '길리언']),
    (('ジェミー',), '제미', ['제이미']),
    (('ハジル',), '해질', ['하지르']),
    (('ニールセン',), '닐슨', ['닐센']),
    (('カノン',), '캐논', ['캐넌']),
    (('ゴエモン',), '고에몬', ['고에몽']),
    (('ジャンカーズ',), '정커스', ['정커즈']),
    (('メタルギア', 'メタル・ギア'), '메탈 기어', ['메탈기어']),
    (('スノースギ', 'スノー・スギ'), '스노 스기', ['스노스기']),
    (('キョウト', '京都'), '교토', ['교도']),
    (('ＪＵＮＫＥＲ',), 'ＪＵＮＫＥＲ', ['정커(?!스|즈)', 'JUNKER', 'Junker']),
    # 12-08 재점검 «제안대로»: 일본 인명 거센소리(か행 ㅋ·た행 ㅌ·つ 츠) + 표기 하나씩 어긋난 것
    (('清原',), '키요하라', ['기요하라']), (('高行',), '타카유키', ['다카유키']), (('小松原',), '코마츠바라', ['고마쓰바라']),
    (('松川',), '마츠카와', ['마쓰카와']), (('如月',), '키사라기', ['기사라기']), (('片桐',), '카타기리', ['가타기리']),
    (('古式',), '코시키', ['고시키']), (('清川',), '키요카와', ['기요카와']), (('鏡',), '카가미', ['가가미']),
    (('綱島',), '츠나시마', ['쓰나시마']), (('高木',), '타카키', ['다카기', '타카기']), (('小池',), '코이케', ['고이케']),
    (('木村',), '키무라', ['기무라']), (('朝多',), '아사다', ['아사타']), (('タッチャン',), '탓짱', ['탓챤']),
    (('一希', 'カズキ'), '카즈키', ['가즈키']), (('カズノリ',), '카즈노리', ['가즈노리']), (('一博',), '카즈히로', ['가즈히로']),
    (('小島',), '코지마', ['고지마']), (('高橋',), '타카하시', ['다카하시']), (('外山', 'トヤマ'), '토야마', ['도야마']),
    (('初見',), '하츠미', ['하쓰미']), (('敦',), '아츠시', ['아쓰시']), (('賢介',), '켄스케', ['겐스케']), (('隆郎',), '타카오', ['다카오']),
    (('忠亮',), '타다아키', ['다다아키']), (('圭三',), '케이조', ['게이조']), (('和久',), '카즈히사', ['가즈히사']),
    (('高塚台',), '타카츠카다이', ['다카쓰카다이']), (('津軽',), '츠가루', ['쓰가루']),
    (('イザベラ',), '이자벨라', ['이사벨라']), (('ホスピタル',), '호스피털', ['호스피탈']), (('受付嬢',), '접수원', ['접수 아가씨']),
]
PAIRS = [('이라고', '라고'), ('이라는', '라는'), ('이라면', '라면'), ('이라서', '라서'), ('이라', '라'), ('이란', '란'), ('이랑', '랑'),
         ('이에요', '예요'), ('이었', '였'), ('이야', '야'), ('이여', '여'), ('이다', '다'), ('이지', '지'), ('이나', '나'), ('이네', '네'),
         ('이군', '군'), ('이냐', '냐'), ('이니', '니'), ('이면', '면'), ('으로', '로'), ('은', '는'), ('을', '를'), ('과', '와'), ('이', '가'), ('아', '야')]


def jong(s):
    s = TAG.sub('', s).rstrip()
    if not s: return None
    o = ord(s[-1]) - 0xAC00
    return o % 28 if 0 <= o < 11172 else None


def fix_josa(word, post):
    j = jong(word)
    if j is None: return post
    m = re.match(r'[가-힣]+', post)
    if not m: return post
    run = m.group(0)
    cand = [(have, a, b) for a, b in PAIRS for have in (a, b) if run.startswith(have)]
    if not cand: return post
    have, a, b = max(cand, key=lambda t: len(t[0]))
    if len(have) == 1 and run not in (have, have + '도', have + '는', have + '의', have + '만'):
        return post
    want = ('로' if j in (0, 8) else '으로') if (a, b) == ('으로', '로') else (a if j else b)
    return want + post[len(have):]


def apply_terms(jp, ko):
    for srcs, new, olds in TERMS:
        if not any(s in jp for s in srcs): continue
        for old in olds:
            pos = 0
            while True:
                m = re.compile(old).search(ko, pos)
                if not m: break
                post = fix_josa(new, ko[m.end():])
                ko = ko[:m.start()] + new + post; pos = m.start() + len(new)
    return ko


QUOTES = "'\"‘’“”『』「」"


def restore_brackets(jp, ko):
    want = re.findall(r'[「」『』]', jp)
    have = [i for i, c in enumerate(ko) if c in QUOTES]
    if re.findall(r'[「」『』]', ko) == want or len(have) != len(want):
        return ko
    s = list(ko)
    for i, c in zip(have, want): s[i] = c
    return ''.join(s)


FW = {c: chr(ord(c) + 0xFEE0) for c in '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!?,.:;()%&+=*/#$@<>[]-'}
FW.update({'~': '～', '·': '・', '-': '－', '“': '「', '”': '」', '‘': '『', '’': '』', '―': 'ー', '〜': '～', '♥': '♪'})


def to_fw(ko):
    ko = ko.replace('...', '・・・').replace('…', '・・・').replace('‥', '・・')
    out = []
    for i, c in enumerate(ko):
        if c == '＠' and i + 1 < len(ko):           # 색 태그 머리 그대로
            out.append(c); continue
        if i and ko[i - 1] == '＠':
            out.append(c); continue
        if c in ("'", '"'): c = '「' if c == '"' else '\''
        out.append(FW.get(c, c))
    return ''.join(out)


def tokens(s):
    """접을 자리: 띄어쓰기 뒤(공백은 줄 끝에서 버림) · 부호 뒤. 색 태그는 다음 글자에 붙음"""
    toks = []; cur = ''
    i = 0
    while i < len(s):
        c = s[i]
        if c == '＠' and i + 1 < len(s):
            cur += s[i:i + 2]; i += 2; continue
        if c == ' ':
            toks.append((cur, True)); cur = ''; i += 1; continue
        cur += c
        if c in '。、，．？！・）」』～' and i + 1 < len(s) and s[i + 1] not in HANG + ' ' and s[i + 1] != '＠':
            toks.append((cur, False)); cur = ''
        i += 1
    toks.append((cur, False))
    return toks


def cells(s):
    return len(TAG.sub('', s))


def wrap(s, final=True):
    """19칸 접기. 20번째 칸 끝 부호는 «마지막 줄»에만(12-10: 가운데 줄 20칸이면 엔진이 저절로 넘기고 ￥ 가 또 넘겨 빈 줄 — 미카 22_0E17)
       final=False = 이 덩이 뒤에 줄이 더 있음 → 모든 줄 19칸"""
    toks = tokens(s); lines = []; cur = ''
    for j, (t, sp) in enumerate(toks):
        last = final and j == len(toks) - 1
        cand = cur + t
        lim = W + (1 if last and TAG.sub('', cand)[-1:] in HANG else 0)
        if cells(cand) <= lim:
            cur = cand + (' ' if sp else ''); continue
        if cur.strip(): lines.append(cur.rstrip(' '))
        cur = t
        while cells(cur) > W + (1 if last and TAG.sub('', cur)[-1:] in HANG else 0):
            # 한 낱말이 19칸 넘음 → 19칸에서 끊음(태그 안 쪼갬)
            k = 0; n = 0
            while k < len(cur) and n < W:
                if cur[k] == '＠': k += 2; continue
                k += 1; n += 1
            lines.append(cur[:k]); cur = cur[k:]
        cur += ' ' if sp else ''
    if cur.strip() or not lines: lines.append(cur.rstrip(' '))
    return lines


def load_rows():
    kind = {}; jptxt = {}
    for l in open(os.path.join(ROOT, 'work', 'text', 'jp.tsv'), encoding='utf-8').read().splitlines()[1:]:
        f = l.split('\t'); kind[f[0]] = f[2]; jptxt[f[0]] = f[3]
    got = {}
    for p in sorted(glob.glob(os.path.join(ROOT, 'my files', 'Download', 'snatcher_*.tsv'))):
        for l in open(p, encoding='utf-8-sig').read().splitlines()[1:]:
            if not l: continue
            n, pos, jp, ko = l.split('\t')
            got[jp] = (n, ko)
    return kind, jptxt, got


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    kind, jptxt, got = load_rows()
    inp = set(open(os.path.join(ROOT, 'work', 'text', 'input_ids.txt'), encoding='utf-8').read().split())
    inp |= {i for i in jptxt if i.startswith('25_') and kind[i] == 'M' and re.fullmatch(r'[ァ-ヶー・　]+', jptxt[i])}
    man = {}
    for l in open(os.path.join(OUT, 'manual.tsv'), encoding='utf-8').read().splitlines()[1:]:
        n, ko, _ = l.split('\t'); man[n] = ko
    kin = {}   # 한글 자판(입력 퀴즈) — KO_INPUT=1 일 때만: 정답표 work/tr/input_ko.tsv + 힌트 work/tr/input_hint.tsv
    if os.environ.get('KO_INPUT') == '1':
        for l in open(os.path.join(OUT, 'input_hint.tsv'), encoding='utf-8').read().splitlines():
            n, ko, _ = l.split('\t'); man[n] = ko
        for l in open(os.path.join(OUT, 'input_ko.tsv'), encoding='utf-8').read().splitlines()[1:]:
            i, j, k, _ = l.split('\t'); kin[i] = k
    fill = {}   # 하스피가 채운 빈 번역(my files, 읽기만)
    fp = os.path.join(ROOT, 'my files', 'snatcher_빈번역_9줄.tsv')
    if os.path.exists(fp):
        for l in open(fp, encoding='utf-8-sig').read().splitlines()[1:]:
            c = l.split('\t')
            if len(c) >= 3:
                fill[c[0].strip()] = (c[2], c[3] if len(c) >= 4 else '')
    log = []; res = {}; st = collections.Counter(); over = []; tokbad = []
    for i, jp in jptxt.items():
        n, ko0 = got[jp]; kd = kind[i].split(',')[0]
        def L(what, a, b):
            if a != b: log.append((n, i, what, a, b)); st[what] += 1
        if i in inp:
            k = kin.get(i, jp); L('입력 대조 = 원문' if k == jp else '입력 대조 = 한글 자판', ko0, k); res[i] = k; continue
        ko = ko0
        if n in fill and not ko.strip():
            fj, fk = fill[n]
            if not fk.strip() and fj.startswith(jp) and re.search('[가-힣]', fj[len(jp):]):
                fj, fk = jp, fj[len(jp):].strip()   # 번역을 JP 칸 원문 뒤에 붙여 쓴 줄
            assert fj == jp, f'빈 번역 원문 불일치 {n}'
            if fk.strip():
                L('빈 번역 채움', ko, fk); ko = fk
        if n in man:
            L('손 고침', ko, man[n]); ko = man[n]
        if not ko.strip():
            L('빈 번역 = 원문', ko, jp); res[i] = jp; continue
        k2 = apply_terms(jp, ko); L('이름 표기', ko, k2); ko = k2
        k2 = restore_brackets(jp, ko); L('괄호 되돌림', ko, k2); ko = k2
        k2 = re.sub(r'[（(][一-鿿々]+[）)]', '', ko); L('한자 병기 지움', ko, k2); ko = k2
        k2 = to_fw(ko); L('전각', ko, k2); ko = k2
        k2 = PUNCT_SP.sub(r'\1', ko)
        L('부호 뒤 공백', ko, k2); ko = k2
        if kd == 'F1' and not (n in man and '￥' in man[n]):
            segs = [x.strip(' ') for x in ko.split('￥')]
            if all(len(wrap(x, k == len(segs) - 1)) == 1 for k, x in enumerate(segs)) and len(segs) <= max(LINES, jp.count('￥') + 1):
                ls = segs                                   # 번역자 줄바꿈이 창에 맞으면 그대로
            elif '▽' in jp:
                ls = segs                                   # 데이터베이스 칸 표(▽ = 칸 구분) — 번역자 배치 그대로
            elif '￥　' in jp:
                ls = [y for k, x in enumerate(segs) for y in wrap(x, k == len(segs) - 1)]     # 들여쓰기 표는 줄마다 접기
            else:
                body = re.sub(r' *￥ *', ' ', ko).strip(' ')
                body = PUNCT_SP.sub(r'\1', body)            # ￥ 를 공백으로 이은 뒤 다시(・ ：포함)
                ls = wrap(body)
            k2 = '￥'.join(ls)
            jl = len(wrap(re.sub('￥', '', jp)))
            if len(ls) > max(LINES, jl): over.append((n, i, len(ls), ' / '.join(ls)))
            ko = k2
        elif kd == 'M':
            ko = ko.replace('￥', ' ').strip()
        for name, rx in (('＠', r'＠.'), ('▽', '▽'), ('「」『』', '[「」『』]')):
            if re.findall(rx, jp) != re.findall(rx, ko): tokbad.append((n, i, name, jp, ko))
        res[i] = ko
    # 12-23: 가우디 창(7)은 14칸 × 4줄 — 넘치면 대기 카운터를 덮어 «사용 종료»에서 멈춤 (tools/win7.py)
    import win7
    n7, o7 = win7.apply(res, jptxt)
    if o7: sys.exit('⛔ 가우디 창 4줄 넘침 %d: %s' % (len(o7), ' / '.join(x[0] for x in o7)))
    # 다른 창(20칸): 꽉 찬 20칸 줄은 엔진이 저절로 넘김 → 뒤 ￥ 를 빼야 빈 줄이 안 생김
    n20 = 0; w7 = {i for i, w in win7.windows().items() if 7 in w}
    for i in res:
        if i in w7 or kind[i] == 'M' or i in inp: continue
        ls = res[i].split('￥')
        if any(cells(x) == 20 for x in ls[:-1]):
            res[i] = ''.join(x + ('' if k == len(ls) - 1 or cells(x) == 20 else '￥') for k, x in enumerate(ls)); n20 += 1
    print('가우디 창 14칸 조판 %d · 20칸 줄 뒤 줄바꿈 뺌 %d' % (n7, n20))
    with open(os.path.join(OUT, 'ko.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('id\tKO\n')
        for i in jptxt: f.write('%s\t%s\n' % (i, res[i]))
    with open(os.path.join(OUT, 'merge_log.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('번호\tid\t무엇\t전\t후\n')
        for r in log: f.write('\t'.join(r) + '\n')
    with open(os.path.join(OUT, 'merge_left.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('번호\tid\t문제\tJP/줄\tKO\n')
        for r in over: f.write('%s\t%s\t%d줄\t%s\t\n' % r)
        for r in tokbad: f.write('\t'.join(r) + '\n')
    print('줄 %d · %s' % (len(res), ' · '.join('%s %d' % kv for kv in st.most_common())))
    print('남은 대사 넘침 %d · 토큰 어긋남 %d → work/tr/merge_left.tsv' % (len(over), len(tokbad)))


if __name__ == '__main__':
    main()
