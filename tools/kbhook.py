# -*- coding: utf-8 -*-
r"""한글 자판(자모 조합) 훅 — 입력 퀴즈 (2026-12-08 하스피 «ㄱㄱ»)
  조합 규칙·어셈블리(combine·syl) = 코드R tools/jamo.py · tools/name_hook.py 재사용(KS X 1001 2,350 음절, 코드 = EUC-KR, 자모 = 0xA9A1+k).

  ① 키 처리 훅 0x060B9CEC(가나 모드 «보통 키» 길, R3=0x1F·R8=키 값·R10=키 번호·R11=글자 수·R12=지금 칸+4·R13=버퍼 쓰는 자리·R14 틀)
     키 값(키 표 0x060E5294 첫 바이트) = 1+k(자모 k 0~39) · 0x41 ← 지우기 · 0x42 → 확정 · 0x43 빈 키 · 0 끝(원래대로).
     글자마다 V_CODES[p] = 조합 코드 → 버퍼 0x060EF6B4[p] = 대조 값(T_BYT) · 스프라이트 칸(@(20,R14) − 12×(R11−p)) +4 CMDCOLR 0x2A70+(g&3)×4, +6 CMDSRCA 0x1000+(g>>2)×14 (g = 글꼴 칸 T_GLY).
     끝나면 0x060B9D60(모드 분기 → 키 표 ≠0 → 다음 키) / 무시 0x060B9E7A.
  ② 항목 변환 0x060B978E(가나·strcmp/strchr 공통 0x060B9748) · 0x060B9F92(숫자 모드, 첫 글자 건너뜀):
     «SJIS 아랫바이트−0x40» → cvt(R1 = 글자 2바이트 주소): 정답 음절 SJIS 면 정한 값, 아니면 원래 식. 트램펄린 = 0x060B9CF8(죽은 자리).
  자료(LOW, r8 기준) = combine 표·변수 + T_GLY u16[2390] + T_BYT u8[2390] + T_SJ {u16 SJIS, u8 값, 0}… + V_CODES u16[16] · V_LEN · V_ON.
  python tools/kbhook.py test → 흉내기: 정답 전부 자모로 쳐서 버퍼 = 항목 변환 결과인지 + 지우기·확정·한도.
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import sh2asm
import kjamo as jamo            # 코드R tools/jamo.py 복사본(기준 조합기·표)
import kcomb as NH              # 코드R name_hook.py combine·syl 어셈블리 복사본

MAIN_BASE = 0x060B0000
KEYTAB = 0x060E5294
HOOK, TRAMP = 0x060B9CEC, 0x060B9CF8
SITE1, SITE2 = 0x060B978E, 0x060B9F92
RET_OK, RET_IGN = 0x060B9D60, 0x060B9E7A
BUF, FLG = 0x060EF6B4, 0x060EF6C4
J0 = jamo.JAMO0
NIDX = 2350 + 40
K_BS, K_OK, K_NONE = 0x41, 0x42, 0x43

# 자판 배치(그림 310 = tools/kbgfx.py LAYOUT 와 같아야 함)
import kbgfx

ASM = r'''
kb:
  mov r8,r9
  mov.l #%(D)d,r8
  mov #%(K_BS)d,r1
  cmp/eq r1,r9
  bt k_bs
  mov #%(K_OK)d,r1
  cmp/eq r1,r9
  bt k_commit
  mov r9,r0
  add #-1,r0
  mov #40,r1
  cmp/hs r1,r0
  bt k_ign
  mov.l #0xA9A1,r1
  add r0,r1
  mov r1,r9
  tst r11,r11
  bt k_app
  mov.l #%(V_ON)d,r0
  mov.b @(r0,r8),r1
  tst r1,r1
  bt k_app
  mov.l #%(V_LEN)d,r0
  mov.b @(r0,r8),r1
  extu.b r1,r1
  cmp/eq r11,r1
  bf k_app
  mov r11,r0
  add #-1,r0
  add r0,r0
  mov.l #%(V_CODES)d,r1
  add r8,r1
  mov.w @(r0,r1),r4
  extu.w r4,r4
  mov r9,r5
  bsr combine
  nop
  tst r0,r0
  bt k_app
  tst r1,r1
  bt k_p
  mov r14,r2
  add #31,r2
  mov.b @r2,r2
  extu.b r2,r2
  cmp/ge r2,r11
  bt k_app
k_p:
  mov.l r1,@-r15
  mov r0,r5
  mov r11,r4
  bsr setpos
  add #-1,r4
  mov.l @r15+,r5
  tst r5,r5
  bt k_done
  bsr append
  nop
  bra k_done
  nop
k_app:
  bsr append
  mov r9,r5
k_done:
  mov.l #%(V_ON)d,r0
  mov #1,r1
  mov.b r1,@(r0,r8)
k_len:
  mov.l #%(V_LEN)d,r0
  mov.b r11,@(r0,r8)
  mov.l #0x%(RET_OK)08x,r0
  jmp @r0
  nop
k_commit:
  mov.l #%(V_ON)d,r0
  mov #0,r1
  mov.b r1,@(r0,r8)
k_ign:
  mov.l #0x%(RET_IGN)08x,r0
  jmp @r0
  nop
k_bs:
  tst r11,r11
  bt k_ign
  mov.l #%(V_ON)d,r0
  mov.b @(r0,r8),r1
  tst r1,r1
  bt k_del
  mov.l #%(V_LEN)d,r0
  mov.b @(r0,r8),r1
  extu.b r1,r1
  cmp/eq r11,r1
  bf k_del
  mov r11,r0
  add #-1,r0
  add r0,r0
  mov.l #%(V_CODES)d,r1
  add r8,r1
  mov.w @(r0,r1),r4
  bsr uncomb
  extu.w r4,r4
  tst r0,r0
  bt k_del
  mov r0,r5
  mov r11,r4
  bsr setpos
  add #-1,r4
  bra k_len
  nop
k_del:
  mov r11,r4
  add #-1,r4
  mov #0,r1
  mov.l #0x%(BUF)08x,r2
  add r4,r2
  mov.b r1,@r2
  mov.l #0x%(FLG)08x,r2
  add r4,r2
  mov.b r1,@r2
  mov.w @r12,r1
  mov #15,r2
  and r2,r1
  mov.l #0x2A70,r2
  or r2,r1
  mov.w r1,@r12
  add #-12,r12
  mov.l @(20,r14),r0
  add #-12,r0
  mov.l r0,@(20,r14)
  add #-1,r11
  add #-1,r13
  mov.l #0x2A00,r1
  mov.w r1,@r12
  mov.l #0x1000,r1
  add #6,r0
  mov.w r1,@r0
  mov.l #%(V_ON)d,r0
  mov #0,r1
  mov.b r1,@(r0,r8)
  bra k_len
  nop
  .pool

append:
  sts.l pr,@-r15
  mov r14,r2
  add #31,r2
  mov.b @r2,r2
  extu.b r2,r2
  cmp/ge r2,r11
  bt ap_x
  bsr setpos
  mov r11,r4
  add #1,r11
  add #1,r13
  add #12,r12
  mov.l @(20,r14),r0
  add #12,r0
  mov.l r0,@(20,r14)
ap_x:
  lds.l @r15+,pr
  rts
  nop
  .pool

kidx:
  mov.l #0xA9A1,r1
  mov r4,r0
  sub r1,r0
  mov #40,r1
  cmp/hs r1,r0
  bt ki_ks
  mov.l #2350,r1
  rts
  add r1,r0
ki_ks:
  mov r4,r2
  shlr8 r2
  add #-128,r2
  add #-48,r2
  mov r2,r0
  shll r0
  mov r0,r1
  shll r0
  add r0,r1
  shll r0
  add r0,r1
  shll r0
  add r0,r1
  shll2 r0
  add r0,r1
  extu.b r4,r0
  add #-128,r0
  add #-33,r0
  rts
  add r1,r0

setpos:
  sts.l pr,@-r15
  mov r4,r0
  add r0,r0
  mov.l #%(V_CODES)d,r1
  add r8,r1
  mov.w r5,@(r0,r1)
  mov.l r4,@-r15
  bsr kidx
  mov r5,r4
  mov.l @r15+,r4
  mov r0,r6
  mov.l #%(T_BYT)d,r0
  add r8,r0
  mov.b @(r0,r6),r1
  mov.l #0x%(BUF)08x,r2
  add r4,r2
  mov.b r1,@r2
  mov #0,r1
  mov.l #0x%(FLG)08x,r2
  add r4,r2
  mov.b r1,@r2
  mov r6,r0
  add r0,r0
  mov.l #%(T_GLY)d,r1
  add r8,r1
  mov.w @(r0,r1),r2
  extu.w r2,r2
  mov.l @(20,r14),r3
  mov r11,r1
  sub r4,r1
  shll2 r1
  mov r1,r0
  add r1,r1
  add r0,r1
  sub r1,r3
  mov r2,r1
  mov #3,r0
  and r0,r1
  shll2 r1
  mov.l #0x2A70,r0
  add r0,r1
  mov r3,r7
  add #4,r7
  mov.w r1,@r7
  mov r2,r1
  shlr2 r1
  mov r1,r0
  shll2 r0
  shll2 r0
  add r1,r1
  sub r1,r0
  mov.l #0x1000,r1
  add r1,r0
  add #2,r7
  mov.w r0,@r7
  lds.l @r15+,pr
  rts
  nop
  .pool

uncomb:
  sts.l pr,@-r15
  mov.l #0xA9A1,r1
  mov r4,r2
  sub r1,r2
  mov #40,r1
  cmp/hs r1,r2
  bf u_zero
  bsr kidx
  nop
  add r0,r0
  mov.l #%(T_KEY)d,r1
  add r8,r1
  mov.w @(r0,r1),r3
  extu.w r3,r3
  mov r3,r4
  shlr8 r4
  shlr2 r4
  mov r3,r5
  shlr2 r5
  shlr2 r5
  shlr r5
  mov #31,r1
  and r1,r5
  mov r3,r6
  and r1,r6
  tst r6,r6
  bt u_v
  mov.l #%(T_COMP)d,r7
  add r8,r7
  mov #%(N_COMP)d,r3
u_cl:
  mov.b @(2,r7),r0
  cmp/eq r0,r6
  bf u_cn
  mov.b @r7,r6
  bra u_syl
  nop
u_cn:
  add #3,r7
  dt r3
  bf u_cl
  mov #0,r6
  bra u_syl
  nop
u_v:
  mov.l #%(T_VCOMP)d,r7
  add r8,r7
  mov #%(N_VCOMP)d,r3
u_vl:
  mov.b @(2,r7),r0
  cmp/eq r0,r5
  bf u_vn
  mov.b @r7,r5
  bra u_syl
  nop
u_vn:
  add #3,r7
  dt r3
  bf u_vl
  mov.l #0xA9A1,r0
  bra u_ret
  add r4,r0
u_syl:
  bsr syl
  nop
  bra u_ret
  nop
u_zero:
  mov #0,r0
u_ret:
  lds.l @r15+,pr
  rts
  nop
  .pool

cvt:
  mov.l r0,@-r15
  mov.l r2,@-r15
  mov.l r3,@-r15
  mov.l r4,@-r15
  mov.b @r1,r2
  extu.b r2,r2
  shll8 r2
  mov.b @(1,r1),r0
  extu.b r0,r0
  or r0,r2
  mov r0,r4
  mov.l #%(D)d,r3
  mov.l #%(T_SJ)d,r0
  add r0,r3
cv_l:
  mov.w @r3,r0
  extu.w r0,r0
  tst r0,r0
  bt cv_none
  cmp/eq r0,r2
  bt cv_hit
  bra cv_l
  add #4,r3
cv_hit:
  mov.b @(2,r3),r0
  bra cv_ret
  mov r0,r1
cv_none:
  mov r4,r1
  add #-64,r1
cv_ret:
  mov.l @r15+,r4
  mov.l @r15+,r3
  mov.l @r15+,r2
  rts
  mov.l @r15+,r0
  .pool

'''

COMB = NH.ASM


def labels(text, base):
    """sh2asm 과 같은 규칙으로 라벨 주소(.pool 은 끝 하나라 영향 없음)"""
    import re
    pc = base; L = {}
    for ln in (l.split(';')[0].strip() for l in text.split('\n')):
        if not ln: continue
        m = re.match(r'^(\w+):$', ln)
        if m: L[m.group(1)] = pc; continue
        if ln.startswith('.long'): pc += 4; continue
        if ln == '.pool': continue
        pc += 2
    return L


def ks_index(ch):
    b = ch.encode('euc_kr'); return (b[0] - 0xB0) * 94 + b[1] - 0xA1


def data(D, glyph_of, byte_of, sj):
    """→ (자료 바이트, 오프셋 dict). glyph_of(글자)→칸 · byte_of(글자)→대조 값 · sj = [(SJIS u16, 값)]"""
    key, joc, comp, vcomp, split = NH.tables()
    gly = bytearray(); byt = bytearray()
    for i in range(2350):
        c = bytes([0xB0 + i // 94, 0xA1 + i % 94]).decode('euc_kr')
        gly += struct.pack('>H', glyph_of(c)); byt.append(byte_of(c))
    for k in range(40):
        c = jamo.JAMO[k]; gly += struct.pack('>H', glyph_of(c)); byt.append(byte_of(c))
    tsj = b''.join(struct.pack('>HBB', w, v, 0) for w, v in sorted(sj)) + b'\0' * 4
    out = bytearray(); off = {}
    def put(name, b, al=2):
        nonlocal out
        out += bytes(-len(out) % al); off[name] = len(out); out += b
    put('T_KEY', key); put('T_JOC', joc); put('T_COMP', comp); put('T_VCOMP', vcomp); put('T_SPLIT', split)
    put('T_GLY', bytes(gly)); put('T_BYT', bytes(byt)); put('T_SJ', tsj, 4)
    put('V_CODES', bytes(32)); put('V_K', b'\0', 1); put('V_V', b'\0', 1); put('V_C2', b'\0', 1); put('V_LEN', b'\0', 1); put('V_ON', b'\0', 1)
    put('V_P', b'\0\0')
    out += bytes(-len(out) % 4)
    return bytes(out), off


def code(C, D, off):
    """C = 코드 놓일 주소, D = 자료 주소 → (바이트, 라벨)"""
    P = dict(off); P.update(D=D, RET_OK=RET_OK, RET_IGN=RET_IGN, BUF=BUF, FLG=FLG, K_BS=K_BS, K_OK=K_OK,
                         N_COMP=len(jamo.COMP), N_VCOMP=len(jamo.VCOMP))
    src = NH.far(ASM + COMB) % P + '\n.pool\n'
    b = sh2asm.assemble(src, C)
    lab = {}
    for name in ('kb', 'cvt', 'combine'):                  # 라벨 주소 = «mov.l #라벨» 붙여 조립한 리터럴(풀 크기 반영)
        pr = sh2asm.assemble(src + chr(10) + '  mov.l #%s,r0' % name + chr(10), C)
        lab[name] = struct.unpack_from('>I', pr, len(pr) - 4)[0]
    return b, lab


def keytab():
    """키 표 56칸(값, 0) — 0x38(끝) = 0 원래대로"""
    out = bytearray()
    for c in kbgfx.LAYOUT:
        if c in jamo.JAMO: v = 1 + jamo.JAMO.index(c)
        elif c == '←': v = K_BS
        elif c == '→': v = K_OK
        else: v = K_NONE
        out += bytes([v, 0])
    return bytes(out)


def _ins(*ws): return b''.join(struct.pack('>H', w) for w in ws)


def _bsr(at, target):
    d = (target - (at + 4)) // 2; assert -2048 <= d < 2048 and (target - at) % 2 == 0
    return 0xB000 | (d & 0xFFF)


def patch_main(m, lab):
    """MAIN_L(bytearray) 고침: 키 표 · 훅 스텁 · 트램펄린 · 항목 변환 두 곳 (원본 바이트 확인 후)"""
    def put(a, old, new):
        o = a - MAIN_BASE; old = bytes.fromhex(old)
        assert bytes(m[o:o + len(old)]) == old, '%X 원본 다름 %s' % (a, m[o:o + len(old)].hex())
        assert len(new) == len(old), (hex(a), len(new), len(old)); m[o:o + len(new)] = new
    kt = keytab()
    put(KEYTAB, '0100030005000700', kt[:8]); o = KEYTAB - MAIN_BASE; m[o:o + len(kt)] = kt
    assert m[o + 0x70:o + 0x72] == b'\0\0'                                   # 키 0x38(끝) = 0 그대로
    # 0x060B9CEC: mov.l @(1),r0 / jmp @r0 / nop / nop / .long kb   (리터럴 0x060B9CF4)
    put(HOOK, '33ec6130' '3b108b01' 'a0c1200b', _ins(0xD001, 0x402B, 0x0009, 0x0009) + struct.pack('>I', lab['kb']))
    # 0x060B9CF8: mov.l @(1),r6 / jmp @r6 / nop / nop / .long cvt   (죽은 자리, 리터럴 0x060B9D00)
    put(TRAMP, '916b3810' '8d02e11b' 'a0012d80', _ins(0xD601, 0x462B, 0x0009, 0x0009) + struct.pack('>I', lab['cvt']))
    # 항목 변환 1: mov r7,r1 / bsr T / mov r8,r0 / add #2,r7 / nop / nop / mov.b r1,@(r0,r2)
    put(SITE1, '6173710160836110770271c00214',
        _ins(0x6173, _bsr(SITE1 + 2, TRAMP), 0x6083, 0x7702, 0x0009, 0x0009, 0x0214))
    # 항목 변환 2(숫자 모드): mov r3,r1 / bsr T / add #2,r1 / mov r10,r0 / add #2,r3 / nop / mov.b r1,@(r0,r8)
    put(SITE2, '6133710360a36110730271c00814',
        _ins(0x6133, _bsr(SITE2 + 2, TRAMP), 0x7102, 0x60A3, 0x7302, 0x0009, 0x0814))
    return m


# ---------------- 빌드 연결 ----------------
JAMO_CHARS = ''.join(jamo.JAMO)


def assign():
    """정답표(work/tr/input_ko.tsv) → (음절별 대조 값 dict, 미정 값 X). 원문 고정 항목 글자의 값·0 은 피함"""
    rows = [l.split('	') for l in open(os.path.join(ROOT, 'work', 'tr', 'input_ko.tsv'), encoding='utf-8').read().splitlines()[1:]]
    fixed = {0}
    for i, j, k, w in rows:
        for ch in k:
            if not '가' <= ch <= '힣': fixed.add((ch.encode('cp932')[-1] - 0x40) & 0xFF)
    syls = sorted({ch for r in rows for ch in r[2] if '가' <= ch <= '힣'})
    free = [v for v in range(1, 0xFF) if v not in fixed]
    assert len(free) >= len(syls) + 1, '대조 값 모자람'
    return {c: free[n] for n, c in enumerate(syls)}, free[len(syls)]


def sjis_word(code):
    """대사 코드 → 선택지 항목이 실행 중 바뀐 2바이트(0x060C4D24: 바이트마다 부호 뒤집음)"""
    return ((-(code >> 8)) & 0xFF) << 8 | ((-code) & 0xFF)


def make_kb(last):
    """textbuild.LAST → vsub.KB 콜백"""
    code_of, kmap, tab, enc = last['code'], last['kmap'], last['tab'], last['enc']
    def slot(c):
        if c in kmap: return kmap[c]
        if c in enc: return tab[enc[c]]
        return None
    q = slot('？'); assert q is not None
    byte, X = assign()
    miss = [c for c in byte if c not in code_of]
    assert not miss, '정답 음절 코드 없음 %s (KO_INPUT=1 병합?)' % ''.join(miss)
    nj = [c for c in JAMO_CHARS if slot(c) is None]
    assert not nj, '낱자모 글꼴 칸 없음 %s' % nj
    sj = [(sjis_word(code_of[c]), v) for c, v in byte.items()]
    assert len({w for w, _ in sj}) == len(sj)
    def KB(cbase, dbase):
        dat, off = data(dbase, lambda c: slot(c) if slot(c) is not None else q, lambda c: byte.get(c, X), sj)
        cb, lab = code(cbase, dbase, off)
        lab.update(dbase=dbase, nsyl=len(byte), X=X)
        nog = sum(1 for i in range(2350) if slot(bytes([0xB0 + i // 94, 0xA1 + i % 94]).decode('euc_kr')) is None)
        print('한글 자판 훅: 코드 %d B @%08X · 자료 %d B @%08X · 정답 음절 %d · 미정 값 0x%02X · 글꼴 없는 음절 %d/2350(？로 찍힘)' % (len(cb), cbase, len(dat), dbase, len(byte), X, nog))
        return cb, dat, lab
    return KB


# ---------------- 시험 ----------------
def keys_for(word):
    """한글 낱말 → 자모 키 순서(겹받침은 두 자음, 겹모음은 키 하나)"""
    out = []
    for ch in word:
        n = ord(ch) - 0xAC00; c, v, t = n // 588, n // 28 % 21, n % 28
        out += [jamo.CHO[c], jamo.JUNG[v]]
        if t:
            hit = [(a, b) for a, b, cc in jamo.COMP if cc == t]
            out += [jamo.JONG[hit[0][0]], jamo.CHO[hit[0][1]]] if hit else [jamo.JONG[t]]
    return out


class Ret(Exception):
    def __init__(s, kind, r): s.kind, s.r = kind, r


def sim_env(answers, C=0x060FF400, D=0x00240000):
    import sh2sim
    syls = sorted({c for w in answers for c in w})
    byte = {c: 0x20 + i for i, c in enumerate(syls)}; X = 0xF0
    sjis = {c: 0x8800 + i for i, c in enumerate(syls)}
    glyph = lambda c: 0x400 + (ks_index(c) if '가' <= c <= '힣' else 3000 + jamo.JAMO.index(c))
    dat, off = data(D, glyph, lambda c: byte.get(c, X), [(sjis[c], byte[c]) for c in syls])
    cb, lab = code(C, D, off)
    mem = sh2sim.Mem(); mem.add(0x00200000, 0x100000); mem.add(0x06000000, 0x100000)
    for k, v in enumerate(cb): mem.w8(C + k, v)
    for k, v in enumerate(dat): mem.w8(D + k, v)
    return sh2sim, mem, lab, off, dict(byte=byte, sjis=sjis, glyph=glyph, X=X, C=C, D=D, code=len(cb), data=len(dat))


def test():
    sys.stdout.reconfigure(encoding='utf-8')
    rows = [l.split('\t') for l in open(os.path.join(ROOT, 'work', 'tr', 'input_ko.tsv'), encoding='utf-8').read().splitlines()[1:]]
    answers = sorted({r[2] for r in rows if any('가' <= c <= '힣' for c in r[2])})
    sim, mem, lab, off, E = sim_env(answers)
    print('코드 %d B · 자료 %d B · 정답 %d개 · 음절 %d' % (E['code'], E['data'], len(answers), len(E['byte'])))
    F = 0x060FE000; ENT = 0x060E5800
    calls = {RET_OK: lambda r, m: (_ for _ in ()).throw(Ret('ok', r)), RET_IGN: lambda r, m: (_ for _ in ()).throw(Ret('ign', r))}
    def session(maxlen=10):
        for a in range(32): mem.w8(BUF + a, 0); mem.w8(FLG + a, 0)
        for a in range(16): mem.w16(ENT + 12 * a + 4, 0x2A70); mem.w16(ENT + 12 * a + 6, 0x1000)
        mem.w8(E['D'] + off['V_ON'], 0); mem.w8(E['D'] + off['V_LEN'], 0)
        mem.w32(F + 20, ENT); mem.w8(F + 31, maxlen)
        return dict(r11=0, r12=ENT + 4, r13=BUF)
    def press(st, key):
        regs = [0] * 16; regs[8] = key; regs[3] = 0x1F; regs[10] = 7
        regs[11], regs[12], regs[13] = st['r11'], st['r12'], st['r13']; regs[14] = F; regs[15] = 0x060FD000
        try:
            sim.run(mem, lab['kb'], regs=regs, calls=calls, limit=200000); raise AssertionError('안 돌아옴')
        except Ret as R:
            r = R.r
            assert r[14] == F and r[15] == 0x060FD000 and r[10] == 7, '레지스터 깨짐'
            st.update(r11=r[11], r12=r[12], r13=r[13])
            assert st['r13'] == BUF + st['r11'] and st['r12'] == ENT + 12 * st['r11'] + 4 and mem.r32(F + 20) == ENT + 12 * st['r11']
            return R.kind
    def typ(seq, maxlen=10):
        st = session(maxlen)
        for x in seq:
            press(st, {'←': K_BS, '→': K_OK, '·': K_NONE}.get(x) or 1 + jamo.JAMO.index(x))
        n = st['r11']
        return bytes(mem.r8(BUF + a) for a in range(n)), [((mem.r16(ENT + 12 * a + 6) - 0x1000) // 14 * 4 + (mem.r16(ENT + 12 * a + 4) - 0x2A70) // 4) for a in range(n)]
    bad = 0
    for w in answers:
        got, gl = typ(keys_for(w))
        exp = bytes(E['byte'][c] for c in w); eg = [E['glyph'](c) for c in w]
        if got != exp or gl != eg:
            bad += 1; print('  다름', w, keys_for(w), got.hex(), exp.hex(), gl[:4], eg[:4]) if bad < 10 else None
    print('정답 %d개 자모로 치기 → 버퍼·그림 다름 %d' % (len(answers), bad))
    # 항목 변환(cvt) — 정답 음절 SJIS → 값, 그 밖 → 아랫바이트−0x40
    cv = 0
    for c, w in list(E['sjis'].items()) + [('０', 0x824F), ('数', 0x9094), ('ア', 0x8341)]:
        mem.w16(0x060A0000, w); regs = [0] * 16; regs[1] = 0x060A0000; regs[0] = 0x1234; regs[3] = 0x55; regs[15] = 0x060FD000
        r, _ = sim.run(mem, lab['cvt'], regs=regs)
        want = E['byte'][c] if c in E['byte'] else ((w & 0xFF) - 0x40) & 0xFF
        if (r[1] & 0xFF) != want or r[0] != 0x1234 or r[3] != 0x55 or r[15] != 0x060FD000: cv += 1; print('  cvt 다름', c, hex(w), hex(r[1]))
    print('cvt 다름 %d' % cv)
    # 순서 시험: 지우기·확정·한도·겹모음 조합·받침 넘김
    def show(seq, maxlen=10):
        b, g = typ(seq, maxlen); inv = {v: k for k, v in E['byte'].items()}
        return ''.join(inv.get(x, '?') for x in b) + '/%d' % len(b)
    for seq, exp, ml in (('ㅎㅕㄱㅁㅕㅇ', '혁명/2', 10), ('ㅎㅕㄱㅁㅕㅇ←←', '혁?/2', 10), ('ㅎㅕㄱㅁㅕㅇ←←←', '혁/1', 10),
                         ('ㅎㅕㄱ→ㅁㅕㅇ', '혁명/2', 10), ('ㅂㅔㄴㅅㅡㄴ', '벤슨/2', 10), ('ㄱㅜㅓㅏ', '?', 10),
                         ('ㅂㅔㄴㅅㅡㄴ', '벤/1', 1), ('ㅋㅜㅣㄴ', '퀸/1', 10), ('ㄲㅗㅊㅜ', '꼬추/2', 10),
                         ('ㅇㅡㅁㅂㅜ←←←←←', '/0', 10), ('·ㅋㅣㅇ', '킹/1', 10)):
        got = show(seq, ml)
        print('  ', 'OK ' if got == exp or exp == '?' else '확인', seq, '→', got, '(기대 %s)' % exp)


if __name__ == '__main__':
    if sys.argv[1:] == ['test']:
        test()
