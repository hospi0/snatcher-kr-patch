# -*- coding: utf-8 -*-
r"""PoC (2026-12-06) — 받은 스샷 화면만 한글로: 대사 「ＪＵＮＫＥＲ本部です。何のご用でしょうか？」 + 선택지 中に入る/見る/調べる
  글꼴: DATA 항목 0 을 풀어 «안 쓰는(0~1회) 한자 칸» 17개에 갈무리11(BDF) 한글을 원본 잉크 자리(1~11행·1~11열)에 덮고 다시 압축
  대사: 항목 22 제자리 같은 바이트 길이(코드 수 그대로)
  디스크: 원본 트랙 1 사본(D: 읽기 전용) → DATA.BIN·MAIN_L.BIN 바뀐 섹터만 쓰기 + MODE1 EDC/ECC 재계산 → 되읽어 검산
  python tools/poc.py            → 검사만
  python tools/poc.py --write [--install]   ⛔하스피 허락 받고
"""
import hashlib, json, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import lz, bdf
from cdrom_ecc import recalc_sector

SRC = r'D:\hospi\My Documents\한글패치\SS\ss\Snatcher (Japan)'
T1 = 'Snatcher (Japan) (Track 1).bin'
T1_MD5 = 'fd6c0438987fcbc8f520efeed54b37a5'
F_DIR = r'F:\hospi\roms\ss roms\Snatcher (Japan)'
OUT = os.path.join(ROOT, 'work', 'build')
LBA_DATA, LBA_MAIN = 96, 5451
MAIN_BASE, CODE_TAB, TOC = 0x060B0000, 0x060F6C70, 0x362F4
FONT_SLOT_BYTES = 18 * 2048            # 항목 0 자리(섹터 0~17)
N = 1880
# 12-07 음성 자막(--vsub): MAIN_L 이 127섹터를 넘으므로 트랙 1 끝(SDAIF_H0 뒤)으로 옮기고 트랙 1 을 늘림.
#  트랙 2·3 은 따로 된 bin(내용 그대로) → 디렉터리의 트랙 2 파일 LBA 와 볼륨 크기만 +GROW. 고정 자리(빌드마다 같은 LBA).
T1_SECS, GROW = 203720, 100
LBA_MAIN_NEW, MAIN_SLOT = 203645, 160
TRACK2_FILES = ('ACT1.CAT', 'ACT2.CAT', 'ACT3.CAT', 'WARNING.DA')
# 12-09 ACT 대사 음성 자막 자료 ZVSUB.BIN(vsub lab['act']) — 옛 MAIN_L 자리 뒤쪽 고정 칸(LBA 5522~5577, 56섹터).
#  루트 디렉터리 마지막에 기록 하나 덧붙임(이름 정렬상 맨 끝 → 기존 파일 번호 그대로). DATA.BIN 은 LBA 5522 앞까지만 늘림.
ZV_NAME, ZV_LBA, ZV_SLOT = 'ZVSUB.BIN', 5522, 56

# (항목 22 안 오프셋, 원문, 번역) — 코드 수 같게
EDITS = [
    (0x2A34, 'ＪＵＮＫＥＲ本部です。￥何のご用でしょうか？', 'ＪＵＮＫＥＲ본부입니다．￥무슨　용건이세요？'),
    (0x2A61, '中に入る', '들어간다'),
    (0x2B43, '見る', '본다'),
    (0x2C8D, '調べる', '살핀다'),
]
# 화자 이름표: MAIN_L.BIN SJIS 「＠색이름＠」 — 글자 코드 = 0x7FC0 − (SJIS − 0x8140) 계산식(12-06 ハリー·受付嬢·Ｊ·。 검산)
#  → 한글은 칸의 코드에서 거꾸로 SJIS = 0x10100 − 코드 바이트를 씀
NAME_EDITS = [
    (0x1181C, '受付嬢', '접수원'),   # 12-06 하스피 요청
]


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 22), b''):
            h.update(c)
    return h.hexdigest()


def code_table(main):
    return {c: struct.unpack_from('>H', main, CODE_TAB - c * 2 - MAIN_BASE)[0] for c in range(0x6510, 0x8000)}


def glyph_bits(ch, g, meta):
    px = bdf.render(g[ord(ch)], meta['ascent'], cell=16, shift_x=1, shift_y=-2)
    rows = [[px[y][x] for x in range(16)] for y in range(14)]
    for y in range(16):
        for x in range(16):
            if px[y][x] and not (1 <= y <= 11 and 1 <= x <= 11):
                sys.exit('⛔ %s 잉크가 원본 상자(1~11) 밖: (%d,%d)' % (ch, x, y))
    return rows


