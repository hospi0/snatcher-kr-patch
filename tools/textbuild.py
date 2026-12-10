# -*- coding: utf-8 -*-
r"""정식 대사 빌더 (2026-12-08 하스피 «병합 빌드 설치 ㄱ») — work/tr/ko.tsv(tools/tr_merge.py) → 글꼴·대사 항목 21~59·화자 이름표
  글꼴(DATA 항목 0, 1,880칸): 새 글자(한글·글꼴에 없는 부호)는 «남은 텍스트가 안 쓰는 한자 칸»에 갈무리11 로 그림.
    지키는 칸 = 가나·영숫자·부호 전부(가나 자판 입력·번호 입력이 그 칸을 찍음) + 최종 텍스트(원문 그대로 둔 입력 대조·빈 번역 포함)가 쓰는 한자.
    칸 → 코드: 코드표(MAIN_L 0x060F6C70)에서 그 칸을 가리키는 코드(원문 대사에 쓰인 코드 우선).
  대사: rebuild.build_entry(같은 문자열 합침) — 원래 섹터 수 안이어야 함.
  화자 이름표(MAIN_L 0x117F4~0x11CB8, 포인터 표 0x11F18): SJIS = 0x10100 − 코드(12-06 계산식) → 다시 빽빽이 쌓고 포인터 고침.
  python tools/textbuild.py   → 검사만(칸 수·항목 크기·이름표)
"""
import collections, os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import lz, bdf, rebuild, vmtest, vmpool

MAIN_BASE, CODE_TAB, TOC = 0x060B0000, 0x060F6C70, 0x362F4
N = 1880
NAME_LO, NAME_HI, NAME_PTR = 0x117F4, 0x11CB8, 0x11F18
SPACE_ALIAS = {' ': '　'}
EXTRA_CHARS = ''        # 대사에 없어도 글꼴 칸을 줄 글자(12-08 한글 자판 낱자모 — poc.py --kb)
LAST = {}               # 마지막 build 의 code(글자→코드)·kmap·tab(코드→칸)·enc — tools/kbhook.py 가 씀
NAMES = {
    'メタルギア': '메탈 기어', 'ハリー': '해리', '受付嬢': '접수원', 'ギリアン': '질리언', 'ミカ': '미카', '局長': '국장',
    'ガウディ': '가우디', 'ナポレオン': '나폴레옹', 'ジェミー': '제미', '店員': '점원', 'カトリーヌ': '카트린', '男': '남자',
    '女': '여자', '通行人': '행인', 'アナウンス': '안내 방송', '呼び込み': '호객꾼', 'マスター': '마스터', 'パワプロ君': '파워프로 군',
    'ゴエモン': '고에몬', 'パステル': '파스텔', 'ライト': '라이트', 'ドラキュラ': '드라큘라', 'シモン': '시몬',
    'デザインマン': '디자인맨', 'イザベラ': '이자벨라', 'フリーマン': '프리맨', 'イワン': '이반', 'リサ': '리사', 'リエ': '리에',
    'ヒマゴギャル': '히마고 갸루', 'フクイ２世': '후쿠이 ２세', '声': '목소리', '相沢': '아이자와', '朝多': '아사다',
    '留守電': '자동 응답', '水谷': '미즈타니', '清原': '키요하라', '岐田寸': '기다', '野口': '노구치', '安達': '아다치',
    '吉冨': '요시토미', '物体': '물체', '高行': '타카유키', '浅見': '아사미', '直哉': '나오야', '由美子': '유미코',
    '小松原': '코마츠바라', '小松原弟': '코마츠바라 동생', '松川': '마츠카와', 'タッチャン': '탓짱', 'コナミ': '코나미',
    '虹野': '니지노', '藤崎': '후지사키', '如月': '키사라기', '紐緒': '히모오', '片桐': '카타기리', '古式': '코시키',
    '清川': '키요카와', '鏡': '카가미', '朝日奈': '아사히나', '美樹原': '미키하라', '早乙女': '사오토메', '伊集院': '이주인',
    'スキオス': '스키오스', '綱島': '츠나시마', '高木': '타카키', '山岸': '야마기시', '小池': '코이케', '木村': '키무라',
    '平田': '히라타', '荘司': '쇼지', '中村': '나카무라', 'オウム': '앵무새', '客': '손님', 'ペトロビッチ': '페트로비치',
    'ランダム': '랜덤', 'ドライバー': '운전사',
}


