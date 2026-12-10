# -*- coding: utf-8 -*-
r"""스내처 대사 스크립트 VM 문법 (2026-12-06, MAIN_L 역어셈으로 확정)
  실행기 0x060C06A0: 절차 = 09 + blk (코드 = 절차들의 나열, 이동·호출 대상 = 절차 머리 09). PC = 0x060FC8B0(코드 기준 0x060FB460 에서의 오프셋).
  블록(blk)  = 길이 L(1바이트, L>0xBF 면 ((L-0xC0)<<8)|다음 바이트) + 문장들 L 바이트            — 0x060C0908(건너뛰기)
  피연산자(E) — 0x060C0C78(평가) / 0x060C1350(건너뛰기):
    00~7F xx       문자열 참조 v=(b<<8|xx) → 풀 위치 2v−1(그 바이트 0 이면 2v)       ← 번역 대상
    80~9F xx xx    변수 · A0~BF xx 즉값 · C0~CF xx 내장 함수(번호 12비트, 인자 E×argc, 표 0x060E4FA8 8 B)
    D0~DF          작은 즉값 · E0 +1 · E1 +2 · E2 +4 · E3 +2 · E4 +4 · E5 0 · E6 +1 · E7 +1 · E8 +2 · E9 +3 · EA +2 · EB +3
    EC +2 · ED +3 · EE +3 · EF +4 · F0 +3 · F1 E · F2~F6 E E · F7 len(E…) · F8~FD E E · FE/FF len(E…)
  문장 — 0x060C3DD0:
    00~1F / 20~3F / 40~5F : (n+1)×변수 3B          60~7F : (n+1)×(E blk) + blk(else)
    80~9F : E + (n+1)×case   case = len(값 E…) + blk (len 0 = default)
    A0~AF : 변수 3B + (n+2)×(1B + blk)            B0~BF : (n+2)×(1B + blk)
    C0~CF xx : 내장 함수 호출(인자 E×argc)       D0~DF : (n+1)×변수 3B + E
    E0~E3 : 호출 (2|3B: b&1 이면 3) + (b&2 이면 2B)  E4~E7 : 이동 2|3B    E8 : 0   E9 : blk   EA : 0   EB : blk   EC : 0
    ED : 문자열 2B(디버그 출력 0x060B904C)          EE : 개수 1B + 개수×3B + E
    FB : E + blk   FC : len((E blk)…)   FD : len(E case…)   FE : len(변수 3B (1B blk)…)   FF : len((1B blk)…)
"""
import struct

ARGC = None


def argc_table(main):
    global ARGC
    if ARGC is None:
        ARGC = [struct.unpack_from('>H', main, 0x34FA8 + i * 8 + 6)[0] for i in range(20)]
    return ARGC


