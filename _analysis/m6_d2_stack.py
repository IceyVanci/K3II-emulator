import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.skipdata = True
def callers(target):
    out = []
    for o in range(0, len(img)-4, 4):
        w = int.from_bytes(img[o:o+4],'little')
        if (w & 0xFF000000) not in (0xEB000000, 0xEA000000): continue
        imm = w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        if ((BASE + o + 8) + (imm << 2)) & 0xFFFFFFFF == target: out.append(BASE+o)
    return out
for t in (0x02752474, 0x02752498, 0x02752FB4, 0x027534DC):
    cs = callers(t)
    print('进入 %08X：%d 处 %s' % (t, len(cs), ' '.join('%08X'%c for c in cs[:10])))
print()
print('=== 0x02752430-0x027524C0 反汇编（commit 的调用现场）===')
for i in md.disasm(img[0x02752430-BASE:0x027524C0-BASE], 0x02752430):
    if i.id == 0: continue
    print('  %08X  %-8s %s' % (i.address, i.mnemonic, i.op_str))
print()
print('=== 帧信息 getter 0x024E2584..0x024E25AC ===')
for a0 in (0x024E2584, 0x024E258C, 0x024E2594, 0x024E259C, 0x024E25A4, 0x024E25AC):
    got = []
    for i in md.disasm(img[a0-BASE:a0-BASE+0x10], a0):
        if i.id == 0: break
        got.append('%s %s' % (i.mnemonic, i.op_str))
        if i.mnemonic in ('bx', 'pop') or i.mnemonic.startswith('b'): break
    print('  %08X: %s' % (a0, ' | '.join(got[:4])))
