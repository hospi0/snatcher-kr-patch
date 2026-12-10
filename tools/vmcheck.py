import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vm, vmtest
sys.stdout.reconfigure(encoding='utf-8')
def run(i, verbose=False):
    e, h0, h1 = vmtest.entry(i); c = e[4:4 + h0]; P = vm.Parser(c, vmtest.M)
    P.program()
    cov = sorted(P.cov); gaps = []; over = []; x = 0
    for a, b in cov:
        if a > x: gaps.append((x, a))
        if a < x: over.append((a, x))
        x = max(x, b)
    if x < len(c): gaps.append((x, len(c)))
    return P, c, gaps, over
if __name__ == '__main__':
    bad = 0; tot = 0; gapt = 0
    for i in range(21, 59):
        try:
            P, c, gaps, over = run(i)
        except Exception as ex:
            print(i, '오류', ex); bad += 1; continue
        g = sum(b - a for a, b in gaps); gapt += g; tot += len(P.refs)
        print(i, 'refs', len(P.refs), '빈틈', len(gaps), g, 'B', '겹침', len(over), '먼', len(P.far), ' '.join('%X-%X' % x for x in gaps[:4]))
    print('실패', bad, 'refs', tot, '빈틈 합', gapt)
