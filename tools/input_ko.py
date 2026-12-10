# -*- coding: utf-8 -*-
r"""입력 퀴즈 한글 정답표 (2026-12-08 하스피 «192칸 안에서 적당히 힌트와 답을 고쳐»)
  입력 대조 = 선택지(M) 문자열의 글자마다 1바이트(원래 SJIS 아랫바이트−0x40, 0x060B9748) → 한글 자판(자모 조합)이 낼 수 있는
  음절 + 자모가 1바이트 공간 안에 들어가야 한다. 그래서 정답 음절 종류를 줄인다:
    · 25 인물 검색: 주요 인물은 성·이름 모두, 스태프(코나미 직원 농담)는 성으로 — 이름까지 든 항목은 음절이 이미 있으면 살리고 없으면 막음
    · 인물 검색은 2단계: 무리 목록(첫 글자가 든 항목, 0x060BA418 strchr 마지막 일치) → 무리마다 이름 목록(0x060BA2C8 strcmp)
      → 무리 키 = 살아 있는 이름의 한글 첫 음절 모음, 첫 음절이 두 무리에 걸치면 실제 이름 많은 쪽에 두고 다른 쪽 항목은 막음
    · 목록 첫 항목(ガイトウシヤナシ·ハズレ·X以外)은 «못 맞힘» 꼬리표 → ０(막음 = 자판으로 못 치는 숫자)
    · 27/28 나폴레옹 암호, 47 병원 이름, 50 벤슨은 손으로 정함(아래 HAND)
  python tools/input_ko.py → work/tr/input_ko.tsv (id · 원문 · 한글 · 까닭) + 음절 집계
"""
import collections, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
BLOCK = '０'   # 막음 표시 = 숫자 ０(대조 값 0x0F — 가나·한글 자판으로는 못 침. ＊ 는 값 0x56 이라 음절 칸과 겹칠 수 있어 바꿈)
# 첫 음절이 다른 무리 이름과 겹쳐 막히던 숨은 반응 → 겹치지 않는 낱말(12-08 «살릴건 살려줘»)
JOKE_KO = {'オヤジサン': '영감님', 'オメコ': '음부', 'オマンコ': '음부구멍', 'キヨウハカエツテ': '귀가하세요',
           'ソレハシヨウデス': '사양입니다', 'チンポコ': '잠지'}

HAND = {   # 원문 → 한글 (27·28 같음)
    'カクメイ': '혁명', 'シラナイ': '몰라', 'シラン': '모른다', 'ワカラン': '모른다', 'キネンビ': '기념일', 'ミンナデ': '다함께',
    'メイヨ': '명예', 'アメリカ': '미국', 'フランス': '프랑스', 'オワル': '끝난다', 'オワツタ': '끝났다', 'センソウ': '전쟁',
    'ゼキ': '기침', 'ソウ': '쑥갓', 'ネタロウ': '네타로', 'デンカ': '전하', 'テンカ': '천하',
    'クイーン': '퀸', 'クレーン': '크레인', 'オーエン': '오언', 'オーリン': '올린', 'オウリン': '오우린', 'オリーン': '올리인',
    'オリイン': BLOCK, 'オリーナ': '올리나', 'オリーノ': '올리노', 'オリーヌ': '오리느', 'オリン': '오린', 'キング': '킹', 'ルーク': '룩',
    'ナイト': '나이트',
    'ベンソン': '벤슨', 'ベンソ': '벤스', 'ベソン': '베슨', 'バンソン': '반슨', 'ビンソン': '빈슨', 'ブンソン': '분슨', 'ボンソン': '본슨',
    'ギブスン': '깁슨', 'ブンセン': '분센', 'ベンゼン': '벤젠', 'ベンンン': '벤손', 'ベンソソ': '벤손', 'ベンンソ': '벤스', 'ベツソン': '베슨',
}
# 25 인물 검색 — 번역자 한글에 이름 표기 결정 반영
FIX = [('질리안', '질리언'), ('제이미', '제미'), ('하지르', '해질'), ('가즈', '카즈'), ('기요하라', '키요하라'), ('고마쓰바라', '코마츠바라'),
       ('고지마', '코지마'), ('고이케', '코이케'), ('기무라', '키무라'), ('다카하시', '타카하시'), ('다카키', '타카키'), ('다카기', '타카기'),
       ('도야마', '토야마'), ('쓰나시마', '츠나시마'), ('하쓰미', '하츠미'), ('아쓰시', '아츠시'), ('겐스케', '켄스케'), ('다카오', '타카오'),
       ('다다아키', '타다아키'), ('게이조', '케이조'), ('마쓰카와', '마츠카와'), ('기다', '키다'), ('고야마', '코야마'), ('가네토', '카네토'),
       ('다카유키', '타카유키'), ('도미나가', '토미나가'), ('기쿠코', '키쿠코'), ('쓰나', '츠나'), ('깁손', '깁슨')]