def code_table(main):
    return {c: struct.unpack_from('>H', main, CODE_TAB - c * 2 - MAIN_BASE)[0] for c in range(0x6510, 0x8000)}


def sjis_ok(c):
    sj = 0x10100 - c
    return 0x8140 <= sj <= 0x9FFC and (0x40 <= sj & 0xFF <= 0x7E or 0x80 <= sj & 0xFF <= 0xFC) and sj != 0x8197


def load_ko():
    ko = {}
    for l in open(os.path.join(ROOT, 'work', 'tr', 'ko.tsv'), encoding='utf-8').read().splitlines()[1:]:
        i, t = l.split('\t', 1); ko[i] = t
    return ko


def name_rows(main):
    out = []; p = NAME_PTR
    while True:
        v = struct.unpack_from('>I', main, p)[0]
        if not (MAIN_BASE + 0x117EC <= v < MAIN_BASE + NAME_HI): break
        o = v - MAIN_BASE; e = main.index(b'\0', o)
        out.append((p, o, main[o:e].decode('cp932'))); p += 4
    return out


def name_ko(s):
    if s == '----': return s
    m = re.fullmatch(r'(＠.)(.+?)(＠白)?', s)
    pre, body, post = m.group(1), m.group(2), m.group(3) or ''
    if body not in NAMES: sys.exit('⛔ 이름표 번역 없음 «%s»' % body)
    return pre + NAMES[body] + post


