
import sys
sys.argv=['x']
exec(open('_analysis/re_f5.py',encoding='utf-8').read().split('def body(')[0])
for a0 in (0x024C5330,0x024C5370):
    print("=== %08X"%a0)
    for ins in md.disasm(IMG[a0-BASE:a0-BASE+0x40],a0):
        print("  %08X  %-8s %s"%(ins.address,ins.mnemonic,ins.op_str))