JOKE = set('ア コ タ マ ガイトウシヤナシ アクトワンダカラ アキロピト イウエオ オヤジサン オメコ オマンコ オレノバグジヤナイ カキクケ キンタマ '
           'キヤンタマ カワリニオイシイエヲ キヨウハカエツテ コンジヨウムスメ コビトサン ガギグゲゴ ガビーン サシスセソ ソレハシヨウデス '
           'ザジズゼゾ タマキン タマタマ チツテト チンポコ チンチン チンコ チンポ ダヂヅデド ナニヌネノ ハヒフヘホ バビブベボ パピプペポ '
           'マミムメモ ラリルレロ ヤユヨワン'.split())
MAIN = ['アリス', 'ギブスン', 'ギブソン', 'イザベラ', 'イワン', 'カトリーヌ', 'ギリアン', 'シード', 'ジヤン', 'ジヤツク', 'ジエミー', 'ナポレオン', 'ハリー',
        'ベンソン', 'ミカ', 'メタル', 'リサ', 'ランダム', 'ハジル', 'フレデイ', 'ニールセン', 'ルイス', 'ギルモア', 'セルジオ', 'グレイザー', 'シユルツ',
        'デツカード', 'シヨウ', 'デビツド', 'ジヨンソン', 'ブライアン', 'オコナー', 'リトル', 'ガウデイ', 'ビツグ', 'カニンガム', 'スレイトン',
        'ロドリゲス', 'ベルベツト', 'ボナパルト', 'チン', 'シユウホウ', 'コナミ', 'ミスター', 'キヨクチヨウ']