def put_glyph(font, k, rows):
    t, bit = divmod(k, 4)
    for y in range(14):
        for x in range(16):
            o = t * 0x70 + y * 8 + x // 2
            sh = (4 if x % 2 == 0 else 0) + bit
            font[o] = (font[o] & ~(1 << sh) & 0xFF) | (rows[y][x] << sh)


def build_entries(main, data):
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(ROOT, 'work', 'charmap.tsv'), encoding='utf-8')][1:]
    tab = code_table(main)
    # 칸 → 코드: 원본 대사에서 가장 많이 쓰인 코드 우선(공백 칸 0 은 코드 5천여 개가 가리킴 — 아무거나 쓰면 명령일 수 있음)
    import collections
    seen = collections.Counter()
    for e in range(21, 59):
        b = lz.entry(e, data, main); i = 0
        while i < len(b) - 1:
            if 0x60 <= b[i] <= 0x7F:
                v = (b[i] << 8) | b[i + 1]
                if v in tab: seen[v] += 1
                i += 2
            else:
                i += 1
    k2c = {}
    for c, k in sorted(tab.items(), key=lambda x: (-seen[x[0]], x[0])):
        k2c.setdefault(k, c)
    ch2k = {}
    for k in range(N):
        ch2k.setdefault(rows[k][1], k)
    slots = json.load(open(os.path.join(ROOT, 'work', 'survey', 'poc_slots.json')))
    g, meta = bdf.load(r'C:\claude\utils\font\Galmuri-v2.40.3\Galmuri11.bdf')
    font = bytearray(lz.decompress(lz.entry(0, data, main)))
    hangul = []
    for _, _, ko in EDITS + NAME_EDITS:
        for ch in ko:
            if '가' <= ch <= '힣' and ch not in hangul:
                hangul.append(ch)
    if len(hangul) > len(slots):
        sys.exit('⛔ 한글 %d > 칸 %d' % (len(hangul), len(slots)))
    kmap = {}
    for ch, k in zip(hangul, slots):
        put_glyph(font, k, glyph_bits(ch, g, meta)); kmap[ch] = k
        if k not in k2c:
            sys.exit('⛔ 칸 %d 에 코드 없음' % k)
    e22 = bytearray(lz.entry(22, data, main))
    for off, jp, ko in EDITS:
        assert len(jp) == len(ko), (jp, ko)
        # 원문 확인
        i = off; got = ''
        for _ in jp:
            v = struct.unpack_from('>H', e22, i)[0]
            got += '￥' if v == 0x7F71 else rows[tab[v]][1]; i += 2
        if got != jp:
            sys.exit('⛔ 원문 불일치 %X: %s' % (off, got))
        nb = b''
        for ch in ko:
            if ch == '￥':
                c = 0x7F71
            elif ch in kmap:
                c = k2c[kmap[ch]]
            elif ch in ch2k and ch2k[ch] in k2c:
                c = k2c[ch2k[ch]]
            else:
                sys.exit('⛔ 글자 «%s» 인코딩 없음' % ch)
            nb += struct.pack('>H', c)
        e22[off:off + len(nb)] = nb
    names = []
    for off, jp, ko in NAME_EDITS:
        assert len(jp) == len(ko)
        if bytes(main[off:off + len(jp) * 2]) != jp.encode('cp932'):
            sys.exit('⛔ 이름 원문 불일치 %X' % off)
        nb = b''
        for ch in ko:
            c = k2c[kmap[ch]] if ch in kmap else k2c[ch2k[ch]]
            sj = 0x10100 - c
            assert 0x8140 <= sj <= 0x9FFC and sj & 0xFF not in (0x00,) and sj != 0x8197, (ch, hex(sj))
            nb += struct.pack('>H', sj)
        names.append((off, nb))
    comp = lz.compress(bytes(font))
    assert lz.decompress(comp) == bytes(font)
    if len(comp) > FONT_SLOT_BYTES:
        sys.exit('⛔ 글꼴 압축 %d > 자리 %d' % (len(comp), FONT_SLOT_BYTES))
    print('한글 %d자 → 칸 %s' % (len(hangul), ' '.join('%s=%d' % (c, kmap[c]) for c in hangul)))
    print('글꼴 압축 %d B (자리 %d) · 항목 22 고침 %d곳' % (len(comp), FONT_SLOT_BYTES, len(EDITS)))
    return comp, bytes(e22), bytes(font), names


