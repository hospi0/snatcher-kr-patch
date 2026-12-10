# -*- coding: utf-8 -*-
r"""병합된 최종 번역 재점검 (2026-12-08 하스피 «번역 다시 점검해 용어 명사 말투 토큰 등») — 보고만(고치지 않음)
  입력: work/text/jp.tsv · work/tr/ko.tsv(tr_merge 결과) · 화자 = 대사 명령 C0 01 A0 xx vvvv 의 xx(이름표 번호)
  공용 검사기 arcana-kr-patch/tools/qa_common.py 재사용 + 화자별 말투(원문 존대 대비)·이름 고정 표기·숫자·물음표
  python tools/tr_audit.py → work/review/audit/qa_*.tsv + 요약
"""
import collections, os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, '..', 'arcana-kr-patch', 'tools'))
import qa_common as Q
OUT = os.path.join(ROOT, 'work', 'review', 'audit')

JP_POL = re.compile(r'(です|ます|ません|ました|でした|でしょう|ましょう|ください|下さい|ございます|ございません|ませんか|でしょうか|ですか|ますか|ますね|ですね|ですよ|ますよ|ですが|ますが)[よねかなぁ]*[。、！？・ー～…」』\s]*$')
KO_END = re.compile(r'([가-힣]+)[ 　]*[。．！？・～…」』）\s]*$')


def jb(ch):
    n = ord(ch) - 0xAC00
    return n % 28 if 0 <= n < 11172 else -1


def polite(w):
    """문장 끝 낱말이 존댓말인가 — 요·죠·ㅂ니다·ㅂ니까·ㅂ시다·시오"""
    if w.endswith(('요', '죠', '시오', '소서')): return True
    if len(w) >= 3 and w[-2:] in ('니다', '니까', '시다') and jb(w[-3]) == 17: return True     # 17 = ㅂ받침
    return False


def load():
    jp = {}; kind = {}
    for l in open(os.path.join(ROOT, 'work', 'text', 'jp.tsv'), encoding='utf-8').read().splitlines()[1:]:
        f = l.split('\t'); jp[f[0]] = f[3]; kind[f[0]] = f[2]
    ko = dict(l.split('\t', 1) for l in open(os.path.join(ROOT, 'work', 'tr', 'ko.tsv'), encoding='utf-8').read().splitlines()[1:])
    inp = set(open(os.path.join(ROOT, 'work', 'text', 'input_ids.txt'), encoding='utf-8').read().split())
    return jp, ko, kind, inp


IDS = set()


