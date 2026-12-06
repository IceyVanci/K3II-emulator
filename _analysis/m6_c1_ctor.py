import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True
print('=== 0x027951E0-0x027952B0（疑似构造/析构）===')
for i in md.disasm(img[0x027951E0-BASE:0x027952B0-BASE], 0x027951E0):
    if i.id == 0: continue
    print('  %08X  %-8s %s' % (i.address, i.mnemonic, i.op_str))
print()
def callers(target):
    out = []
    for o in range(0, len(img)-4, 4):
        w = int.from_bytes(img[o:o+4],'little')
        if (w & 0xFF000000) not in (0xEB000000, 0xEA000000): continue
        imm = w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        if ((BASE + o + 8) + (imm << 2)) & 0xFFFFFFFF == target: out.append(BASE+o)
    return out
for t in (0x02795204, 0x02795218, 0x0279522C):
    cs = callers(t)
    print('进入 %08X：%d 处 %s' % (t, len(cs), ' '.join('%08X'%c for c in cs[:8])))
print()
print('=== 0x02795764（上传包装）附近的调用者 ===')
for t in (0x02795764, 0x02795748, 0x0279571C, 0x027956F0):
    cs = callers(t)
    print('进入 %08X：%d 处 %s' % (t, len(cs), ' '.join('%08X'%c for c in cs[:8])))
