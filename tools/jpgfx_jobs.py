import numpy as np
# -*- coding: utf-8 -*-
r"""일본어 그림 글자 작업 목록 (tools/jpgfx.py) — 2026-12-07
  n 항목 · f 장면 · box 상자(화면 좌표 x0,y0,x1,y1) · 지우기: bg(바탕 번호들, 그 밖 = 글자) / col(글자 번호) / sel(색 함수) · keep 지우지 않을 상자 · grow 넓힘
  fill: flat(바탕 한 색) / inpaint(둘레 번지기) / clear(투명 0) · lines [(한글, x, y, 잉크 높이, {font, align, v(세로)…})]
  fg 속 색(RGB 또는 (위, 아래) 그라데이션) · ol (두께, 색) · sh (dx, dy, 색) · view 미리보기 범위
"""
lum = lambda c: c[..., 0] * 0.3 + c[..., 1] * 0.59 + c[..., 2] * 0.11

def date_bmp(rows):
    """신문 날짜 「12.22(목)」 — 숫자·괄호는 원본 그림(5줄), 목은 Galmuri7(7줄, 6줄이면 ㅗ 기둥 뺌)"""
    G = {'1': [".##", "###", ".##", ".##", ".##"], '2': ["###.", "..##", ".##.", "##..", "####"],
         '.': ["..", "..", "..", "..", "##"], '(': [".##", "##.", "##.", "##.", ".##"], ')': ["##.", ".##", ".##", ".##", "##."]}
    mok = [".#####.", ".#...#.", ".#####.", "...#...", "#######", ".#####.", ".....#."]
    if rows == 6: mok = mok[:3] + mok[4:]
    top = 1 if rows == 7 else 0
    parts = []
    for c in '12.22(목)':
        g = mok if c == '목' else G[c]; t = 0 if c == '목' else top
        a = np.zeros((rows, len(g[0]))); a[t:t + len(g)] = [[ch == '#' for ch in r] for r in g]; parts.append(a)
        parts.append(np.zeros((rows, 2 if c in '2.' and c != '(' else 1)))
    return np.hstack(parts[:-1])