def set_size(fh, name, size, lba=None, add=None):
    """루트 디렉터리에서 name 기록 크기(양 엔디안)·LBA 고침(add = LBA 더하기) + 섹터 EDC/ECC → 옛 LBA"""
    def rd(lba):
        fh.seek(lba * 2352); return bytearray(fh.read(2352))
    pvd = rd(16)[16:]
    rl = struct.unpack_from('<I', pvd, 156 + 2)[0]; rs = struct.unpack_from('<I', pvd, 156 + 10)[0]
    for k in range((rs + 2047) // 2048):
        sec = rd(rl + k); d = sec[16:16 + 2048]; i = 0
        while i < 2048 and d[i]:
            nm = bytes(d[i + 33:i + 33 + d[i + 32]]).split(b';')[0].decode('ascii', 'replace')
            if nm == name:
                old = struct.unpack_from('<I', sec, 16 + i + 2)[0]
                if size is not None:
                    struct.pack_into('<I', sec, 16 + i + 10, size); struct.pack_into('>I', sec, 16 + i + 14, size)
                new = lba if lba is not None else old + (add or 0)
                struct.pack_into('<I', sec, 16 + i + 2, new); struct.pack_into('>I', sec, 16 + i + 6, new)
                fh.seek((rl + k) * 2352); fh.write(recalc_sector(bytes(sec)))
                return old
            i += d[i]
    sys.exit('⛔ 디렉터리에 %s 없음' % name)


def add_record(fh, name, lba, size, like='MAIN_L.BIN'):
    """루트 디렉터리 끝에 name 기록 덧붙임(like 기록 틀 복사: 날짜·플래그·시스템 사용 영역) — 이미 있으면 LBA·크기만 고침"""
    def rd(l):
        fh.seek(l * 2352); return bytearray(fh.read(2352))
    pvd = rd(16)[16:]
    rl = struct.unpack_from('<I', pvd, 156 + 2)[0]; rs = struct.unpack_from('<I', pvd, 156 + 10)[0]
    tpl = None; last = None; names = []
    for k in range((rs + 2047) // 2048):
        d = rd(rl + k)[16:16 + 2048]; i = 0
        while i < 2048 and d[i]:
            nm = bytes(d[i + 33:i + 33 + d[i + 32]]).split(b';')[0].decode('ascii', 'replace')
            names.append(nm)
            if nm == like: tpl = bytes(d[i:i + d[i]])
            i += d[i]
        last = (k, i)
    if name in names:
        return set_size(fh, name, size, lba=lba)
    assert names[2:] == sorted(names[2:]) and name > names[-1], '이름 정렬 끝 아님'
    nl = tpl[32]; su = tpl[33 + nl + (1 - nl % 2):]
    nb = (name + ';1').encode('ascii')
    rec = bytearray(tpl[:33]) + nb + bytes(1 - len(nb) % 2) + su
    rec[0] = len(rec); rec[32] = len(nb)
    struct.pack_into('<I', rec, 2, lba); struct.pack_into('>I', rec, 6, lba)
    struct.pack_into('<I', rec, 10, size); struct.pack_into('>I', rec, 14, size)
    k, i = last
    assert i + len(rec) <= 2048, '루트 디렉터리 마지막 섹터 자리 없음'
    sec = rd(rl + k); sec[16 + i:16 + i + len(rec)] = rec
    fh.seek((rl + k) * 2352); fh.write(recalc_sector(bytes(sec)))
    return None


def bcd(n):
    return (n // 10) << 4 | n % 10


def grow_track(fh, n0, add):
    """트랙 1 끝(n0 섹터)에 MODE1 빈 섹터 add 개 덧붙임 + PVD 볼륨 크기 +add"""
    fh.seek(n0 * 2352)
    for lba in range(n0, n0 + add):
        a = lba + 150
        sec = bytearray(2352); sec[1:11] = bytes([0xFF]) * 10
        sec[12:16] = bytes([bcd(a // 4500), bcd(a // 75 % 60), bcd(a % 75), 1])
        fh.write(recalc_sector(bytes(sec)))
    fh.seek(16 * 2352); pvd = bytearray(fh.read(2352))
    assert pvd[17:22] == b'CD001' and pvd[16] == 1
    v = struct.unpack_from('<I', pvd, 16 + 80)[0]
    struct.pack_into('<I', pvd, 16 + 80, v + add); struct.pack_into('>I', pvd, 16 + 84, v + add)
    fh.seek(16 * 2352); fh.write(recalc_sector(bytes(pvd)))
    return v


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    main_l = bytearray(open(os.path.join(ROOT, 'work', 'iso', 'MAIN_L.BIN'), 'rb').read())
    data = bytearray(open(os.path.join(ROOT, 'work', 'iso', 'DATA.BIN'), 'rb').read())
    TEXT = '--text' in sys.argv                    # 12-08 정식 대사(번역 전체) — tools/tr_merge.py → tools/textbuild.py
    if TEXT:
        if '--vsub' not in sys.argv:
            sys.exit('⛔ --text 는 --vsub 와 함께(MAIN_L 옮긴 빈 섹터에 넘친 대사 항목을 둠)')
        import textbuild
        KB = '--kb' in sys.argv                    # 12-08 한글 자판(입력 퀴즈) — tools/kbhook.py·kbgfx.py·input_ko.py
        if not KB and textbuild.load_ko().get('27_0D58') == '혁명':
            sys.exit('⛔ 한글 정답이 병합돼 있음 — --kb 로 빌드하거나 KO_INPUT 없이 tr_merge 다시')
        if KB:
            import kbhook, gfxpatch
            k = textbuild.load_ko()
            if k.get('27_0D58') != '혁명' or k.get('50_1607') != '벤슨':
                sys.exit('⛔ --kb 는 한글 정답 병합 뒤에: KO_INPUT=1 python tools/tr_merge.py')
            textbuild.EXTRA_CHARS = kbhook.JAMO_CHARS
            if 310 not in gfxpatch.JP: gfxpatch.JP.append(310)      # 자판 그림(tools/kbgfx.py → work/gfx/jp/310_kr.bin)
        font, ents, main_l, kmap, reserved = textbuild.build(bytes(main_l), bytes(data))
        if KB:
            import vsub
            vsub.KB = kbhook.make_kb(textbuild.LAST)
        font = bytes(font); comp = lz.compress(font); e22 = None
    else:
        comp, e22, font, names = build_entries(bytes(main_l), bytes(data))
        for off, nb in names:
            main_l[off:off + len(nb)] = nb
    if '--vsub' in sys.argv:                       # 12-06 음성 자막 훅(프롤로그) — tools/vsub.py
        import vsub
        if TEXT:
            vsub.PRE = (kmap, reserved)
        font, subs, cellof, bl, lab, mm = vsub.build(bytes(main_l), bytes(data), base_font=font)
        font = bytes(font); comp = lz.compress(font)
        assert lz.decompress(comp) == font
        if len(comp) > FONT_SLOT_BYTES:
            sys.exit('⛔ 글꼴 압축 %d > 자리 %d' % (len(comp), FONT_SLOT_BYTES))
        main_l = bytearray(mm)
        print('자막 훅 블롭 %d B · MAIN_L %d B · 글꼴 압축 %d B' % (len(bl), len(main_l), len(comp)))
    new_data = bytearray(data)
    s0, n0 = struct.unpack_from('>HH', main_l, TOC)
    new_data[0:FONT_SLOT_BYTES] = comp + bytes(FONT_SLOT_BYTES - len(comp))
    struct.pack_into('>H', main_l, TOC + 2, len(comp) // 2)
    allowed = set(range(0, 18))
    if TEXT:
        # 대사 항목: 원래 섹터 안이면 제자리, 넘치면 DATA.BIN 끝(옛 MAIN_L 자리 127섹터)에 붙이고 목차 시작·크기 고침
        # 옮긴 항목은 빌드마다 같은 자리(고정 칸, 12-08 첫 정식 빌드 ae8f3978 기준) — 옛 스테이트가 빈칸 읽지 않게
        FIXED = {24: (5355, 19), 48: (5374, 6), 50: (5380, 8), 51: (5388, 13), 53: (5401, 9)}
        end = len(data) // 2048
        new_data += bytes((5410 - end) * 2048); end = 5410; moved = []
        for i, b in sorted(ents.items()):
            s, h = struct.unpack_from('>HH', main_l, TOC + i * 4)
            secs = (h * 2 + 2047) // 2048
            if i in FIXED:
                fs, fn = FIXED[i]
                if len(b) > fn * 2048: sys.exit('⛔ 항목 %d %d B > 고정 칸 %d 섹터' % (i, len(b), fn))
                new_data[fs * 2048:(fs + fn) * 2048] = b + bytes(fn * 2048 - len(b))
                struct.pack_into('>H', main_l, TOC + i * 4, fs)
                allowed |= set(range(fs, fs + fn)); moved.append('%d(%d→%d)' % (i, s, fs))
            elif len(b) <= secs * 2048:
                new_data[s * 2048:(s + secs) * 2048] = b + bytes(secs * 2048 - len(b))
                allowed |= set(range(s, s + secs))
            else:
                ns = (len(b) + 2047) // 2048
                new_data += b + bytes(ns * 2048 - len(b))
                struct.pack_into('>H', main_l, TOC + i * 4, end)
                allowed |= set(range(end, end + ns)); moved.append('%d(%d→%d)' % (i, s, end)); end += ns
            struct.pack_into('>H', main_l, TOC + i * 4 + 2, len(b) // 2)
        if LBA_DATA + len(new_data) // 2048 > ZV_LBA:
            sys.exit('⛔ DATA.BIN 끝 LBA %d > ZVSUB 고정 칸 %d' % (LBA_DATA + len(new_data) // 2048, ZV_LBA))
        print('대사 항목 %d개 · 옮김 %s · DATA.BIN %d → %d 섹터' % (len(ents), moved or '없음', len(data) // 2048, len(new_data) // 2048))
    else:
        s22, n22 = struct.unpack_from('>HH', main_l, TOC + 22 * 4)
        new_data[s22 * 2048:s22 * 2048 + n22 * 2] = e22
        allowed |= set(range(s22, s22 + (n22 * 2 + 2047) // 2048))
    import gfxpatch                                # 12-07 그림 한글화 항목(394·369·비디오폰·보고서·신문·포스터) — tools/gfxpatch.py
    gfx_allowed = gfxpatch.apply(new_data, main_l)
    # 바뀐 범위 검사: 글꼴·대사 항목·그림 항목 자리 밖 차이 0
    diff = [i for i in range(0, len(new_data), 2048) if data[i:i + 2048] != new_data[i:i + 2048]]
    allowed |= gfx_allowed
    bad = [i // 2048 for i in diff if i // 2048 not in allowed]
    if bad:
        sys.exit('⛔ 허용 밖 섹터 변경 %s' % bad)
    _om = open(os.path.join(ROOT, 'work', 'iso', 'MAIN_L.BIN'), 'rb').read()
    mdiff = [i for i in range(len(_om)) if main_l[i] != _om[i]] + (['+%d B 덧붙임' % (len(main_l) - len(_om))] if len(main_l) > len(_om) else [])
    print('DATA.BIN 바뀐 섹터 %d · MAIN_L.BIN 바뀐 바이트 %s' % (len(diff), ('%d곳' % len(mdiff)) if len(mdiff) > 40 else [hex(x) if isinstance(x, int) else x for x in mdiff]))
    vs = '--vsub' in sys.argv
    if len(main_l) > (MAIN_SLOT if vs else 127) * 2048:
        sys.exit('⛔ MAIN_L 섹터 넘침')
    assert LBA_MAIN_NEW + MAIN_SLOT <= T1_SECS + GROW
    if '--write' not in sys.argv:
        print('(검사만 — --write 없음)'); return
    src = os.path.join(SRC, T1)
    if md5(src) != T1_MD5:
        sys.exit('⛔ 원본 md5 불일치')
    os.makedirs(OUT, exist_ok=True)
    dst = os.path.join(OUT, T1)
    shutil.copyfile(src, dst)
    with open(dst, 'r+b') as fh:
        fh.seek(0, 2); assert fh.tell() == T1_SECS * 2352
        lba_main = LBA_MAIN
        if vs:
            vol = grow_track(fh, T1_SECS, GROW)
            lba_main = LBA_MAIN_NEW
            assert set_size(fh, 'MAIN_L.BIN', None, lba=LBA_MAIN_NEW) == LBA_MAIN
            olds = [set_size(fh, n, None, add=GROW) for n in TRACK2_FILES]
            print('트랙 1 %d → %d섹터 · MAIN_L LBA %d → %d · 트랙 2 파일 LBA %s +%d · 볼륨 %d → %d' % (
                T1_SECS, T1_SECS + GROW, LBA_MAIN, LBA_MAIN_NEW, olds, GROW, vol, vol + GROW))
        for lba0, old, new in ((LBA_DATA, data, new_data), (lba_main, None, main_l)):
            for si in range((len(new) + 2047) // 2048):
                chunk = bytes(new[si * 2048:(si + 1) * 2048])
                fh.seek((lba0 + si) * 2352); sec = bytearray(fh.read(2352))
                if sec[16:16 + len(chunk)] == chunk:
                    continue
                sec[16:16 + len(chunk)] = chunk
                fh.seek((lba0 + si) * 2352); fh.write(recalc_sector(bytes(sec)))
        set_size(fh, 'MAIN_L.BIN', len(main_l))
        if vs and lab.get('act'):
            act = bytes(lab['act'])
            if len(act) > ZV_SLOT * 2048: sys.exit('⛔ ZVSUB %d B > 고정 칸 %d 섹터' % (len(act), ZV_SLOT))
            act_p = act + bytes(ZV_SLOT * 2048 - len(act))
            for si in range(ZV_SLOT):
                fh.seek((ZV_LBA + si) * 2352); sec = bytearray(fh.read(2352))
                sec[16:16 + 2048] = act_p[si * 2048:(si + 1) * 2048]
                fh.seek((ZV_LBA + si) * 2352); fh.write(recalc_sector(bytes(sec)))
            add_record(fh, ZV_NAME, ZV_LBA, len(act))
            assert (vsub.ZV_FAD, vsub.ZV_SIZE) == (ZV_LBA + 150, ZV_SLOT * 2048), 'vsub 한 줄 표 ≠ ZVSUB 칸'
            print('ZVSUB.BIN %d B → LBA %d(칸 %d섹터)' % (len(act), ZV_LBA, ZV_SLOT))
        if len(new_data) != len(data):
            set_size(fh, 'DATA.BIN', len(new_data))
    # 되읽기 검산
    with open(dst, 'rb') as fh:
        def rd(lba, n):
            out = b''
            for i in range((n + 2047) // 2048):
                fh.seek((lba + i) * 2352 + 16); out += fh.read(2048)
            return out[:n]
        d2 = rd(LBA_DATA, len(new_data)); m2 = rd(lba_main, len(main_l))
        if vs:   # 디렉터리로 다시 찾기
            pvd = rd(16, 2048); rl = struct.unpack_from('<I', pvd, 158)[0]; rs = struct.unpack_from('<I', pvd, 166)[0]
            dd = rd(rl, rs); recs = {}; i = 0
            while i < len(dd):
                if dd[i] == 0:
                    i = (i // 2048 + 1) * 2048; continue
                nm = dd[i + 33:i + 33 + dd[i + 32]].split(b';')[0].decode('ascii', 'replace')
                recs[nm] = (struct.unpack_from('<I', dd, i + 2)[0], struct.unpack_from('>I', dd, i + 6)[0],
                            struct.unpack_from('<I', dd, i + 10)[0], struct.unpack_from('>I', dd, i + 14)[0])
                i += dd[i]
            assert recs['MAIN_L.BIN'] == (LBA_MAIN_NEW, LBA_MAIN_NEW, len(main_l), len(main_l))
            if lab.get('act'):
                assert recs[ZV_NAME] == (ZV_LBA, ZV_LBA, len(lab['act']), len(lab['act'])), recs.get(ZV_NAME)
                assert rd(ZV_LBA, len(lab['act'])) == bytes(lab['act']), 'ZVSUB 되읽기 불일치'
                assert list(recs)[-1] == ZV_NAME and len(recs) <= 255, len(recs)
            assert recs['ACT1.CAT'][:2] == (T1_SECS + GROW + 225,) * 2, recs['ACT1.CAT']
            assert struct.unpack_from('<I', pvd, 80)[0] == struct.unpack_from('>I', pvd, 84)[0] == 232218 + GROW
            fh.seek(0, 2); assert fh.tell() == (T1_SECS + GROW) * 2352
    assert d2 == bytes(new_data) and m2 == bytes(main_l)
    assert lz.decompress(lz.entry(0, d2, m2)) == font
    if TEXT:
        for i, b in ents.items():
            assert lz.entry(i, d2, m2) == b, '대사 항목 %d 되읽기 불일치' % i
    else:
        assert lz.entry(22, d2, m2) == e22
    gfxpatch.verify(d2, m2)
    m = md5(dst)
    print('✅ 빌드 %s md5 %s' % (dst, m))
    if '--install' in sys.argv:
        tgt = os.path.join(F_DIR, T1)
        if not os.path.exists(tgt):
            sys.exit('⛔ F: 설치 자리 없음 %s' % tgt)
        shutil.copyfile(dst, tgt)
        print('F: 설치', '✅' if md5(tgt) == m else '⛔ md5 불일치', tgt)


if __name__ == '__main__':
    main()
