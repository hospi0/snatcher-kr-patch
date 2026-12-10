# 실패 지점 추적: python tools/vmtrace.py 항목번호
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vm, vmtest
sys.stdout.reconfigure(encoding='utf-8')
i = int(sys.argv[1]); e, h0, h1 = vmtest.entry(i); c = e[4:4 + h0]
log = []
for name in ('stmt', 'T', 'M', 'blk', 'E'):
    f = getattr(vm.Parser, name)
    def w(self, p, *a, _f=f, _n=name):
        log.append((_n, p)); r = _f(self, p, *a); return r
    setattr(vm.Parser, name, w)
P = vm.Parser(c, vmtest.M)
try:
    P.program()
except Exception as ex:
    print('오류', ex)
for n, p in log[-int(sys.argv[2]) if len(sys.argv) > 2 else -30:]:
    print('%-4s %5X  %s' % (n, p, c[p:p + 10].hex(' ')))
