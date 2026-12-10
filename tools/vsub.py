# -*- coding: utf-8 -*-
r"""스내처 음성 자막 훅 (2026-12-06 시작, 12-07 정식 배치) — VDP1 명령 목록 끝에 자막 스프라이트 덧붙임
조사(docs/00_초기조사.md §7):
  음성 = VoicePlay 0x060BC1DC(번호 → u32 0x060EFE68, 재생 중 깃발 0x060FAB7C = 1, 멈추면 0).
  스프라이트 목록 빌더 0x060B3838 은 매 게임 프레임 두 버퍼(0x25C00020 / 0x25C02020, 한도 = 호출 프레임 @R14)에
  명령을 쌓고 0x060B3A9C 에서 END(0x8000)를 쓴다. 목록 안 물체 그리기는 R12(= 리터럴 0x060B3AE8 → 0x060B3AF4) 로 부른다.
  ★동영상: A.BIN(0x06010000)이 HighRAM 0x060B0000~0x060FFFFC 를 LowRAM 0x2B0000 에 백업 → 동영상(LowRAM 0x248000~ 버퍼)
    → 되돌린 뒤 진입점 0x060B0000 을 «MAIN_L 다시 안 읽고» 다시 부름(12-07 크래시 원인).
배치(12-07):
  코드 = HighRAM 0x060FF100(BSS 끝 0x060FF090 뒤 · 모든 스테이트 0 · 동영상 백업/복원 범위 안 → 안 지워짐)
  자료 = LowRAM 0x00239000~0x00248000(힙 0x48000 → 0x39000 으로 줄임. 힙 실사용 수십 B). 새 음성 시작 때 표식+합계 검사,
         어긋나면 자막 안 찍음(동영상 등에 덮였을 때 크래시 대신).
  싣기 = MAIN_L.BIN 끝(0x060EF480 = BSS 시작)에 [표식 VSUB][init][코드][자료] 를 붙이고, 진입 BSS 지우기(0x060B002C)를
         «표식이면 init(복사) 부르고 → 지우기»로. MAIN_L 이 127섹터를 넘으므로 트랙 1 끝으로 옮김(poc.py --vsub).
방법:
  ① 리터럴 0x060B3AE8 → entry. 0x060B3A9C 두 명령(END 쓰기)을 «jsr @r12 / mov r5,r4» 로.
     entry 는 R4 윗바이트가 0x25(VDP1 VRAM)면 자막 길, 아니면 원래 0x060B3AF4 로 꼬리 점프(레지스터 그대로).
  ② 시계: VBlank 처리의 JSR 리터럴 0x060B1584(0x060B180C) → vbl(자기 시계 +1 후 꼬리 점프).
  자막 = 검은 상자 다각형(08C0/8000) + 대사 글꼴 칸 스프라이트(CMDPMOD 08C8 · CMDCOLR 0x2A70|(칸&3)<<2 ·
         CMDSRCA 0x1000+(칸>>2)×14 · CMDSIZE 020E). (12-07 테두리만 시험 → 하스피 «배경 넣어야겠다» → 상자로)
자료(빅엔디언): u32 표식 'VSDT' · u32 워드 수 n · u32 합(뒤 n 워드) · 표 = {음성 u16, 목록 위치 u16}… 0xFFFF /
  목록 = {시작, 끝(VBlank), 글 위치}… 0xFFFF / 글 = 상자 x0 y0 x1 y1 · 줄마다 {x, y, 칸…, 0xFFFF} · 0xFFFE. 칸 0xFFFD = 반칸(7px).
  위치 = LOW 기준 u16.
원본 표: work/vsub/subs.tsv (음성·시작초·끝초·받아쓰기·번역) — KO 있는 줄만 넣음.
python tools/vsub.py tsv    → subs.tsv 만들기/갱신(받아쓰기 work/asr/_match.tsv + voice_only.tsv, 이미 있는 번역 보존)
python tools/vsub.py test   → 흉내기 검사 + 미리보기 work/vsub/미리보기_*.png"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import sh2asm, sh2sim

MAIN_BASE = 0x060B0000
HIGH, HIGH_END = 0x060FF100, 0x060FFE00          # 코드 자리(A.BIN 이 0x060FFE1C 를 가리키므로 그 앞까지)
PRE = None                                        # (글자→칸, 이미 쓴 칸) — poc.py --text 가 채움(12-08)
LOW, LOW_END = 0x00239000, 0x00248000             # 자료 자리
# 12-09 ACT 대사 음성 자막 자료 = 따로 된 파일 ZVSUB.BIN → LowRAM ALOW(부팅 init 이 A.BIN GFS 로 읽음). 힙 끝 0x39000 → 0x10000
#  (모든 스테이트에서 힙 실사용 첫 4KB 안, LowRAM 0x1000~0x37000 전부 0 — 12-09 확인)
ALOW, ALOW_END, AMAGIC = 0x00210000, 0x00239000, 0x56534441   # 'VSDA'
ZV_FAD, ZV_SIZE = 5522 + 150, 56 * 2048              # 12-10: ZVSUB 고정 칸(poc ZV_LBA·ZV_SLOT) — A.BIN 디렉터리 표 대신 쓰는 한 줄 표
AMNG = 0x0603A360                                 # A.BIN GFS 관리 구조 포인터 칸(NameToId 리터럴 0x0601F5A0), 디렉터리 표 = +0x98
ASTAGE = 0x06060000                               # 12-10: ZVSUB 를 먼저 읽는 HighRAM 임시 자리(부팅 땐 A.BIN 끝 ~0x0603A400 위라 빔)
A_NAME2ID, A_OPEN, A_LOAD, A_CLOSE = 0x0601F550, 0x0601F704, 0x0601FA78, 0x0601F7B0   # A.BIN 이 MAIN_L 읽는 순서(0x06010280)
HEAP_LIT, HEAP_OLD, HEAP_NEW = 0x060B11F4, 0x00048000, ALOW - 0x00200000
OBJ_LIT, OBJ_FN = 0x060B3AE8, 0x060B3AF4
ACNT, ALEN = 0x060EA2BC, 0x060FA314                # 12-10 3차: ACT 줄 풀어 낸 ADPCM 바이트(재생 함수 0x060BD3AC 가 0, 0x1000씩)·줄 길이(B)
ALEAD = 0xC00                                     # 풀기가 재생보다 앞선 바이트(SCSP 고리 8192표본 = 0x1000 B, 스테이트 3장 0xA3A~0xDD1)
MAIN_LIT, MAIN_FN = 0x060B0028, 0x060B0060          # 진입점: SR=0 뒤 jsr @(0x060B0028) = 주 함수
END_AT = 0x060B3A9C                  # 9B22 25B1 (mov.w @(pc),r11 =8000 / mov.w r11,@r5)
VBL_LIT, VBL_FN = 0x060B1584, 0x060B180C
BOOT_AT, BSS0, BSS1 = 0x060B002C, 0x060EF480, 0x060FF090
KB = None                            # 12-08 한글 자판 훅: KB(코드 주소, 자료 주소) → (코드, 자료, 라벨) — tools/kbhook.py
LOAD_END = 0x060FF000                # MAIN_L 적재 끝 상한(블롭 원본이 코드 자리와 안 겹치게)
PLAYING, VOICE = 0x060FAB7C, 0x060EFE68
ACTF, ACTS = 0x060EA2C4, 0x060EA2C0   # 12-09 ACT 대사 음성: 깃발(아래 4비트≠0 = 재생, 비트 8~15 = ACT)·시작 섹터 → 열쇠 ACT×0x4000+섹터
MAGIC, DMAGIC = 0x56535542, 0x56534454  # 'VSUB' 'VSDT'
GW, SPW = 14, 7                      # 글자 간격(대사와 같음)·반칸 공백
MAXW = 300
Y2 = (190, 205)                      # 두 줄 y / 한 줄은 아래 줄 자리
NL_END, TXT_END, SP = 0xFFFF, 0xFFFE, 0xFFFD
DELAY = 0                            # 요청 → 실제 소리 시작(VBlank) — 실기 보고 맞춤
SUBS_TSV = os.path.join(ROOT, 'work', 'vsub', 'subs.tsv')
ACT_TSV = os.path.join(ROOT, 'work', 'vsub', 'act_subs.tsv')   # 12-09 ACT 대사 음성 자막

ASM = r'''
entry:
  mov r4,r0
  shlr16 r0
  shlr8 r0
  cmp/eq #0x25,r0
  bt sub
  mov.l #%(OBJ_FN)d,r0
  jmp @r0
  nop
sub:
  sts.l pr,@-r15
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  mov.l r12,@-r15
  mov.l r13,@-r15
  mov.l #vars,r13
  mov.l @r14,r11
  mov.l #%(PLAYING)d,r1
  mov.l @r1,r2
  mov r2,r0
  cmp/eq #1,r0
  bt gotsd
  ; 12-10 ACT 음성: 깃발 비트 8~15 = ACT(0 이면 SDAIF 길)
  mov.l #%(ACTF)d,r1
  mov.l @r1,r0
  mov r0,r3
  shlr8 r3
  extu.b r3,r3
  tst r3,r3
  bt gotsd
  ; 12-10 3차(실기 «음성 없는데 자막·다음 대사 자막 안 나옴»): 시계 = 게임이 이 줄에서 풀어 낸 ADPCM 바이트(ACNT, 재생 함수가 0 으로 시작)
  ;   − ALEAD(풀기가 재생보다 앞선 만큼). 장면 읽기로 소리가 쉬면 같이 멈추고, 소리 끝(ACNT ≥ 길이+ALEAD) 뒤엔 안 찍음
  shll8 r3
  shll2 r3
  shll2 r3
  shll2 r3
  mov.l #%(ACTS)d,r1
  mov.l @r1,r0
  extu.w r0,r0
  add r0,r3
  mov.l r3,@(0,r13)
  mov #0,r0
  mov.l r0,@(4,r13)
  mov.l #%(ACNT)d,r1
  mov.l @r1,r5
  tst r5,r5
  bt act_x
  mov.l #%(ALEN)d,r1
  mov.l @r1,r0
  mov.l #%(ALEAD)d,r2
  add r2,r0
  cmp/hs r0,r5
  bt act_x
  mov #0,r7
  cmp/hi r2,r5
  bf act_t
  mov r5,r7
  sub r2,r7
  shlr2 r7
  shlr2 r7
  shlr2 r7
  mov.l #31457,r2
  mul.l r2,r7
  sts macl,r7
  shlr16 r7
act_t:
  bra draw
  nop
act_x:
  bra fin
  nop
gotsd:
  mov.l #%(VOICE)d,r1
  mov.l @r1,r3
gotv:
  mov.l @(8,r13),r6
  mov r2,r0
  cmp/eq #1,r0
  bf nplay
  mov.l @(4,r13),r0
  tst r0,r0
  bt newst
  mov.l @(0,r13),r0
  cmp/eq r3,r0
  bt nplay
newst:
  mov.l r6,@(12,r13)
  bsr verify
  nop
nplay:
  mov.l r3,@(0,r13)
  mov.l r2,@(4,r13)
  mov r2,r0
  cmp/eq #1,r0
  bf fin
  mov.l @(16,r13),r0
  tst r0,r0
  bt fin
  mov.l @(12,r13),r0
  mov r6,r7
  sub r0,r7
draw:
  mov.l #%(TAB)d,r8
  mov.l #%(LOW)d,r0
  mov.l r0,@(20,r13)
  mov #0,r0
  mov.l r0,@(24,r13)
  mov.l #255,r0
  cmp/hi r0,r3
  bf tloop
  mov.l #%(ALOW)d,r8
  mov.l @r8+,r0
  mov.l #%(AMAGIC)d,r1
  cmp/eq r1,r0
  bf fin
  mov.l #%(ALOW)d,r0
  mov.l r0,@(20,r13)
  mov #1,r0
  mov.l r0,@(24,r13)
tloop:
  mov.w @r8+,r0
  mov.w @r8+,r9
  cmp/eq #-1,r0
  bt fin
  extu.w r0,r0
  cmp/eq r3,r0
  bf tloop
  extu.w r9,r9
  mov.l @(24,r13),r0
  tst r0,r0
  bt sc9
  shll r9
sc9:
  mov.l @(20,r13),r0
  add r0,r9
eloop:
  mov.w @r9+,r0
  cmp/eq #-1,r0
  bt fin
  extu.w r0,r0
  cmp/hs r0,r7
  bf fin
  mov.w @r9+,r0
  mov.w @r9+,r10
  extu.w r0,r0
  cmp/hs r0,r7
  bt eloop
  extu.w r10,r10
  mov.l @(24,r13),r0
  tst r0,r0
  bt sc10
  shll r10
sc10:
  mov.l @(20,r13),r0
  add r0,r10
  cmp/hs r11,r4
  bt fin
  mov.l #box,r1
  bsr copy
  nop
  mov.w @r10+,r0
  mov r0,r1
  mov.w @r10+,r0
  mov r0,r2
  mov.w @r10+,r0
  mov r0,r3
  mov.w @r10+,r0
  mov r0,r5
  mov r1,r0
  mov.w r0,@(12,r4)
  mov.w r0,@(24,r4)
  mov r2,r0
  mov.w r0,@(14,r4)
  mov.w r0,@(18,r4)
  mov r3,r0
  mov.w r0,@(16,r4)
  mov.w r0,@(20,r4)
  mov r5,r0
  mov.w r0,@(22,r4)
  mov.w r0,@(26,r4)
  add #32,r4
lines:
  mov.w @r10+,r0
  cmp/eq #-2,r0
  bt fin
  mov r0,r12
  mov.w @r10+,r0
  mov r0,r8
cells:
  mov.w @r10+,r0
  cmp/eq #-1,r0
  bt lines
  cmp/eq #-3,r0
  bf glyph
  bra cells
  add #%(SPW)d,r12
glyph:
  cmp/hs r11,r4
  bt fin
  mov r0,r9
  mov.l #gly,r1
  bsr copy
  nop
  mov r9,r0
  mov #3,r1
  and r1,r0
  shll2 r0
  mov.l #0x2A70,r1
  or r1,r0
  mov.w r0,@(6,r4)
  mov r9,r1
  shlr2 r1
  mov r1,r0
  shll2 r0
  shll2 r0
  shll r1
  sub r1,r0
  mov.l #0x1000,r1
  add r1,r0
  mov.w r0,@(8,r4)
  mov r12,r0
  mov.w r0,@(12,r4)
  mov r8,r0
  mov.w r0,@(14,r4)
  add #32,r4
  bra cells
  add #%(GW)d,r12
fin:
  mov.l #0x8000,r0
  mov.w r0,@r4
  mov.l @r15+,r13
  mov.l @r15+,r12
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  mov.l @r15+,r8
  lds.l @r15+,pr
  rts
  nop
verify:
  mov.l #%(LOW)d,r1
  mov.l @r1+,r0
  mov.l #%(DMAGIC)d,r5
  cmp/eq r5,r0
  bf vbad
  mov.l @r1+,r5
  mov.l @r1+,r7
  mov.l #%(DMAX)d,r0
  cmp/hi r0,r5
  bt vbad
  tst r5,r5
  bt vbad
vl:
  mov.l @r1+,r0
  dt r5
  bf/s vl
  sub r0,r7
  tst r7,r7
  bf vbad
  mov #1,r0
  rts
  mov.l r0,@(16,r13)
vbad:
  mov #0,r0
  rts
  mov.l r0,@(16,r13)
copy:
  mov r4,r2
  mov #8,r5
cl:
  mov.l @r1+,r0
  mov.l r0,@r2
  dt r5
  bf/s cl
  add #4,r2
  rts
  nop
vbl:
  mov.l #vclock,r1
  mov.l @r1,r2
  add #1,r2
  mov.l r2,@r1
  mov.l #%(VBL_FN)d,r0
  jmp @r0
  nop
  .pool
gly:
  .long 0
  .long 0x08C82A70
  .long 0x1000020E
  .long 0
  .long 0
  .long 0
  .long 0
  .long 0
box:
  .long 0x00040000
  .long 0x08C08000
  .long 0
  .long 0
  .long 0
  .long 0
  .long 0
  .long 0
astart:
  ; 12-10 실기 «자막 안 나옴»(u1210c): 진입점은 SR=0xF0(인터럽트 막음)으로 부트(0x060B002C)를 부르고 SR=0 뒤 주 함수(리터럴 0x060B0028)를 부름
  ;   → 부트 init 안의 CD 읽기는 실패 + 로고 동영상(LowRAM 0x200000~0x239000 작업 버퍼)이 ALOW 를 지우고 재진입. 여기(인터럽트 켜진 뒤, 진입마다)서
  ;   ALOW 표식 'VSDA' 없으면 A.BIN GFS 로 ZVSUB → HighRAM 임시 자리 → ALOW 복사, 그다음 원래 주 함수로
  sts.l pr,@-r15
  mov.l r8,@-r15
  mov.l #%(ALOW)d,r1
  mov.l @r1,r0
  mov.l #%(AMAGIC)d,r2
  cmp/eq r2,r0
  bt as_main
  ; 12-10 2차(u1210d: A.BIN GFS 마지막 오류 −9 = 이름 못 찾음): 동영상 뒤 A.BIN 디렉터리 표(0x060FDC18)가 본체 BSS 안이라 재진입 BSS 지우기에 0 이 됨
  ;   → 이름 찾기 대신 ZVSUB 한 줄 표(zrec)로 A.BIN 디렉터리 표 칸(*(0x0603A360)+0x98: 종류·최대·주소·개수)을 잠깐 바꿔 Load(번호 0) 뒤 되돌림
  mov.l r9,@-r15
  mov.l #%(AMNG)d,r1
  mov.l @r1,r9
  mov.l #152,r0
  add r0,r9
  mov.l @r9,r0
  mov.l r0,@-r15
  mov.l @(4,r9),r0
  mov.l r0,@-r15
  mov.l @(8,r9),r0
  mov.l r0,@-r15
  mov.l @(12,r9),r0
  mov.l r0,@-r15
  mov #1,r0
  mov.l r0,@r9
  mov.l r0,@(4,r9)
  mov.l r0,@(12,r9)
  mov.l #zrec,r0
  mov.l r0,@(8,r9)
  mov #-1,r7
  mov.l #%(ASTAGE)d,r6
  mov #0,r5
  mov.l #%(A_LOAD)d,r0
  jsr @r0
  mov #0,r4
  mov r0,r8
  mov.l @r15+,r0
  mov.l r0,@(12,r9)
  mov.l @r15+,r0
  mov.l r0,@(8,r9)
  mov.l @r15+,r0
  mov.l r0,@(4,r9)
  mov.l @r15+,r0
  mov.l r0,@r9
  mov.l @r15+,r9
  cmp/pz r8
  bf as_main
  mov.l #%(ASTAGE)d,r1
  mov.l #%(ALOW)d,r2
  mov.l #%(AWORDS)d,r3
as_cp:
  mov.l @r1+,r0
  mov.l r0,@r2
  dt r3
  bf/s as_cp
  add #4,r2
as_main:
  mov.l @r15+,r8
  lds.l @r15+,pr
  mov.l #%(MAINFN)d,r0
  jmp @r0
  nop
  .pool
zrec:
  .long %(ZFAD)d
  .long %(ZSIZE)d
  .long 0
  .long 0x5A565355
  .long 0x422E4249
  .long 0x4E000000
vars:
  .long 0
  .long 0
vclock:
  .long 0
  .long 0
  .long 0
  .long 0
  .long 0
end:
'''
# vars: +0 직전 음성 · +4 직전 재생 깃발 · +8 vclock · +12 시작 시각 · +16 자료 검사 통과 · +20 자료 기준 주소 · +24 위치 2배(ACT)

# 블롭 머리(BSS0 에서 실행): 코드 → HIGH, 자료 → LOW 복사
INIT = r'''
  .long %(MAGIC)d
init:
  mov.l #%(SC)d,r1
  mov.l #%(HIGH)d,r2
  mov.l #%(NC)d,r3
c1:
  mov.l @r1+,r0
  mov.l r0,@r2
  dt r3
  bf/s c1
  add #4,r2
  mov.l #%(SD)d,r1
  mov.l #%(LOW)d,r2
  mov.l #%(ND)d,r3
c2:
  mov.l @r1+,r0
  mov.l r0,@r2
  dt r3
  bf/s c2
  add #4,r2
  sts.l pr,@-r15
  mov.l r4,@-r15
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l #%(ALOW)d,r1
  mov #0,r0
  mov.l r0,@r1
anone:
  mov.l @r15+,r9
  mov.l @r15+,r8
  mov.l @r15+,r4
  lds.l @r15+,pr
  rts
  nop
  .pool
'''

# 진입 BSS 지우기 자리(0x060B002C~0x060B005F, 52 B): 표식이면 init → BSS 워드 지우기
# (12-07 크래시: 동영상 뒤 재진입 때 BSS 쓰레기를 복사하던 것 — 표식일 때만 init)
#  마지막 지연 슬롯이 BSS0-4(파일 끝 뒤 채움 0x060EF47C)에 0 을 한 번 더 씀.
BOOT = r'''
  mov.l #%(BSS0)d,r4
  mov.l @r4,r0
  mov.l #%(MAGIC)d,r1
  cmp/eq r1,r0
  bf clr0
  sts.l pr,@-r15
  mov.l #%(INIT)d,r0
  jsr @r0
  nop
  lds.l @r15+,pr
clr0:
  mov.l #%(BSS1)d,r2
  mov #0,r0
clr:
  cmp/hi r4,r2
  bt/s clr
  mov.l r0,@-r2
  rts
  nop
'''

TAB = LOW + 12
DMAX = (LOW_END - LOW) // 4 - 3


def _src():
    return ASM % dict(_AD, ACNT=ACNT, ALEN=ALEN, ALEAD=ALEAD, MAINFN=MAIN_FN, OBJ_FN=OBJ_FN, PLAYING=PLAYING, VOICE=VOICE, ACTF=ACTF, ACTS=ACTS, ALOW=ALOW, AMAGIC=AMAGIC, LOW=LOW, TAB=TAB, SPW=SPW, GW=GW, VBL_FN=VBL_FN,
                      DMAGIC=DMAGIC, DMAX=DMAX)


def code():
    """→ (코드 바이트(HIGH 에 놓임), 라벨 dict)"""
    src = _src()
    b = sh2asm.assemble(src, HIGH)
    lab = {}
    for name in ('entry', 'vbl', 'astart', 'vars', 'vclock', 'end'):
        probe = sh2asm.assemble(src + '\n  mov.l #%s,r0\n' % name, HIGH)
        lab[name] = struct.unpack_from('>I', probe, len(probe) - 4)[0]
    assert lab['end'] == HIGH + len(b)
    assert HIGH + len(b) <= HIGH_END, '코드 넘침'
    return b, lab


_AD = dict(ALOW=ALOW, AMNG=AMNG, ZFAD=ZV_FAD, ZSIZE=ZV_SIZE, ASTAGE=ASTAGE, AWORDS=(ALOW_END - ALOW) // 4, A_NAME2ID=A_NAME2ID, A_OPEN=A_OPEN, A_LOAD=A_LOAD, A_CLOSE=A_CLOSE)


def init(nc, nd):
    probe = sh2asm.assemble(INIT % dict(_AD, MAGIC=MAGIC, SC=0, HIGH=HIGH, NC=1, SD=0, LOW=LOW, ND=1), BSS0)
    hl = len(probe) + (-len(probe) % 4)
    b = sh2asm.assemble(INIT % dict(_AD, MAGIC=MAGIC, SC=BSS0 + hl, HIGH=HIGH, NC=nc, SD=BSS0 + hl + nc * 4, LOW=LOW, ND=nd), BSS0)
    assert len(b) + (-len(b) % 4) == hl
    return b + bytes(-len(b) % 4)


def boot():
    b = sh2asm.assemble(BOOT % dict(BSS0=BSS0, BSS1=BSS1, MAGIC=MAGIC, INIT=BSS0 + 4), BOOT_AT)
    assert BOOT_AT + len(b) <= 0x060B0060, '부트 %d B 넘침' % len(b)
    return b


# ---------------- 자막 자료 ----------------
def layout(text, cellof):
    """한 자막 글 → [(x, y, [칸…])…], 상자 (x0,y0,x1,y1). 글 안 '／' = 강제 줄바꿈."""
    import re
    text = re.sub(r'([，．！？、。,.!?])\s+', r'\1', text.strip())      # 부호 뒤 공백 지움(전 프로젝트 규칙)

    def width(s):
        return sum(SPW if c == ' ' else GW for c in s)
    if '／' in text:
        parts = [p.strip() for p in text.split('／')]
    elif width(text) <= MAXW:
        parts = [text]
    else:
        sp = [i for i, c in enumerate(text) if c == ' ']
        best = None
        for i in sp:
            a, b = text[:i], text[i + 1:]
            if width(a) <= MAXW and width(b) <= MAXW:
                d = abs(width(a) - width(b))
                if best is None or d < best[0]:
                    best = (d, i)
        if best is None:
            raise ValueError('두 줄에 안 듦: ' + text)
        parts = [text[:best[1]], text[best[1] + 1:]]
    if len(parts) > 2 or any(width(p) > MAXW for p in parts):
        raise ValueError('줄 넘침: ' + text)
    ys = Y2 if len(parts) == 2 else Y2[1:]
    out = []
    for p, y in zip(parts, ys):
        x = (320 - width(p)) // 2
        cells = [SP if c == ' ' else cellof(c) for c in p]
        out.append((x, y, cells))
    x0 = min(l[0] for l in out) - 6; x1 = max(l[0] + width(p) for l, p in zip(out, parts)) + 4
    box = (x0, ys[0] - 3, x1, ys[-1] + 14)
    return out, box


def data(subs, cellof):
    """subs = {음성 번호: [(시작 VBlank, 끝, 글)…]} → LOW 에 놓일 자료(머리 12 B 포함)"""
    voices = sorted(subs)
    tab = bytearray(); lists = bytearray(); texts = bytearray()
    off_tab = TAB - LOW
    off_lists = off_tab + 4 * len(voices) + 2
    nent = sum(len(subs[v]) for v in voices)
    off_texts = off_lists + 6 * nent + 2 * len(voices)
    for v in voices:
        tab += struct.pack('>HH', v, off_lists + len(lists))
        prev = -1
        for s, e, t in sorted(subs[v]):
            assert s > prev and e > s, (v, s, e, t)
            prev = s
            lines, box = layout(t, cellof)
            to = off_texts + len(texts)
            assert to < 0x10000
            lists += struct.pack('>HHH', s, e, to)
            texts += struct.pack('>4h', *box)
            for x, y, cells in lines:
                texts += struct.pack('>HH', x, y) + b''.join(struct.pack('>H', c) for c in cells) + struct.pack('>H', NL_END)
            texts += struct.pack('>H', TXT_END)
        lists += struct.pack('>H', 0xFFFF)
    tab += struct.pack('>H', 0xFFFF)
    assert len(tab) == off_lists - off_tab and len(lists) == off_texts - off_lists
    body = bytes(tab + lists + texts)
    body += bytes(-len(body) % 4)
    n = len(body) // 4
    sm = sum(struct.unpack('>%dI' % n, body)) & 0xFFFFFFFF
    d = struct.pack('>III', DMAGIC, n, sm) + body
    assert LOW + len(d) <= LOW_END, '자료 %d B 넘침' % len(d)
    return d


def act_data(subs, cellof):
    """12-09 ACT 자막 자료(ZVSUB.BIN → ALOW): 'VSDA' · 표 {열쇠 u16, 목록 위치/2}… FFFF · 목록 {시작, 끝, 글 위치/2}… FFFF · 글
    위치 = ALOW 기준 2바이트 단위(128KB 까지)"""
    keys = sorted(subs)
    nent = sum(len(subs[v]) for v in keys)
    off_tab = 4
    off_lists = off_tab + 4 * len(keys) + 2
    off_texts = off_lists + 6 * nent + 2 * len(keys)
    tab = bytearray(); lists = bytearray(); texts = bytearray()
    for v in keys:
        lo = off_lists + len(lists); assert lo % 2 == 0
        tab += struct.pack('>HH', v, lo // 2)
        prev = -1
        for s, e, t in sorted(subs[v]):
            assert s > prev and e > s, (hex(v), s, e, t)
            prev = s
            lines, box = layout(t, cellof)
            to = off_texts + len(texts)
            assert to % 2 == 0 and to // 2 < 0x10000
            lists += struct.pack('>HHH', s, e, to // 2)
            texts += struct.pack('>4h', *box)
            for x, y, cells in lines:
                texts += struct.pack('>HH', x, y) + b''.join(struct.pack('>H', c) for c in cells) + struct.pack('>H', NL_END)
            texts += struct.pack('>H', TXT_END)
        lists += struct.pack('>H', 0xFFFF)
    tab += struct.pack('>H', 0xFFFF)
    assert len(tab) == off_lists - off_tab and len(lists) == off_texts - off_lists
    d = struct.pack('>I', AMAGIC) + bytes(tab + lists + texts)
    d += bytes(-len(d) % 2048)
    assert ALOW + len(d) <= ALOW_END, 'ACT 자료 %d B 넘침' % len(d)
    return d


def blob(subs, cellof):
    c, lab = code()
    c += bytes(-len(c) % 4)
    d = data({v: x for v, x in subs.items() if v < 0x100}, cellof)
    if KB is not None:                                   # 자판 훅 코드 = 자막 코드 뒤(HIGH), 자료 = 자막 자료 뒤(LOW)
        kc, kd, klab = KB(HIGH + len(c), LOW + len(d))
        c += kc + bytes(-len(kc) % 4); d += kd + bytes(-len(kd) % 4); lab['kb'] = klab
        assert HIGH + len(c) <= HIGH_END, '코드 %d B 넘침' % len(c)
        assert LOW + len(d) <= LOW_END, '자료 %d B 넘침' % len(d)
    h = init(len(c) // 4, len(d) // 4)
    bl = h + c + d
    assert struct.unpack_from('>I', bl, 0)[0] == MAGIC
    assert BSS0 + len(bl) <= LOAD_END, '블롭 %d B — 적재 상한 넘침' % len(bl)
    lab['code_len'] = len(c); lab['data_len'] = len(d); lab['init_len'] = len(h)
    return bl, lab


def patch_main(main, bl, lab):
    """MAIN_L.BIN 고침 + 끝에 블롭 → 새 바이트열"""
    m = bytearray(main)

    def lit(a, old, new):
        o = a - MAIN_BASE
        assert struct.unpack_from('>I', m, o)[0] == old, hex(a)
        struct.pack_into('>I', m, o, new)
    lit(HEAP_LIT, HEAP_OLD, HEAP_NEW)
    lit(OBJ_LIT, OBJ_FN, lab['entry'])
    lit(VBL_LIT, VBL_FN, lab['vbl'])
    lit(MAIN_LIT, MAIN_FN, lab['astart'])                # 12-10 진입점의 주 함수 호출 → astart(ZVSUB 읽기·재진입 때 다시)
    o = END_AT - MAIN_BASE
    assert m[o:o + 4] == bytes.fromhex('9b2225b1')
    m[o:o + 4] = bytes.fromhex('4c0b6453')               # jsr @r12 / mov r5,r4
    assert len(m) <= BSS0 - MAIN_BASE
    m += bytes(BSS0 - MAIN_BASE - len(m))
    b = boot()
    o = BOOT_AT - MAIN_BASE
    assert m[0x060B0046 - MAIN_BASE:0x060B0060 - MAIN_BASE] == bytes(0x1A), '부트 자리 0 아님'
    m[o:o + len(b)] = b
    m += bl
    if 'kb' in lab:
        import kbhook
        m = kbhook.patch_main(m, lab['kb'])
    return bytes(m)


# ---------------- 원본 표(subs.tsv) ----------------
def voice_ids():
    """SDAIF_xx 이름 → 음성 번호(디렉터리 순서 = 이름 정렬, E0 = 140 검산)"""
    import iso
    names = sorted(p[1:].split('.')[0] for p, l, s in iso.walk(*root()) if p.startswith('/SDAIF_'))
    ids = {n[6:]: i for i, n in enumerate(names)}
    assert ids['E0'] == 0x8C and ids['00'] == 0
    return ids


def root():
    import iso
    pvd = iso.sec(16)
    return struct.unpack_from('<I', pvd, 158)[0], struct.unpack_from('<I', pvd, 166)[0]


def load_subs():
    """subs.tsv → {음성 번호: [(시작 VBlank, 끝, 번역)…]} (번역 있는 줄만)"""
    ids = voice_ids(); subs = {}
    f = lambda s: max(0, int(round(float(s) * 60)) + DELAY)
    for l in open(SUBS_TSV, encoding='utf-8').read().splitlines()[1:]:
        v, s, e, jp, ko = (l.split('\t') + [''] * 5)[:5]
        if ko.strip():
            subs.setdefault(ids[v], []).append((f(s), f(e), ko.strip()))
    # 12-09 ACT 대사 음성(글 없는 줄): act_subs.tsv 음성 = «ACT-섹터»(예 1-3729) → 열쇠 ACT×0x4000+섹터
    if os.path.exists(ACT_TSV):
        for l in open(ACT_TSV, encoding='utf-8').read().splitlines()[1:]:
            v, s, e, jp, ko = (l.split('\t') + [''] * 5)[:5]
            if ko.strip():
                a, sec = v.split('-'); k = int(a) * 0x4000 + int(sec)
                assert 0x100 <= k < 0xFFFF
                subs.setdefault(k, []).append((f(s), f(e), ko.strip()))
    return subs


def make_tsv():
    """받아쓰기 → subs.tsv. «글자 없는 장면» 파일은 줄 전부, 나머지는 대사 표와 안 맞는(점수<0.5) 줄만. 있던 번역 보존."""
    rows = [l.split('\t') for l in open(os.path.join(ROOT, 'work', 'asr', '_match.tsv'), encoding='utf-8').read().splitlines()[1:]]
    vo = {}
    for l in open(os.path.join(ROOT, 'work', 'asr', 'voice_only.tsv'), encoding='utf-8').read().splitlines()[1:]:
        c = l.split('\t'); vo[c[0]] = c[5]
    old = {}
    if os.path.exists(SUBS_TSV):
        for l in open(SUBS_TSV, encoding='utf-8').read().splitlines()[1:]:
            c = (l.split('\t') + [''] * 5)[:5]; old[(c[0], c[1])] = c
    out = ['음성\t시작\t끝\t받아쓰기\t번역']; n = 0
    for f, s, e, t, sc, *_ in rows:
        if f not in vo or not (vo[f] == '글자 없는 장면' or float(sc) < 0.5):
            continue
        v = f[6:]
        o = old.pop((v, s), None)
        out.append('\t'.join([v, s, e, t, o[4] if o else ''])); n += 1
    keep = [c for c in old.values() if c[4]]
    if keep:
        print('⚠ 받아쓰기에 없는 번역 줄 %d개 그대로 둠' % len(keep))
        out += ['\t'.join(c) for c in keep]
    os.makedirs(os.path.dirname(SUBS_TSV), exist_ok=True)
    open(SUBS_TSV, 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
    print('subs.tsv %d줄(번역 %d)' % (n + len(keep), sum(1 for l in out[1:] if l.split('\t')[4])))


# ---------------- 글꼴 칸 ----------------
def put_subs_glyphs(font, subs):
    """번역에 쓰인 한글을 «안 쓰는 한자 칸»(원문 사용 적은 순)에 그림 → cellof"""
    import poc, bdf, json, collections
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(ROOT, 'work', 'charmap.tsv'), encoding='utf-8')][1:]
    ch2k = {}
    for k in range(poc.N):
        ch2k.setdefault(rows[k][1], k)
    use = collections.Counter()
    for l in open(os.path.join(ROOT, 'work', 'text', 'jp.tsv'), encoding='utf-8').read().splitlines()[1:]:
        use.update(l.split('\t')[3])
    used_slots = set(json.load(open(os.path.join(ROOT, 'work', 'survey', 'poc_slots.json'))))
    hangul = []
    for lst in subs.values():
        for _, _, t in lst:
            for c in t:
                if '가' <= c <= '힣' and c not in hangul:
                    hangul.append(c)
    if PRE is not None:                       # 12-08 \uc815\uc2dd \ub300\uc0ac \ube4c\ub354(textbuild)\uc640 \uce78 \uacf5\uc720: \uac19\uc740 \uae00\uc790\ub294 \uadf8 \uce78, \uc0c8 \uae00\uc790\ub294 \uc548 \uc4f4 \uce78
        used_slots = set(PRE[1])
        hangul = [c for c in hangul if c not in PRE[0]]
    cand = [k for k in range(poc.N) if k not in used_slots and '\u4e00' <= rows[k][1] <= '\u9fff']
    cand.sort(key=lambda k: (use[rows[k][1]], k))
    if len(cand) < len(hangul):
        sys.exit('⛔ 칸 모자람 %d < %d' % (len(cand), len(hangul)))
    g, meta = bdf.load(r'C:\claude\utils\font\Galmuri-v2.40.3\Galmuri11.bdf')
    kmap = {}
    for c, k in zip(hangul, cand):
        poc.put_glyph(font, k, poc.glyph_bits(c, g, meta)); kmap[c] = k
    if hangul:
        print('자막 한글 %d자 → 칸(원문 사용 %d회까지)' % (len(hangul), max(use[rows[kmap[c]][1]] for c in hangul)))
    alias = {str(d): chr(0xFF10 + d) for d in range(10)}
    alias.update({',': '，', '.': '．', '!': '！', '?': '？', '%': '％'})
    alias.update({chr(c): chr(c + 0xFEE0) for c in range(0x21, 0x7F) if chr(c) not in alias})   # 반각 영문·기호 → 게임 전각 칸

    if PRE is not None:
        kmap.update({c: k for c, k in PRE[0].items() if c not in kmap})

    def cellof(c):
        if c in kmap: return kmap[c]
        c = alias.get(c, c)
        if c in kmap: return kmap[c]
        if c in ch2k: return ch2k[c]
        raise KeyError('글꼴에 없음 «%s»' % c)
    return cellof


def build(main, dat, base_font=None):
    """→ (font, subs, cellof, blob, lab, 새 MAIN_L)"""
    import lz
    font = bytearray(base_font) if base_font is not None else bytearray(lz.decompress(lz.entry(0, dat, main)))
    subs = load_subs()
    cellof = put_subs_glyphs(font, subs)
    bl, lab = blob(subs, cellof)
    lab['act'] = act_data({v: x for v, x in subs.items() if v >= 0x100}, cellof)
    mm = patch_main(main, bl, lab)
    print('자막 %d음성 %d줄 · 블롭 %d B(init %d·코드 %d·자료 %d) · MAIN_L %d B(%d섹터) · ACT 자료 ZVSUB.BIN %d B(%d섹터)' % (
        len(subs), sum(len(v) for v in subs.values()), len(bl), lab['init_len'], lab['code_len'], lab['data_len'],
        len(mm), (len(mm) + 2047) // 2048, len(lab['act']), (len(lab['act']) + 2047) // 2048))
    return font, subs, cellof, bl, lab, mm


# ---------------- 흉내기 검사 ----------------
def new_mem(mm):
    mem = sh2sim.Mem()
    mem.add(0x00200000, 0x100000); mem.add(0x06000000, 0x100000); mem.add(0x25C00000, 0x80000)
    for k, v in enumerate(mm):
        mem.w8(MAIN_BASE + k, v)
    return mem


def test():
    sys.stdout.reconfigure(encoding='utf-8')
    from PIL import Image
    main = open(os.path.join(ROOT, 'work', 'iso', 'MAIN_L.BIN'), 'rb').read()
    dat = open(os.path.join(ROOT, 'work', 'iso', 'DATA.BIN'), 'rb').read()
    font, subs, cellof, bl, lab, mm = build(main, dat)
    c, _ = code(); d = data({v: x for v, x in subs.items() if v < 0x100}, cellof)
    mem = new_mem(mm)
    # A.BIN GFS 가짜: 이름→번호 7 · 열기 1 · 읽기 0 · 닫기 (12-09) — ACT 자료는 아래에서 직접 씀
    for a, w in ((A_NAME2ID, 0xE007), (A_LOAD, 0xE000)):
        mem.w16(a, w); mem.w16(a + 2, 0x000B); mem.w16(a + 4, 0x0009)
    # 12-10: A.BIN GFS 핸들 2개 중 하나는 MAIN_L 이 쥐고 있음 → init 이 따로 Open/Close 하면 Load 가 실패. 부르면 흉내기가 멈추게(없는 명령)
    for a in (A_OPEN, A_CLOSE): mem.w16(a, 0xFFFF)
    mem.w32(ALOW, 0x12345678)
    for k, b in enumerate(lab['act']): mem.w8(ASTAGE + k, b)      # 12-10: Load 가 HighRAM 임시 자리에 읽었다 치고 → init 이 ALOW 로 복사해야 함
    # 부트: 표식 → init(코드 HIGH·자료 LOW) → BSS 지우기
    regs = [0] * 16; regs[15] = 0x06005F00
    r, _ = sh2sim.run(mem, BOOT_AT, regs)
    assert mem.r32(ALOW) == 0, 'init 이 ACT 자리 표식을 안 지움'
    # 12-10 astart: 인터럽트 켜진 뒤 진입마다 — 표식 없으면 ZVSUB(임시 자리) → ALOW, 있으면 안 읽음, 동영상이 지운 뒤 재진입이면 다시
    actb = bytes(lab['act'])
    # 12-10 2차: 실기 A.BIN 상태(관리 구조 0x06035CE0, 디렉터리 표 칸 = 본체 BSS 안 0x060FDC18 · 229개) 그대로 두고, Load 때만 한 줄 표인지 확인
    MNG = 0x06035CE0; DT = MNG + 0x98; mem.w32(AMNG, MNG)
    orig = (1, 0xFF, 0x260FDC18, 0xE5)
    for k, v in enumerate(orig): mem.w32(DT + 4 * k, v)
    loads = []
    def fake_load(r, m):
        t = tuple(m.r32(DT + 4 * k) for k in range(4))
        assert t[0] == 1 and t[1] == 1 and t[3] == 1 and r[4] == 0, ('Load 때 한 줄 표 아님', [hex(x) for x in t], r[4])
        assert (m.r32(t[2]), m.r32(t[2] + 4)) == (ZV_FAD, ZV_SIZE), '한 줄 표 위치·크기'
        assert r[6] == ASTAGE and r[7] == 0xFFFFFFFF
        for k, b in enumerate(actb): m.w8(ASTAGE + k, b)
        loads.append(1); r[0] = 0
    def no_name(r, m): raise AssertionError('NameToId 를 부름(재진입 땐 디렉터리 표가 BSS 지우기로 0)')
    def astart_run():
        regs = [0] * 16; regs[15] = 0x06005F00
        r, _ = sh2sim.run(mem, lab['astart'], regs, stop=MAIN_FN, calls={A_LOAD: fake_load, A_NAME2ID: no_name})
        assert r[15] == 0x06005F00, 'astart 스택'
        assert tuple(mem.r32(DT + 4 * k) for k in range(4)) == orig, 'A.BIN 디렉터리 표 칸 안 되돌림'
    astart_run()
    assert bytes(mem.r8(ALOW + k) for k in range(len(actb))) == actb, 'astart 가 ZVSUB 를 ALOW 에 안 넣음'
    n0 = len(loads); astart_run(); assert len(loads) == n0, '표식 있는데 다시 읽음'
    for k in range(0, 0x29000, 4): mem.w32(ALOW + k, 0)            # 로고 동영상이 지웠다 치고 재진입
    astart_run()
    assert bytes(mem.r8(ALOW + k) for k in range(len(actb))) == actb, '재진입 때 다시 안 읽음'
    assert mem.r16(BOOT_AT + 0x1C) != 0, 'init 이 r4 를 깨서 부트 코드가 지워짐'
    assert r[15] == 0x06005F00, '부트 스택'
    for k, b in enumerate(lab['act']): mem.w8(ALOW + k, b)
    rd = lambda a, n: bytes(mem.r8(a + i) for i in range(n))
    assert rd(HIGH, len(c)) == c, '코드 복사 다름'
    assert rd(LOW, len(d)) == d, '자료 복사 다름'
    assert all(mem.r32(a) == 0 for a in range(BSS0, BSS1, 4)), 'BSS 덜 지워짐'
    # 다시 진입(동영상 뒤, 파일 안 다시 읽음): BSS 쓰레기 → 복사 없음·BSS 다시 지움
    for a in range(BSS0, BSS1, 4): mem.w32(a, 0x060F2CE0 ^ a)
    mem.w32(HIGH_END - 4, 0x11223344); mem.w32(LOW - 4, 0x55667788)
    sh2sim.run(mem, BOOT_AT, [0] * 15 + [0x06005F00])
    assert rd(HIGH, len(c)) == c and rd(LOW, len(d)) == d, '다시 진입에서 덮임'
    assert all(mem.r32(a) == 0 for a in range(BSS0, BSS1, 4)), '다시 진입 BSS'
    assert mem.r32(HIGH_END - 4) == 0x11223344 and mem.r32(LOW - 4) == 0x55667788
    # 물체 길
    regs = [0] * 16; regs[4] = 0x060F8000; regs[15] = 0x06005F00
    assert sh2sim.run(mem, lab['entry'], regs, stop=OBJ_FN) is not None
    # VBlank 시계
    sh2sim.run(mem, lab['vbl'], [0] * 15 + [0x06005F00], stop=VBL_FN)
    assert mem.r32(lab['vclock']) == 1
    out = os.path.join(ROOT, 'work', 'vsub'); os.makedirs(out, exist_ok=True)
    for fn in os.listdir(out):
        if fn.startswith('미리보기_'): os.remove(os.path.join(out, fn))
    LIM = 0x25C01FE0; frame = 0x06005E00; mem.w32(frame, LIM)
    ok = 0; shot = 0
    # 12-10 하스피 «흉내기 몇 시간씩»: 기본은 대표만(SDAIF 3·ACT 3·미카 0x505E), 전체는 VSUB_FULL=1
    keys = sorted(subs)
    if not os.environ.get('VSUB_FULL'):
        sd = [v for v in keys if v < 0x100][:3]; ac = [v for v in keys if v >= 0x100][:3]
        keys = sd + ac + ([0x505E] if 0x505E in subs and 0x505E not in ac else [])
    for v in keys:
        start_clock = 1000
        at = lambda f: (mem.w32(lab['vclock'], start_clock + f) if v < 0x100 else mem.w32(ACNT, ALEAD + (f * 400 + 2) // 3))
        mem.w32(lab['vclock'], start_clock); play(mem, v, 0); run_once(mem, lab, frame)
        play(mem, v, 1)
        if v >= 0x100:                               # 12-10 3차: 풀기 시작 전(ACNT 0)엔 안 찍음
            assert run_once(mem, lab, frame) == [], 'ACT 풀기 전인데 찍음'
            mem.w32(ACNT, 0x10)
        run_once(mem, lab, frame)                    # 시작 감지 + 자료 검사
        if v < 0x100:
            assert mem.r32(lab['vars'] + 16) == 1, '자료 검사 실패'
        for s, e, t in sorted(subs[v]):
            at((s + e) // 2)
            cmds = run_once(mem, lab, frame)
            lines, box = layout(t, cellof)
            need = sum(1 for _, _, cc in lines for x in cc if x != SP) + 1
            assert len(cmds) == need, (t, len(cmds), need)
            ok += 1
            if shot < 60:
                render(cmds, font).resize((640, 448), Image.NEAREST).save(os.path.join(out, '미리보기_%02X_%03d.png' % (v, shot)))
                shot += 1
        if v >= 0x100 and subs[v]:
            # 12-10 3차: 깃발 아래 4비트·벽시계와 상관없이 ACNT 로만 — 깃발 0·시계 크게 바뀌어도 같은 자막
            s0, e0, t0 = sorted(subs[v])[0]
            at((s0 + e0) // 2); n_on = len(run_once(mem, lab, frame))
            mem.w32(ACTF, (v >> 14) << 8); mem.w32(lab['vclock'], 77777)
            for _ in range(5): assert len(run_once(mem, lab, frame)) == n_on, '깃발 0·시계 바뀜에 자막 바뀜'
            mem.w32(ACTF, (v >> 14) << 8 | 4)
            # 소리 끝(ACNT ≥ 길이+ALEAD, 게임은 끝 뒤에도 0 채우며 늘림) → 안 찍음 (u1210g s2: 0x1229F > 0xF476)
            mem.w32(ACNT, mem.r32(ALEN) + ALEAD); assert run_once(mem, lab, frame) == [], '소리 끝났는데 찍음'
            mem.w32(ACNT, mem.r32(ALEN) + ALEAD + 0x3000); assert run_once(mem, lab, frame) == [], '소리 끝났는데 찍음(2)'
            # 같은 줄 다시 재생 = 게임이 ACNT 0 부터 → 처음 자막
            mem.w32(ACNT, ALEAD + (s0 * 400 + 2) // 3 + 1)
            assert len(run_once(mem, lab, frame)) == n_on, '다시 재생에 첫 자막 안 나옴'
        at(60 * 900)
        if v >= 0x100: mem.w32(ALEN, 0x7FFFFFF)
        assert run_once(mem, lab, frame) == []
        play(mem, v, 0); run_once(mem, lab, frame)
        assert run_once(mem, lab, frame) == []
    # ACT: 표에 없는 줄·SDAIF 가 재생 중이면 SDAIF 우선
    play(mem, 1 * 0x4000 + 1, 1); run_once(mem, lab, frame); assert run_once(mem, lab, frame) == []
    mem.w32(ACTF, 0x0104); mem.w32(ACTS, 1); mem.w32(PLAYING, 0); mem.w32(VOICE, 0)
    mem.w32(ACTF, 0x10)                                     # ACT 끔(바이트 0) → 바로 SDAIF 길
    # 표에 없는 음성
    mem.w32(VOICE, 3); mem.w32(PLAYING, 1); run_once(mem, lab, frame)
    assert run_once(mem, lab, frame) == []
    # 자료 깨짐(동영상이 덮었다 치고): 합 어긋남 → 안 찍음
    v = sorted(subs)[0]; s, e, t = sorted(subs[v])[0]
    mem.w32(PLAYING, 0); run_once(mem, lab, frame)
    keep = mem.r32(LOW + 40); mem.w32(LOW + 40, keep ^ 0x00010000)
    mem.w32(VOICE, v); mem.w32(PLAYING, 1); mem.w32(lab['vclock'], 5000); run_once(mem, lab, frame)
    assert mem.r32(lab['vars'] + 16) == 0
    mem.w32(lab['vclock'], 5000 + (s + e) // 2); assert run_once(mem, lab, frame) == []
    mem.w32(LOW + 40, keep); mem.w32(PLAYING, 0); run_once(mem, lab, frame)
    # 한도: R4 가 한도 바로 앞
    mem.w32(PLAYING, 1); mem.w32(lab['vclock'], 9000); run_once(mem, lab, frame)
    mem.w32(lab['vclock'], 9000 + (s + e) // 2)
    for i in range(LIM - 64, LIM + 64, 4): mem.w32(i, 0)
    regs = [0] * 16; regs[4] = LIM - 64; regs[14] = frame; regs[15] = 0x06005F00
    sh2sim.run(mem, lab['entry'], regs, stop=0xDEAD0000)
    assert mem.r16(LIM - 64) == 4 and mem.r16(LIM - 32 + 4) == 0x08C8 and mem.r16(LIM) == 0x8000, '한도 처리'
    assert all(mem.r32(i) == 0 for i in range(LIM + 4, LIM + 64, 4)), '한도 밖 씀'
    print('흉내기 검사 통과: 자막 %d줄 · 미리보기 work/vsub/' % ok)


def play(mem, v, on):
    """음성 v 재생 흉내: v ≥ 0x100 = ACT 열쇠(ACT×0x4000+섹터) → ACT 깃발·시작 섹터, 아니면 SDAIF"""
    if v >= 0x100:
        mem.w32(PLAYING, 0); mem.w32(VOICE, 0x9D)
        mem.w32(ACTF, (v >> 14) << 8 | (0x04 if on else 0)); mem.w32(ACTS, v & 0x3FFF)
        mem.w32(ACNT, 0); mem.w32(ALEN, 0x00FFFFFF if on else 0)          # 12-10 3차: 재생 함수가 ACNT 0·길이 씀
        if not on: mem.w32(ACTF, 0x10)
    else:
        mem.w32(ACTF, 0x10); mem.w32(ACTS, 0)
        mem.w32(PLAYING, on); mem.w32(VOICE, v)


def run_once(mem, lab, frame):
    buf = 0x25C00800
    for i in range(0, 0x1800, 4):
        mem.w32(buf + i, 0)
    regs = [0] * 16; regs[4] = buf; regs[14] = frame; regs[15] = 0x06005F00
    regs[8:14] = [0x88, 0x99, 0xAA, 0xBB, 0x12345678, frame]
    r, n = sh2sim.run(mem, lab['entry'], regs, stop=0xDEAD0000)
    assert r[8:14] == [0x88, 0x99, 0xAA, 0xBB, 0x12345678, frame] and r[15] == 0x06005F00, '레지스터 보존'
    cmds = []; a = buf
    while mem.r16(a) != 0x8000:
        cmds.append([mem.r16(a + 2 * k) for k in range(16)]); a += 32
        assert a < 0x25C01FE0 + 32
    return cmds


def render(cmds, font):
    from PIL import Image
    im = Image.new('RGB', (320, 224), (40, 70, 110))
    px = im.load()
    for c in cmds:
        if c[0] == 4:
            xs = [c[6], c[8], c[10], c[12]]; ys = [c[7], c[9], c[11], c[13]]
            for y in range(min(ys), max(ys) + 1):
                for x in range(min(xs), max(xs) + 1):
                    if 0 <= x < 320 and 0 <= y < 224: px[x, y] = (0, 0, 0)
        else:
            assert c[2] == 0x08C8 and c[5] == 0x020E
            t = (c[4] - 0x1000) // 14; bit = (c[3] & 0xF) >> 2
            for y in range(14):
                for x in range(16):
                    o = t * 0x70 + y * 8 + x // 2
                    sh = (4 if x % 2 == 0 else 0) + bit
                    if font[o] >> sh & 1:
                        X, Y = c[6] + x, c[7] + y
                        if 0 <= X < 320 and 0 <= Y < 224: px[X, Y] = (255, 255, 255)
    return im


if __name__ == '__main__' and sys.argv[1:2] == ['test']:
    test()
if __name__ == '__main__' and sys.argv[1:2] == ['tsv']:
    sys.stdout.reconfigure(encoding='utf-8')
    make_tsv()
