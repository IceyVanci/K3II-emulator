import sys
sys.stdout.reconfigure(encoding='utf-8',errors='replace')
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
d=open('_analysis/p0_image.bin','rb').read(); BASE=0x02000000; N=len(d)
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
print('--- helper 族 0x0202C8C0..0x0202C920 逐条 ---')
for ins in md.disasm(d[0x0202C8C0-BASE:0x0202C920-BASE], 0x0202C8C0):
    print('  0x%08X  %-6s %s' % (ins.address,ins.mnemonic,ins.op_str))