import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True
def w32(a):
    return int.from_bytes(img[a-BASE:a-BASE+4],'little')
def enclosing(a, back=0x1800):
    for off in range(0, back, 4):
        p = a - off
        if p < BASE: break
        if (w32(p) & 0xFFFF0000) == 0xE92D0000:
            return p
    return None
def callers(target):
    out = []
    for o in range(0, len(img)-4, 4):
        w = int.from_bytes(img[o:o+4],'little')
        if (w & 0xFF000000) not in (0xEB000000, 0xEA000000): continue
        imm = w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        if ((BASE + o + 8) + (imm << 2)) & 0xFFFFFFFF == target: out.append(BASE+o)
    return out
for pc in (0x02754034, 0x02754CB8):
    f = enclosing(pc)
    print('%08X 所在函数起 %s' % (pc, ('%08X'%f) if f else '?'))
    if f:
        cs = callers(f)
        print('   进入 %08X：%d 处 %s' % (f, len(cs), ' '.join('%08X'%c for c in cs[:8])))
        for c in cs[:4]:
            g = enclosing(c)
            print('      %08X 在函数 %s 内' % (c, ('%08X'%g) if g else '?'))
print()
print('=== 0x02754020-0x02754050 反汇编 ===')
for i in md.disasm(img[0x02754020-BASE:0x02754050-BASE], 0x02754020):
    if i.id == 0: continue
    print('  %08X  %-8s %s' % (i.address, i.mnemonic, i.op_str))