def build(main, data, font=None, glyph=None):
    """→ (font bytearray, {항목: 새 바이트}, 새 main bytearray, kmap{글자: 칸}, 쓴 칸 set)"""
    import poc
    main = bytearray(main)
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(ROOT, 'work', 'charmap.tsv'), encoding='utf-8')][1:]
    slotch = {k: rows[k][1] for k in range(N)}
    tab = code_table(main)
    enc, cm = rebuild.encoder()                         # 글자 → 원문 대사에서 가장 많이 쓴 코드
    seen = collections.Counter()
    for v in enc.values(): seen[v] += 1
    ko = load_ko()
    names = [(p, o, s, name_ko(s)) for p, o, s in name_rows(main)]
    text_chars = collections.Counter(''.join(ko.values()))
    name_chars = set(''.join(n for *_, n in names)) - set('＠青水紫緑黄白赤２　 -')
    # 지킬 칸
    keep = set()
    for k, c in slotch.items():
        if not ('\u4e00' <= c <= '\u9fff'): keep.add(k)
    for c in text_chars:
        if c in enc: keep.add(tab[enc[c]])
    for t in '青水紫緑黄白赤':                          # 이름표 색 태그 한자
        keep |= {k for k, c in slotch.items() if c == t}
    need = []
    for c in list(text_chars) + sorted(name_chars) + list(EXTRA_CHARS):
        c = SPACE_ALIAS.get(c, c)
        if c in enc or c in need or c == '￥': continue
        need.append(c)
    # 칸 → 코드 후보
    k2codes = collections.defaultdict(list)
    for c, k in tab.items(): k2codes[k].append(c)
    free = [k for k in range(N) if k not in keep and '\u4e00' <= slotch[k] <= '\u9fff' and k2codes[k]]
    namefree = [k for k in free if any(sjis_ok(c) for c in k2codes[k])]
    if len(need) > len(free): sys.exit('⛔ 새 글자 %d > 빈 한자 칸 %d' % (len(need), len(free)))
    kmap = {}; used = set(); pick = {}
    for c in sorted(need, key=lambda c: c not in name_chars):      # 이름표 글자 먼저(SJIS 되는 코드가 있는 칸)
        pool = namefree if c in name_chars else free
        k = next(k for k in pool if k not in used)
        used.add(k); kmap[c] = k
        cs = sorted(k2codes[k], key=lambda x: (not (c in name_chars and sjis_ok(x)), -seen[x], x))
        pick[c] = cs[0]
        if c in name_chars and not sjis_ok(pick[c]): sys.exit('⛔ 이름표 글자 «%s» SJIS 코드 없음' % c)
    # 글꼴 그리기
    if font is None:
        font = bytearray(lz.decompress(lz.entry(0, data, main)))
    g, meta = bdf.load(r'C:\claude\utils\font\Galmuri-v2.40.3\Galmuri11.bdf')
    for c, k in kmap.items():
        if ord(c) not in g: sys.exit('⛔ 갈무리11 에 «%s» 없음' % c)
        poc.put_glyph(font, k, poc.glyph_bits(c, g, meta))
    code = dict(enc); code.update(pick)
    for a, b in SPACE_ALIAS.items(): code[a] = code[b]
    LAST.clear(); LAST.update(code=code, kmap=kmap, tab=tab, enc=enc)
    # 대사 항목
    R = rebuild.load_refs(); ents = {}; rep = []
    for i in range(rebuild.FIRST, rebuild.LAST + 1):
        e, h0, h1 = vmtest.entry(i); pool = e[4 + h0:4 + h0 + h1]
        starts = vmpool.pool_starts(pool)
        if not starts:
            continue
        nb = {}
        for s in starts:
            t = ko['%d_%04X' % (i, s)]
            try:
                nb[s] = b''.join(struct.pack('>H', code[c]) for c in t)
            except KeyError as ex:
                sys.exit('⛔ %d_%04X 글자 %s 코드 없음' % (i, s, ex))
        b, where = rebuild.build_entry(i, R, nb, dedup=True)
        # 검산: 참조마다 새 바이트
        bad, diff = rebuild.verify(i, R, b, lambda p, s: nb[s])
        if bad or diff: sys.exit('⛔ 항목 %d 재조립 검산 참조 %d·코드 %d' % (i, bad, diff))
        nh0, nh1 = struct.unpack_from('>HH', b, 0)                 # 12-10: 풀 뒤 u32 지역 변수 기준값 = 원본
        if b[4 + nh0 + nh1:8 + nh0 + nh1] != e[4 + h0 + h1:8 + h0 + h1]: sys.exit('⛔ 항목 %d 지역 변수 기준값 다름' % i)
        if len(b) - (4 + nh0 + nh1) < 4: sys.exit('⛔ 항목 %d 꼬리 4 B 미만' % i)
        old_pad = (-(4 + nh0 + nh1)) % 4 or 4                       # 옛 재조립기(정렬 채움으로 자름)였다면
        if old_pad < 4: LAST.setdefault('broken', []).append(i)
        s0, hh = struct.unpack_from('>HH', main, TOC + i * 4)
        secs = (hh * 2 + 2047) // 2048
        if len(b) > secs * 2048: print('  항목 %d %d B > 자리 %d B (원래 %d)' % (i, len(b), secs * 2048, len(e)))
        if len(b) & 1: b += b'\0'
        ents[i] = b; rep.append(len(b) - len(e))
    # 화자 이름표
    blob = bytearray(); newptr = {}
    for p, o, s, n in names:
        if n == '----':
            continue
        bb = b''
        for c in n.replace(' ', '　'):
            if c in '＠青水紫緑黄白赤２　' or c not in code:
                bb += c.encode('cp932')
            else:
                bb += struct.pack('>H', 0x10100 - code[c])
        newptr[p] = NAME_LO + len(blob)
        blob += bb + b'\0'
        blob += b'\0' * ((-len(blob)) % 2)            # 2바이트 정렬(4 면 자리 모자람)
    if NAME_LO + len(blob) > NAME_HI: sys.exit('⛔ 이름표 %d B > 자리 %d' % (len(blob), NAME_HI - NAME_LO))
    main[NAME_LO:NAME_HI] = bytes(blob) + bytes(NAME_HI - NAME_LO - len(blob))
    for p, o2 in newptr.items():
        struct.pack_into('>I', main, p, MAIN_BASE + o2)
    print('새 글자 %d(한글 %d) → 빈 한자 칸 %d 중 · 대사 항목 %d개(크기 변화 합 %+d B) · 이름표 %d개 %d/%d B' % (
        len(kmap), sum('가' <= c <= '힣' for c in kmap), len(free), len(ents), sum(rep), len(names), len(blob), NAME_HI - NAME_LO))
    return font, ents, main, kmap, used | keep


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    m = open(os.path.join(ROOT, 'work', 'iso', 'MAIN_L.BIN'), 'rb').read()
    d = open(os.path.join(ROOT, 'work', 'iso', 'DATA.BIN'), 'rb').read()
    build(m, d); print('옛 재조립기면 기준값 잘렸을 항목', LAST.get('broken'))