class Parser:
    def __init__(self, code, main):
        self.c = code
        self.argc = argc_table(main)
        self.refs = []          # (코드 안 위치, v, 종류)
        self.todo = []          # (종류, 대상) 이 파일 안
        self.far = []           # (종류, 파일, 대상) 다른 파일

    def target(self, q, far, kind):
        """0x060C07C0: 가까이 = 2B 상대(대상 = q + v), 멀리 = 파일 1B + 2B(대상 = q+1+v, 파일 FF = 이 파일)"""
        if far:
            f = self.c[q]
            if f == 0xFF:
                t = (None, q + 1 + struct.unpack_from('>h', self.c, q + 1)[0])
            else:                                        # 다른 파일 = 절대 위치
                t = (f, struct.unpack_from('>H', self.c, q + 1)[0])
        else:
            t = (None, q + struct.unpack_from('>h', self.c, q)[0])
        if t[0] is None:
            self.todo.append((kind, t[1]))
        else:
            self.far.append((kind, t[0], t[1]))

    def length(self, p):
        L = self.c[p]
        if L > 0xBF:
            return ((L - 0xC0) << 8) | self.c[p + 1], p + 2
        return L, p + 1

    def blk(self, p):
        L, q = self.length(p)
        end = q + L
        last = None
        while q < end:
            last = q
            q = self.stmt(q)
        if q != end:
            raise ValueError('블록 끝 어긋남 %X→%X (기대 %X)' % (p, q, end))
        self.lastjump = last is not None and 0xE4 <= self.c[last] <= 0xE7
        return end

    def lenlist(self, p, item):
        L, q = self.length(p)
        end = q + L
        while q < end:
            q = item(q)
        if q != end:
            raise ValueError('목록 끝 어긋남 %X' % p)
        return end

    def E(self, p, kind='E'):
        b = self.c[p]
        if b < 0x80:
            self.refs.append((p, (b << 8) | self.c[p + 1], kind))
            return p + 2
        if b < 0xA0:
            return p + 3
        if b < 0xC0:
            return p + 2
        if b < 0xD0:
            fid = ((b & 0xF) << 8) | self.c[p + 1]
            q = p + 2
            if fid >= len(self.argc):
                raise ValueError('내장 함수 번호 %d @%X' % (fid, p))
            for i in range(self.argc[fid]):
                q = self.E(q, 'F%d.%d' % (fid, i))
            return q
        if b < 0xE0:
            return p + 1
        add = {0xE0: 1, 0xE1: 2, 0xE2: 4, 0xE3: 2, 0xE4: 4, 0xE5: 0, 0xE6: 1, 0xE7: 1, 0xE8: 2, 0xE9: 3, 0xEA: 2,
               0xEB: 3, 0xEC: 2, 0xED: 3, 0xEE: 3, 0xEF: 4, 0xF0: 3}
        if b in add:
            return p + 1 + add[b]
        if b == 0xF1:
            return self.E(p + 1)
        if b in (0xF7, 0xFE, 0xFF):
            return self.lenlist(p + 1, self.E)
        return self.E(self.E(p + 1))                    # F2~F6, F8~FD 이항

    def case(self, p):
        p = self.lenlist(p, self.E)
        return self.blk(p)

    def stmt(self, p):
        b = self.c[p]; q = p + 1; n = b & 0x1F
        if b < 0x60:
            return q + 3 * (n + 1)
        if b < 0x80:
            for _ in range(n + 1):
                q = self.blk(self.E(q))
            return self.blk(q)
        if b < 0xA0:
            q = self.E(q)
            for _ in range(n + 1):
                q = self.case(q)
            return q
        n = b & 0xF
        if b < 0xB0:
            q += 3
            for _ in range(n + 2):
                q = self.blk(q + 1)
            return q
        if b < 0xC0:
            for _ in range(n + 2):
                q = self.blk(q + 1)
            return q
        if b < 0xD0:
            fid = (n << 8) | self.c[q]
            q += 1
            if fid >= len(self.argc):
                raise ValueError('내장 함수 번호 %d @%X' % (fid, p))
            for i in range(self.argc[fid]):
                q = self.E(q, 'F%d.%d' % (fid, i))
            return q
        if b < 0xE0:
            return self.E(q + 3 * (n + 1))
        if b <= 0xE3:
            self.target(q, b & 1, 'blk')
            return q + (3 if b & 1 else 2) + (2 if b & 2 else 0)
        if b <= 0xE7:
            self.target(q, b & 1, 'proc')
            return q + (3 if b & 1 else 2)
        if b in (0xE8, 0xEA, 0xEC):
            return q
        if b in (0xE9, 0xEB):
            return self.blk(q)
        if b == 0xED:
            self.refs.append((q, (self.c[q] << 8) | self.c[q + 1], 'ED'))
            return q + 2
        if b == 0xEE:
            k = self.c[q]
            return self.E(q + 1 + 3 * k)
        if b == 0xFB:
            return self.blk(self.E(q))
        if b == 0xFC:
            return self.lenlist(q, lambda r: self.blk(self.E(r)))
        if b == 0xFD:
            L, r = self.length(q)
            end = r + L
            r = self.E(r)
            while r < end:
                r = self.case(r)
            if r != end:
                raise ValueError('FD 끝 어긋남 %X' % p)
            return end
        if b == 0xFE:
            L, r = self.length(q)
            end = r + L
            r += 3
            while r < end:
                r = self.blk(r + 1)
            if r != end:
                raise ValueError('FE 끝 어긋남 %X' % p)
            return end
        if b == 0xFF:
            return self.lenlist(q, lambda r: self.blk(r + 1))
        raise ValueError('모르는 문장 %02X @%X' % (b, p))

    # ── 스레드 문장(T) — 0x060C2858 / 건너뛰기 0x060C2AC4 ──
    #   0A: 끝 · 09 blk · 그 밖: b [b&0x20: blk] 본문(b&0xF) [b&0x10: blk]
    #   본문 0:2 1:3 2:4 3:5 4~7·9~B:0 · 8: len(불투명, 0x060C2FB0) · C: len((E T)…) · D: len(E tcase…) tcase=len(E…)+T
    #   E: len(변수3B (1B T)…) · F: len((1B T)…)  (0x060C2E38 / 0x060C2F04)
    def T(self, p):
        b = self.c[p]; q = p + 1
        if b == 0x0A:
            return q
        if b == 0x09:
            return self.blk(q)
        if b & 0x20:
            q = self.blk(q)
        k = b & 0xF
        if k <= 3:
            self.target(q, k & 1, 'T')
            q += 2 + k
        elif k == 8:
            q = self.mlist(q)
        elif k == 0xC:
            q = self.lenlist(q, lambda r: self.T(self.E(r)))
        elif k == 0xD:
            L, r = self.length(q); end = r + L
            r = self.E(r)
            while r < end:
                r = self.T(self.lenlist(r, self.E))
            if r != end:
                raise ValueError('T-D 끝 어긋남 %X' % p)
            q = end
        elif k == 0xE:
            L, r = self.length(q); end = r + L
            r += 3
            while r < end:
                r = self.T(r + 1)
            if r != end:
                raise ValueError('T-E 끝 어긋남 %X' % p)
            q = end
        elif k == 0xF:
            L, r = self.length(q); end = r + L
            while r < end:
                r = self.T(r + 1)
            if r != end:
                raise ValueError('T-F 끝 어긋남 %X' % p)
            q = end
        if b & 0x10:
            q = self.blk(q)
        return q

    # ── 선택지 목록(M) — 0x060C32DC: len + 항목… / 항목 0x060C3358 ──
    #   00~7F xx: 선택지 문자열 + T  · 80~BF: (1×2B) + T  · F0~F3: (b&3+2)×2B + T · F8 n: n×2B + T
    #   C0~CF: if (n+1)×(E M) + M · D0~DF: E + (n+1)×mcase(len(E…)+M) · E0~E7: 변수3B + (n+2)×(1B M) · E8~EF: (n+2)×(1B M)
    #   F4~F7: 호출(2|3B + b&2 2B) · F9 FA: 0 · FB: E M · FC: len((E M)…) · FD: len(E mcase…) · FE: len(변수3B (1B M)…) · FF: len((1B M)…)
    def mlist(self, p):
        return self.lenlist(p, self.M)

    def mcase(self, p):
        return self.mlist(self.lenlist(p, self.E))

    def M(self, p):
        b = self.c[p]
        if b < 0x80:
            self.refs.append((p, (b << 8) | self.c[p + 1], 'M'))
            return self.T(p + 2)
        if b < 0xC0:
            return self.T(p + 2)
        q = p + 1
        if b < 0xD0:
            n = b & 0xF
            for _ in range(n + 1):
                q = self.mlist(self.E(q))
            return self.mlist(q)
        if b < 0xE0:
            n = b & 0xF
            q = self.E(q)
            for _ in range(n + 1):
                q = self.mcase(q)
            return q
        if b < 0xE8:
            q += 3
            for _ in range((b & 7) + 2):
                q = self.mlist(q + 1)
            return q
        if b < 0xF0:
            for _ in range((b & 7) + 2):
                q = self.mlist(q + 1)
            return q
        if b < 0xF4:
            return self.T(q + 2 * ((b & 3) + 2))
        if b < 0xF8:
            self.target(q, b & 1, 'mcall')
            return q + (3 if b & 1 else 2) + (2 if b & 2 else 0)
        if b == 0xF8:
            return self.T(q + 1 + 2 * self.c[q])
        if b in (0xF9, 0xFA):
            return q
        if b == 0xFB:
            return self.mlist(self.E(q))
        if b == 0xFC:
            return self.lenlist(q, lambda r: self.mlist(self.E(r)))
        L, r = self.length(q); end = r + L
        if b == 0xFD:
            r = self.E(r)
            while r < end:
                r = self.mcase(r)
        elif b == 0xFE:
            r += 3
            while r < end:
                r = self.mlist(r + 1)
        else:
            while r < end:
                r = self.mlist(r + 1)
        if r != end:
            raise ValueError('M-%02X 끝 어긋남 %X' % (b, p))
        return end

    def unit(self, kind, p):
        """한 단위를 걸어 끝 위치를 돌려줌. proc: 09 + 이어진 blk… / 그 밖 = T 줄(0A 에서 끝)"""
        if kind == 'proc_T':
            return [(p, self.T(p))]
        if kind in ('blk', 'proc_blk'):
            return [(p, self.blk(p))]
        if kind == 'mlist':
            return [(p, self.mlist(p))]
        if kind == 'mcall':            # 0x060C3B0C: 머리 00 → 목록 / 아니면 2B(값&0x3FFF) 뒤 목록
            return [(p, self.mlist(p + 1 if self.c[p] == 0 else p + 2))]
        if kind == 'T':
            return [(p, self.T(p))]
        # proc
        if self.c[p] == 0x09:
            q = self.blk(p + 1); out = [(p, q)]
        else:
            q = self.T(p); out = [(p, q)]
        return out

    def covered(self, p):
        for a, b in self.cov:
            if a <= p < b:
                return True
        return False

    def program(self, entries=(('proc', 0),)):
        """도달 가능한 곳만 걷기 + 이어짐(fall-through)을 따라감. 덮인 구간 self.cov."""
        self.cov = []; self.seen = set()
        self.todo = list(entries)
        return self.program_more()

    def program_more(self):
        seen = self.seen
        if not hasattr(self, 'guess'):
            self.guess = []     # 이어짐 추정 — 확실한 대상을 다 걷은 뒤에
        while self.todo or self.guess:
            kind, p = self.todo.pop() if self.todo else self.guess.pop()
            if (kind, p) in seen or p >= len(self.c) or p < 0:
                continue
            seen.add((kind, p))
            if self.covered(p):
                continue
            snap = (len(self.refs), len(self.todo), len(self.far), len(self.guess))
            try:
                units = self.unit(kind, p)
            except Exception:
                if kind in ('proc_blk', 'proc_T'):        # 이어짐 추정이 틀린 것 — 버림
                    del self.refs[snap[0]:]; del self.todo[snap[1]:]; del self.far[snap[2]:]; del self.guess[snap[3]:]
                    continue
                raise
            for a, b in units:
                self.cov.append((a, b))
                if kind in ('proc', 'proc_blk', 'proc_T') and b < len(self.c) and not self.covered(b):
                    # 이어 실행: 09 절차 뒤엔 다음 blk(또는 09), T 줄은 0A 가 아니면 다음 T
                    if self.c[a] == 0x09 or kind == 'proc_blk':
                        if not self.lastjump:
                            self.guess.append(('proc_blk', b))
                    elif self.c[b - 1] != 0x0A:
                        self.guess.append(('proc_T', b))
        return self.refs
