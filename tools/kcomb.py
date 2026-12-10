# -*- coding: utf-8 -*-
"""자모 조합 어셈블리(combine·syl)·표 — 코드R tools/name_hook.py 에서 복사(2026-12-08 스내처 한글 자판)
combine: r4 = 앞 글자 코드, r5 = 자모 코드, r8 = 자료 기준 → r0 = 앞 칸 새 글자(0 = 못 합침), r1 = 다음 칸 글자(0 = 없음)
syl: r4 초성 r5 중성 r6 종성 → r0 = EUC-KR 코드(없으면 0). 표·변수 = r8 + T_KEY…/V_K…"""
import struct
import kjamo as jamo

ASM = r'''
combine:
  sts.l pr,@-r15
  mov.l #0xA9A1,r1
  mov r5,r2
  sub r1,r2
  mov.l #%(V_K)d,r0
  mov.b r2,@(r0,r8)
  mov r4,r3
  sub r1,r3
  mov #40,r6
  cmp/hs r6,r3
  bt c_hangul
  mov #19,r6
  cmp/hs r6,r3
  bt c_fail
  cmp/hs r6,r2
  bf c_fail
  mov r3,r4
  mov r2,r5
  add #-19,r5
  mov #0,r6
  bsr syl
  nop
  mov #0,r1
  bra c_ret
  nop
c_hangul:
  mov r4,r3
  shlr8 r3
  add #-128,r3
  add #-48,r3
  mov #25,r6
  cmp/hs r6,r3
  bt c_fail
  extu.b r4,r7
  add #-128,r7
  add #-33,r7
  mov #94,r6
  cmp/hs r6,r7
  bt c_fail
  mov r3,r0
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
  add r7,r1
  mov.l #2350,r6
  cmp/hs r6,r1
  bt c_fail
  add r1,r1
  mov.l #%(T_KEY)d,r0
  add r8,r0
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
  mov.l #%(V_K)d,r0
  mov.b @(r0,r8),r2
  extu.b r2,r2
  mov #19,r1
  cmp/hs r1,r2
  bt c_vowel
  tst r6,r6
  bf c_comp
  mov.l #%(T_JOC)d,r0
  add r8,r0
  mov.b @(r0,r2),r6
  extu.b r6,r6
  tst r6,r6
  bt c_fail
  bsr syl
  nop
  mov #0,r1
  bra c_ret
  nop
c_comp:
  mov.l #%(T_COMP)d,r7
  add r8,r7
  mov #%(N_COMP)d,r3
c_comp_l:
  mov.b @r7,r1
  cmp/eq r1,r6
  bf c_comp_n
  mov.b @(1,r7),r0
  cmp/eq r0,r2
  bf c_comp_n
  mov.b @(2,r7),r0
  extu.b r0,r6
  bsr syl
  nop
  mov #0,r1
  bra c_ret
  nop
c_comp_n:
  add #3,r7
  dt r3
  bf c_comp_l
  bra c_fail
  nop
c_vowel:
  add #-19,r2
  tst r6,r6
  bf c_split
  mov.l #%(T_VCOMP)d,r7
  add r8,r7
  mov #%(N_VCOMP)d,r3
c_v_l:
  mov.b @r7,r1
  cmp/eq r1,r5
  bf c_v_n
  mov.b @(1,r7),r0
  cmp/eq r0,r2
  bf c_v_n
  mov.b @(2,r7),r0
  extu.b r0,r5
  mov #0,r6
  bsr syl
  nop
  mov #0,r1
  bra c_ret
  nop
c_v_n:
  add #3,r7
  dt r3
  bf c_v_l
  bra c_fail
  nop
c_split:
  mov.l #%(V_V)d,r0
  mov.b r2,@(r0,r8)
  mov r6,r0
  add r0,r0
  mov.l #%(T_SPLIT)d,r1
  add r8,r1
  add r0,r1
  mov.b @r1,r6
  extu.b r6,r6
  mov.b @(1,r1),r0
  mov r0,r2
  mov.l #%(V_C2)d,r0
  mov.b r2,@(r0,r8)
  bsr syl
  nop
  tst r0,r0
  bt c_fail
  mov.l #%(V_P)d,r1
  add r8,r1
  mov.w r0,@r1
  mov.l #%(V_C2)d,r0
  mov.b @(r0,r8),r4
  extu.b r4,r4
  mov.l #%(V_V)d,r0
  mov.b @(r0,r8),r5
  extu.b r5,r5
  mov #0,r6
  bsr syl
  nop
  tst r0,r0
  bt c_fail
  mov r0,r1
  mov.l #%(V_P)d,r2
  add r8,r2
  mov.w @r2,r0
  extu.w r0,r0
  bra c_ret
  nop
c_fail:
  mov #0,r0
  mov #0,r1
c_ret:
  lds.l @r15+,pr
  rts
  nop

syl:
  mov r4,r7
  shll8 r7
  shll2 r7
  mov r5,r0
  shll2 r0
  shll2 r0
  shll r0
  or r0,r7
  or r6,r7
  mov #0,r1
  mov.l #2350,r2
  mov.l #%(T_KEY)d,r6
  add r8,r6
s_loop:
  cmp/hs r2,r1
  bt s_none
  mov r1,r3
  add r2,r3
  shlr r3
  mov r3,r4
  add r4,r4
  mov r6,r0
  mov.w @(r0,r4),r5
  extu.w r5,r5
  cmp/eq r7,r5
  bt s_found
  cmp/hs r7,r5
  bt s_hi
  mov r3,r1
  add #1,r1
  bra s_loop
  nop
s_hi:
  mov r3,r2
  bra s_loop
  nop
s_found:
  mov #0,r0
  mov #94,r4
s_div:
  cmp/hs r4,r3
  bf s_divd
  sub r4,r3
  add #1,r0
  bra s_div
  nop
s_divd:
  add #-80,r0
  extu.b r0,r0
  shll8 r0
  add #-95,r3
  extu.b r3,r3
  or r3,r0
  rts
  nop
s_none:
  mov #0,r0
  rts
  nop

'''


def far(text):
    """bt/bf 를 «반대 조건으로 건너뛰기 + bra» 로 펴서 거리 제한(±256 B) 없앰"""
    out = []; n = 0
    for ln in text.split(chr(10)):
        q = ln.strip().split()
        if len(q) == 2 and q[0] in ('bt', 'bf'):
            n += 1; inv = 'bf' if q[0] == 'bt' else 'bt'
            out += ['  %s _f%d' % (inv, n), '  bra %s' % q[1], '  nop', '_f%d:' % n]
        else: out.append(ln)
    return chr(10).join(out)


def tables():
    key = b''.join(struct.pack('>H', k) for k in jamo.KEY)
    joc = bytes(jamo.JONG_OF_CHO) + b'\0'
    comp = b''.join(bytes(x) for x in jamo.COMP)
    vcomp = b''.join(bytes(x) for x in jamo.VCOMP)
    split = b''.join(bytes(x) for x in jamo.SPLIT)
    return key, joc, comp, vcomp, split