def lists25():
    """항목 25 선택지 목록 구조(VM 문법) → [(목록 위치, 깊이, [문자열 id…])]"""
    import vm, vmtest, vmpool
    stack, depth, out = [], {}, {}
    om, oM = vm.Parser.mlist, vm.Parser.M
    def mlist(self, p):
        depth.setdefault(p, len(stack)); stack.append(p); out.setdefault(p, [])
        try: return om(self, p)
        finally: stack.pop()
    def M(self, p):
        b = self.c[p]
        if b < 0x80: out[stack[-1]].append((b << 8) | self.c[p + 1])
        return oM(self, p)
    vm.Parser.mlist, vm.Parser.M = mlist, M
    try:
        e, h0, h1 = vmtest.entry(25); pool = e[4 + h0:4 + h0 + h1]
        vm.Parser(e[4:4 + h0], vmtest.M).program()
    finally:
        vm.Parser.mlist, vm.Parser.M = om, oM
    return [(p, depth[p], ['25_%04X' % vmpool.ref_pos(pool, v) for v in out[p]]) for p in sorted(out) if out[p]]


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    import tr_merge as T
    kind, jptxt, got = T.load_rows()
    inp = set(open(os.path.join(ROOT, 'work', 'text', 'input_ids.txt'), encoding='utf-8').read().split())
    inp |= {i for i in jptxt if i.startswith('25_') and kind[i] == 'M' and re.fullmatch(r'[ァ-ヶー・　]+', jptxt[i])}
    hangul = lambda s: {c for c in s if '가' <= c <= '힣'}
    out = {}
    # ① 25 밖: 손으로 정한 퀴즈 · 기본 꼬리표(ハズレ·X以外 = 못 맞히는 자리) → ０ · 数 항목 원문
    for i in sorted(x for x in inp if not x.startswith('25_')):
        j = jptxt[i]
        if j.startswith('数'): out[i] = (j, j, '원문 그대로(숫자 입력)')
        elif j == 'ハズレ' or j.endswith('以外'): out[i] = (j, BLOCK, '기본 꼬리표(못 맞힘 자리)')
        elif j in HAND: out[i] = (j, HAND[j], '퀴즈 정답·오답(한글 자판)')
        else: sys.exit('⛔ 정답 미정 %s %s' % (i, j))
    # ② 25 인물 검색: 1단계 무리 목록(첫 글자 strchr, 마지막 일치) → 2단계 이름 목록(strcmp)
    L = lists25()
    grp = [x for x in L if x[1] == 1][0]                     # 무리 목록(깊이 1)
    subs = [x for x in L if x[1] == 2]                      # 무리마다 이름 목록(깊이 2, 무리 순서대로)
    assert len(subs) == len(grp[2]), (len(subs), len(grp[2]))
    def ko25(i):
        if jptxt[i] in JOKE_KO: return JOKE_KO[jptxt[i]]
        k = re.sub(r'\s', '', got[jptxt[i]][1])
        for a, b in FIX: k = k.replace(a, b)
        return k
    names = {}                                              # id → (무리 번호 또는 None, 한글)
    for g, (_, _, ids) in enumerate(subs):
        for n, i in enumerate(ids):
            if n == 0: out[i] = (jptxt[i], BLOCK, '해당자 없음 꼬리표(못 맞힘 자리)'); continue
            names[i] = (g, ko25(i))
    for _, d, ids in L:
        if d >= 3:
            for i in ids: names[i] = (None, ko25(i))       # 대답 뒤 다시 묻는 목록(무리 안 거침)
    # 첫 음절 겹침: 실제 이름이 많은 무리에 둠
    cnt = collections.Counter()
    for i, (g, k) in names.items():
        if g is not None: cnt[(k[0], g)] += 1 if jptxt[i] in JOKE else 100   # 실제 이름 우선, 장난 항목은 뒤

    home = {}
    for (f, g), c in sorted(cnt.items(), key=lambda x: -x[1]):
        home.setdefault(f, g)
    for i, (g, k) in names.items():
        j = jptxt[i]
        if g is not None and home[k[0]] != g:
            out[i] = (j, BLOCK, '첫 음절 «%s» 가 다른 무리(%s)에 있음' % (k[0], jptxt[grp[2][home[k[0]]]]))
        else:
            out[i] = (j, k, '숨은 반응' if j in JOKE else '인물 이름')
    # 예산: 넘치면 «새 음절 하나당 살리는 항목» 적은 것부터 막음(숨은 반응·성+이름 먼저)
    fixed = {(ch.encode('cp932')[-1] - 0x40) & 0xFF for v in out.values() if v[1] == v[0] or v[1] == BLOCK for ch in v[1]}
    # 12-08: 항목 변환(0x060B9794·0x060B9F98)을 훅 표로 바꿈 → 한글 음절 값 = 1~0xFE 중 원문 고정 값 빼고 자유
    room = len([b for b in range(1, 0xFF) if b not in fixed])
    while True:
        S = {c for v in out.values() for c in hangul(v[1])}
        if len(S) + 1 <= room: break
        use = collections.Counter(c for v in out.values() for c in hangul(v[1]))
        cand = [(sum(1 for c in hangul(v[1]) if use[c] == 1), v[2] != '인물 이름', i) for i, v in out.items()
                if i.startswith('25_') and v[1] != BLOCK and any(use[c] == 1 for c in hangul(v[1]))]
        cand.sort(key=lambda x: (not x[1], -x[0]))
        i = cand[0][2]; j, k, w = out[i]; out[i] = (j, BLOCK, w + ' 막음(음절 예산)')
    # 무리 문자열 = 살아 있는 이름의 첫 음절(13자 한도)
    for g, i in enumerate(grp[2]):
        fs = sorted({out[x][1][0] for x, (gg, k) in names.items() if gg == g and out[x][1] != BLOCK})
        assert len(fs) <= 13, (jptxt[i], fs)
        out[i] = (jptxt[i], ''.join(fs) or BLOCK, '무리 키(이름 첫 음절)')
    with open(os.path.join(ROOT, 'work', 'tr', 'input_ko.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('id\t원문\t한글\t까닭\n')
        for i in sorted(out): f.write('%s\t%s\t%s\t%s\n' % ((i,) + out[i]))
    S = sorted({c for v in out.values() for c in hangul(v[1])})
    assert len(S) + 1 <= room
    print('대조 값 %d 중 음절 %d + 미정 1 → 남음 %d' % (room, len(S), room - len(S) - 1))
    print('정답표 %d줄 · 막음 %d' % (len(out), sum(v[1] == BLOCK for v in out.values())))
    for i, v in sorted(out.items()):
        if v[1] == BLOCK and '꼬리표' not in v[2]: print('  막음', i, v[0], v[2])
    for g, i in enumerate(grp[2]): print('  무리', out[i][0], '→', out[i][1])


if __name__ == '__main__':
    main()