def speakers():
    """id → 화자 이름(원문 이름표, 여러 화자면 다수)"""
    import vmtest, textbuild
    main = vmtest.M
    rows = textbuild.name_rows(main)
    nm = [re.sub(r'＠.', '', n) for p, o, n in rows]
    sp = collections.defaultdict(collections.Counter); codes = {}
    for l in open(os.path.join(ROOT, 'work', 'text', 'refs.tsv'), encoding='utf-8').read().splitlines()[1:]:
        i, pos, v, k = l.split('\t'); i = int(i); pos = int(pos, 16)
        if i not in codes:
            e, h0, h1 = vmtest.entry(i); codes[i] = e[4:4 + h0]
        b = codes[i]
        if b[pos - 4:pos - 1] == bytes([0xC0, 1, 0xA0]):
            x = b[pos - 1]
            for o in (2 * int(v, 16) - 1, 2 * int(v, 16)):
                if '%d_%04X' % (i, o) in IDS: sp['%d_%04X' % (i, o)][nm[x] if x < len(nm) else '#%d' % x] += 1; break
    return {k: c.most_common(1)[0][0] for k, c in sp.items()}, nm


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    jp, ko, kind, inp = load(); IDS.update(jp)
    try:
        spk, nm = speakers()
    except Exception as ex:
        print('화자 못 뽑음:', ex); spk, nm = {}, []
    R = {i: (jp[i], ko[i]) for i in jp if i not in inp and not i.startswith('21_')}     # 21 = 디버그 장면 목록
    qa = Q.QA(R, r'＠.|￥|▽'); Q.NL = ('￥',)      # 줄 수는 tr_merge 넘침 검사에서
    res = {}
    res['토큰'] = qa.tokens()
    res['이름갈림'] = qa.names()
    res['용어갈림'] = qa.terms()
    res['조사'] = qa.josa()
    res['한자병기'] = qa.hanja_gloss()
    res['남은원문'] = qa.leftover()
    res['줄바꿈'] = qa.joints('￥')
    res['부호공백'] = qa.punct_space()

    # 이름 고정 표기(화자 이름표 기준): 원문에 이름이 있는데 번역에 그 표기가 없는 줄
    import textbuild
    miss = []
    for i, (j, k) in R.items():
        for src, std in textbuild.NAMES.items():
            if len(src) < 2 or src not in j: continue
            stem = std.split(' ')[0]
            if stem not in k.replace('　', ' '): miss.append((src, std, i, j, k))
    cnt = collections.Counter(m[0] for m in miss)
    res['이름표기_빠짐'] = [m[:3] + (m[3], m[4]) for m in miss]
    res['이름표기_빠짐_집계'] = [(s, textbuild.NAMES[s], c) for s, c in cnt.most_common()]

    # 조사 받침 — 이름 뒤 이/가·은/는·와/과·을/를·으로/로
    std = sorted({v for v in textbuild.NAMES.values() if re.fullmatch(r'[가-힣 ]+', v)}, key=len, reverse=True)
    pair = {'이': '가', '가': '이', '은': '는', '는': '은', '과': '와', '와': '과', '을': '를', '를': '을'}
    jb = []
    for i, (j, k) in R.items():
        for w in std:
            for m in re.finditer(re.escape(w) + r'(이|가|은|는|과|와|을|를|으로|로)(?=[ 　，．！？・…」』￥]|$)', k):
                b = Q.bat(w[-1]); s = m.group(1)
                if s in ('으로', '로'):
                    bad = (s == '으로') != (b == 1)       # ㄹ받침(2)은 로
                else:
                    bad = (s in '이은과을') != bool(b)
                if bad: jb.append((i, w + s, k))
    res['조사_이름뒤'] = jb

    # 말투: 화자별 존댓말/반말 + 원문 존대와 어긋난 줄
    tone = collections.defaultdict(lambda: [0, 0]); diff = []
    for i, (j, k) in R.items():
        s = spk.get(i)
        if not s or kind.get(i, '').split(',')[0] != 'F1': continue
        kk = re.sub(r'＠.', '', k).replace('￥', ' ').strip()
        jj = re.sub(r'＠.', '', j).replace('￥', '').strip()
        m = KO_END.search(kk)
        if not m: continue
        kp = polite(m.group(1))
        jpol = bool(JP_POL.search(jj))
        tone[s][0 if kp else 1] += 1
        if jpol != kp: diff.append((s, i, '원문 존대' if jpol else '원문 반말', '번역 존대' if kp else '번역 반말', jj, kk))
    dc = collections.Counter(d[0] for d in diff)
    res['말투_화자별'] = [(s, '존댓말 %d · 반말 %d' % tuple(v), '원문과 어긋남 %d' % dc[s]) for s, v in sorted(tone.items(), key=lambda x: -sum(x[1]))]
    res['말투_어긋남'] = sorted(diff)

    # 숫자·물음표
    num = []; q = []
    for i, (j, k) in R.items():
        dj = re.findall(r'[0-9０-９]+', re.sub(r'＠.', '', j)); dk = re.findall(r'[0-9０-９]+', k)
        z = lambda L: sorted(x.translate(str.maketrans('０１２３４５６７８９', '0123456789')) for x in L)
        if z(dj) != z(dk): num.append((i, ' '.join(dj), ' '.join(dk), j, k))
        if j.rstrip('」』）　').endswith(('？', '?')) and not re.search(r'[？?]', k): q.append((i, j, k))
    res['숫자'] = num; res['물음표_빠짐'] = q

    os.makedirs(OUT, exist_ok=True)
    n = Q.write(OUT, res)
    print('검사 줄 %d(입력 대조·디버그 제외) · 화자 붙은 id %d' % (len(R), len(spk)))
    for k, v in n.items(): print('  %s %d' % (k, v))


if __name__ == '__main__':
    main()
