#!/bin/sh
# 사용: tools/dis2.sh 시작주소 개수 — 리터럴 값 풀어 보여 줌(MAIN_L.BIN)
python "$(dirname "$0")/sh2dis.py" MAIN_L.BIN 0x060B0000 "$1" "$2" | python -c "
import sys,ast,struct,re
d=open('work/iso/MAIN_L.BIN','rb').read();B=0x060B0000
for l in sys.stdin:
    t=ast.literal_eval(l.strip()); s=t[2]
    m=re.search(r'@0x([0-9A-F]+)',s)
    if m and 'MOV.L @(PC' in s: s+=' =%08X'%struct.unpack_from('>I',d,int(m.group(1),16)-B)[0]
    elif m and 'MOV.W @(PC' in s: s+=' =%04X'%struct.unpack_from('>H',d,int(m.group(1),16)-B)[0]
    print('%08X %04X  %s'%(t[0],t[1],s))"
