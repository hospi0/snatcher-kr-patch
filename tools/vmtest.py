# 대사 항목 21~58 전부 VM 문법으로 걸어 보기 + 참조 통계
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vm
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = open(os.path.join(R, 'work/iso/DATA.BIN'), 'rb').read(); M = open(os.path.join(R, 'work/iso/MAIN_L.BIN'), 'rb').read()
def entry(i):
    sec, sz = struct.unpack_from('>HH', M, 0x362F4 + i * 4); e = D[sec * 2048:sec * 2048 + sz * 2]
    h0, h1 = struct.unpack_from('>HH', e, 0); return e, h0, h1
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    tot = 0; kinds = {}; bad = 0
    for i in range(21, 59):
        e, h0, h1 = entry(i)
        P = vm.Parser(e[4:4 + h0], M)
        try:
            r = P.program(); tot += len(r)
            for _, _, k in r: kinds[k] = kinds.get(k, 0) + 1
        except Exception as ex:
            bad += 1; print(i, '오류', ex)
    print('참조', tot, kinds, '실패 항목', bad)
