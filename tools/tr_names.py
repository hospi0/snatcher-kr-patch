# -*- coding: utf-8 -*-
"""고유명사 표기 집계 (2026-12-07) — 원문 이름이 든 줄에서 번역의 가장 닮은 «낱말 통째»(조사 뗌)를 모아 변형 수를 보고
  python tools/tr_names.py → work/review/qa_이름표기.tsv"""
import collections, difflib, glob, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = {  # 원문: 기준 비교형(닮음 판정용 — 결정 아님)
 'ギリアン': '길리안', 'シード': '시드', 'カトリーヌ': '카트린', 'ギブスン': '깁슨', 'ジェミー': '제미', 'ジャン': '장', 'ハリー': '해리',
 'ベンソン': '벤슨', 'ナポレオン': '나폴레옹', 'ガウディ': '가우디', 'クィーン': '퀸', 'ミカ': '미카', 'ネオ・コウベ': '네오 코베',
 'ランナー': '러너', 'ブラスター': '블래스터', 'アリス': '앨리스', 'インセクター': '인섹터', 'ジョイ・ディビジョン': '조이 디비전',
 'イザベラ': '이자벨라', 'ベルベット': '벨벳', 'アルタミラ': '알타미라', 'イワン': '이반', 'ロドリゲス': '로드리게스', 'アウター・ヘブン': '아우터 헤븐',
 'フレディ': '프레디', 'ニールセン': '닐슨', 'ナビゲーター': '내비게이터', 'スノー・スギ': '스노 스기', 'スノースギ': '스노 스기', 'オウリン': '오우린',
 'リトル・ジョン': '리틀 존', 'リトルジョン': '리틀 존', 'アルファビル': '알파빌', 'トライサイクル': '트라이사이클', 'ランダム': '랜덤', 'ハジル': '하질',
 'ジャンカーズ・アイ': '정커스 아이', 'メタルギア': '메탈 기어', 'リキッド・スカイ': '리퀴드 스카이', 'リサ': '리사', 'チューブ・ライナー': '튜브 라이너',
 'シュルツ': '슐츠', 'デッカード': '데커드', 'キョウト': '쿄토', 'ルシファー': '루시퍼', 'チェルノートン': '체르노톤', 'コナミ': '코나미',
 'カノン': '카논', 'ゴエモン': '고에몬', 'モスクワ': '모스크바', 'ＪＵＮＫＥＲ': 'ＪＵＮＫＥＲ', 'スナッチャー': '스내처', 'ネオ・コウベ・シティ': '네오 코베 시티',
 'シティ': '시티', 'バウンティ・ハンター': '바운티 헌터', 'ナターシャ': '나타샤', 'エリジャ': '엘리자', 'ルビー': '루비', 'ジョーダン': '조던',
 'ベンジャミン': '벤저민', 'チェン': '첸', 'ミハイル': '미하일', 'ロック': '록', 'カルテ': '카르테', 'サミット': '서밋', 'メタル': '메탈',
 'リナ': '리나', 'キャサリン': '캐서린', 'ヘブン': '헤븐', 'クレジット': '크레딧', 'エル': '엘',
}
JOSA = re.compile(r'(?:이라는|이라고|이라면|이랑|이에요|이었다|이지만|에게서|에게|한테|께서|으로|이나|이야|이여|씨|군|님|에서|이|가|을|를|은|는|의|와|과|도|만|로|야|여|에|아|나|랑)$')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    rows = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'my files', 'Download', '*.tsv'))):
        for l in open(p, encoding='utf-8-sig').read().splitlines()[1:]:
            f = l.split('\t')
            if len(f) == 4: rows.append(f)
    out = []
    for jn, ref in sorted(NAMES.items(), key=lambda x: -len(x[0])):
        var = collections.Counter(); ex = collections.defaultdict(list); n = 0
        nref = ref.replace(' ', '')
        for no, pos, jp, ko in rows:
            if jn not in re.sub(r'＠.', '', jp): continue
            n += 1
            toks = re.findall(r'[가-힣Ａ-Ｚ]+(?:[ ·・][가-힣]+)?', re.sub(r'＠.', '', ko)) if ' ' in ref else re.findall(r'[가-힣Ａ-Ｚ]+', re.sub(r'＠.', '', ko))
            best = None
            for t in toks:
                for cand in {t, JOSA.sub('', t)}:
                    r = difflib.SequenceMatcher(None, cand.replace(' ', '').replace('·', ''), nref).ratio()
                    if best is None or r > best[0] or (r == best[0] and len(cand) < len(best[1])): best = (r, cand)
            k = best[1] if best and best[0] >= 0.5 else '(못 찾음)'
            var[k] += 1
            if len(ex[k]) < 3: ex[k].append(no)
        if n and len(var) > 1:
            out.append((jn, n, var.most_common(), {k: ex[k] for k in var}))
    with open(os.path.join(ROOT, 'work', 'review', 'qa_이름표기.tsv'), 'w', encoding='utf-8') as f:
        f.write('원문\t줄\t번역 변형(횟수)\t예 번호\n')
        for jn, n, v, e in out:
            f.write('%s\t%d\t%s\t%s\n' % (jn, n, ' / '.join('%s %d' % x for x in v), ' / '.join('%s:%s' % (k, ','.join(e[k])) for k, _ in v)))
    for jn, n, v, e in out: print(jn, n, v[:6])


if __name__ == '__main__':
    main()