JOBS = [
    # 비디오폰 «없는 번호» — 흰 글자 + 오른쪽 아래 짙은 그림자, 파란 판
    dict(n=237, f=12, box=(8, 25, 144, 40), bg=[210], fill='flat', bgidx=210, fg=(248, 248, 248), sh=(1, 1, (16, 8, 40)),
         lines=[('없는 번호입니다.', 76, 27, 10, {'align': 'c'})], view=(0, 16, 152, 112)),
    # 비디오폰 «영상 신호 없음»
    dict(n=238, f=4, box=(14, 42, 138, 67), bg=[30], fill='flat', bgidx=30, fg=(248, 248, 248), sh=(1, 1, (16, 8, 40)),
         lines=[('영상 신호가 전송되지', 16, 44, 10), ('않고 있습니다.', 16, 56, 10)], view=(0, 16, 152, 112)),
    # 부재중 화면 — 노랑→주황 속 + 빨강 테두리, 투명 바탕
    dict(n=252, f=1, box=(24, 48, 146, 80), sel=lambda c: c.sum(-1) > 0, fill='clear', font='H',
         fg=(248, 200, 0), ol=(1, (248, 0, 0)), lines=[('집에 없어요~', 26, 50, 12, {'font': 'B11', 'wide': {'xs': 1.4, 'bold': 0, 'track': 2, 'space': 6}})], view=(0, 44, 280, 82)),
    dict(n=252, f=2, box=(0, 48, 138, 80), sel=lambda c: c.sum(-1) > 0, fill='clear', font='H',
         fg=(248, 200, 0), ol=(1, (248, 0, 0)), lines=[('옵션 메뉴에서', 1, 49, 9, {'font': 'B9', 'wide': {'xs': 2, 'bold': 0, 'track': 3, 'space': 8}})], view=(0, 44, 280, 82)),
    # 외출 중
    dict(n=261, f=19, box=(72, 32, 181, 40), bg=[121], fill='under', overlay=[6, 7], font='B7', fg=(168, 248, 248),
         lines=[('지금 외출 중입니다', 73, 32, 8, {'track': 1})], view=(32, 16, 192, 112)),
    # JUNKER 모집 포스터 — 빨강 글자(+짙은 빨강 그림자), 건물 사진 위
    dict(n=489, f=0, box=(68, 26, 125, 57), col=[13, 35, 11, 12, 18, 28], grow=1, fill='inpaint', font='B9', fg=(248, 0, 0), ol=(1, (120, 24, 0)),
         lines=[('당신도', 97, 27, 9, {'align': 'c'}), ('JUNKER가', 97, 37, 9, {'align': 'c'}), ('되어 보세요!', 97, 47, 9, {'align': 'c'})],
         view=(60, 16, 180, 80)),
    # 장난 사진 — 고양이
    dict(n=250, f=1, box=(4, 52, 148, 93), sel=lambda c: (c[..., 0] > c[..., 1] + 50) & (c[..., 2] > c[..., 1] + 20), grow=1, fill='inpaint', fg=(192, 0, 96),
         lines=[('젤리 발로는 키보드를', 7, 55, 9), ('못 친다고 삐치는', 21, 68, 9), ('아라키 씨（근사치）', 21, 81, 9)], view=(0, 0, 160, 96)),
    # 장난 사진 — 愛をください (손글씨)
    dict(n=250, f=2, box=(57, 3, 101, 43), sel=lambda c: lum(c) < 238, fill='flat', bgidx=255, font='P', bold=2, fg=(56, 56, 56),
         lines=[('사랑', 59, 5, 17), ('을', 93, 17, 9), ('주세요', 61, 29, 11)], view=(0, 0, 160, 96)),
    # 猫好き (세로 붓글씨)
    dict(n=253, f=8, box=(117, 8, 146, 74), sel=lambda c: lum(c) < 150, fill='inpaint', font='H', fg=(32, 64, 32),
         lines=[('냥이좋아', 131, 10, 12, {'align': 'c', 'v': True, 'vgap': 3})], view=(0, 0, 160, 96)),
    # いませんよ。
    dict(n=253, f=18, box=(6, 3, 146, 32), sel=lambda c: c[..., 2] - c[..., 0] > 12, fill='flat', bgidx=255, font='J',
         fg=(40, 192, 248), lines=[('없는데요.', 76, 4, 19, {'align': 'c', 'track': 3})], view=(0, 0, 160, 96)),
    # 소지품 메모 家を捜せ!?
    dict(n=362, f=5, box=(6, 15, 42, 32), sel=lambda c: lum(c) < 70, fill='inpaint', font='B9', fg=(8, 8, 8),
         lines=[('집을 뒤져', 23, 19, 9, {'align': 'c', 'track': -2})], view=(0, 0, 64, 48)),
    # 12-10 하스피 스테이트(work/states/user_1210j): 실제 화면 메모 = 361 f5 (64×48 한 장, 팔레트 뱅크 1) — 조사 목록에 없던 묶음
    dict(n=361, f=5, bank=1, box=(6, 15, 42, 32), sel=lambda c: lum(c) < 70, fill='inpaint', font='B9', fg=(8, 8, 8),
         lines=[('집을 뒤져', 23, 19, 9, {'align': 'c', 'track': -2})], view=(0, 0, 64, 48)),
    dict(n=366, f=2, box=(6, 15, 42, 32), sel=lambda c: lum(c) < 70, fill='inpaint', font='B9', fg=(8, 8, 8),
         lines=[('집을 뒤져', 23, 19, 9, {'align': 'c', 'track': -2})], view=(0, 0, 64, 48)),
    # 같은 메모의 다른 묶음 사본(12-10 하스피 스샷 «분명히 한글화한거 아니냐» — 362 만 했었음): 363 f5·364 f15·365 f7
    dict(n=363, f=5, box=(6, 15, 42, 32), sel=lambda c: lum(c) < 70, fill='inpaint', font='B9', fg=(8, 8, 8),
         lines=[('집을 뒤져', 23, 19, 9, {'align': 'c', 'track': -2})], view=(0, 0, 64, 48)),
    dict(n=364, f=15, box=(6, 15, 42, 32), sel=lambda c: lum(c) < 70, fill='inpaint', font='B9', fg=(8, 8, 8),
         lines=[('집을 뒤져', 23, 19, 9, {'align': 'c', 'track': -2})], view=(0, 0, 64, 48)),
    dict(n=365, f=7, box=(6, 15, 42, 32), sel=lambda c: lum(c) < 70, fill='inpaint', font='B9', fg=(8, 8, 8),
         lines=[('집을 뒤져', 23, 19, 9, {'align': 'c', 'track': -2})], view=(0, 0, 64, 48)),
    # 신문 (毎朝新聞) — 짙은 글자, 미색 종이
    dict(n=375, f=0, box=(245, 99, 260, 189), fill='flat', font='GX', fg=(248, 248, 248),
         lines=[('잔해에서침략자?', 252, 100, 10, {'align': 'c', 'v': True, 'vgap': 1.2})], view=(60, 64, 300, 192), bgdark=True),
    dict(n=375, f=0, box=(230, 102, 242, 187), bg=[150], fill='flat', bgidx=150, font='GX', fg=(40, 40, 40),
         lines=[('의문의바이오로이드', 236, 104, 8, {'align': 'c', 'v': True, 'vgap': 1})], view=(60, 64, 300, 192)),
    dict(n=375, f=0, box=(260, 85, 268, 175), bg=[150], fill='flat', bgidx=150, font='GX', fg=(40, 40, 40),
         lines=[('롯코산AMM400추락', 264, 87, 7, {'align': 'c', 'v': True, 'vgap': 0.5})],
         view=(60, 64, 300, 192)),
    dict(n=375, f=0, box=(273, 81, 288, 134), bg=[150], fill='flat', bgidx=150, font='M', fg=(56, 56, 56),
         lines=[('매조신문', 280, 83, 10, {'align': 'c', 'v': True, 'vgap': 2.5})], view=(60, 64, 300, 192)),
    dict(n=375, f=0, box=(68, 81, 104, 90), bg=[150], fill='flat', bgidx=150, font='GX', fg=(40, 40, 40),
         lines=[('롯코산 위', 69, 82, 7)], view=(60, 64, 300, 192)),
    # 신문 (ネオポート新聞)
    dict(n=375, f=1, box=(236, 35, 249, 90), bg=[150], fill='flat', bgidx=150, font='GX', fg=(56, 56, 56),
         lines=[('네오', 242, 36, 6, {'align': 'c'}), ('포트신문', 242, 45, 10, {'align': 'c', 'v': True, 'vgap': 1.5})], view=(20, 24, 260, 152)),
    dict(n=375, f=1, box=(43, 43, 56, 99), bg=[150], fill='flat', bgidx=150, font='GX', fg=(56, 56, 56),
         lines=[('33', 49, 44, 7, {'align': 'c'}), ('구폭동발생', 49, 53, 8, {'align': 'c', 'v': True, 'vgap': 1})], view=(20, 24, 260, 152)),
    dict(n=375, f=1, box=(88, 105, 101, 152), bg=[150], fill='flat', bgidx=150, font='GX', fg=(56, 56, 56),
         lines=[('신형전쟁', 94, 107, 9, {'align': 'c', 'v': True, 'vgap': 2})], view=(20, 24, 260, 152)),
    dict(n=375, f=1, box=(108, 122, 220, 138), bg=[150], fill='flat', bgidx=150, font='GX', fg=(56, 56, 56),
         lines=[('의문의 바이오로이드!', 165, 124, 11, {'align': 'c'})], view=(20, 24, 260, 152)),
]
