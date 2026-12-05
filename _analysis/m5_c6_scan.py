# -*- coding: utf-8 -*-
# M5-C6：全镜像 PC 相对 ldr 扫描（谁用 0x4041E8D0 容量 / 层表 等常量）+ A9 是否写邮箱
import sys, os, struct, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
POOL = {0x024F3BD0: 'fp/capacity 0x4041E8D0', 0x024F3BB0: 'driver state 0x4041E878',
        0x024F3BF0: 'layer table 0x404A7900', 0x024F3C00: 'regs 0x20800620',
        0x024F3BFC: 'regs 0x20800404', 0x024F3BE0: 'regs 0x20800500',
        0x024F3C08: '0x4041E8D8', 0x024F3C04: '0x404A7980', 0x024F3C0C: '0x404A7820'}
users = collections.defaultdict(list)
n = len(img) - 4
for o in range(0, n, 4):
    w = int.from_bytes(img[o:o+4], 'little')
    if (w & 0x0F7F0000) != 0x051F0000:   # ldr Rd,[pc,#+/-imm12]
        continue
    pc = BASE + o + 8
    imm = w & 0xFFF
    off = imm if (w & 0x00800000) else -imm
    tgt = (pc + off) & 0xFFFFFFFF
    if tgt in POOL:
        users[tgt].append(pc - 8)
print('=== 常量池槽的使用点 ===')
for tgt, name in POOL.items():
    us = users.get(tgt, [])
    print('%-28s slot %08X : %d 处 %s' % (name, tgt, len(us), ' '.join('%08X'%u for u in us[:10])))
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ, UcError
from unicorn.arm_const import UC_ARM_REG_PC
import profiles
cpu, prof = profiles.build('P-cold')
mu = cpu.mu
mb_w = collections.Counter(); mb_r = collections.Counter()
def hw(uc,a,address,size,value,user):
    mb_w[(uc.reg_read(UC_ARM_REG_PC), address & ~0xFFF)] += 1
def hr(uc,a,address,size,value,user):
    mb_r[(uc.reg_read(UC_ARM_REG_PC), address & ~0xFFF)] += 1
mu.hook_add(UC_HOOK_MEM_WRITE, hw, None, 0xC0000000, 0xC0002FFF)
mu.hook_add(UC_HOOK_MEM_READ, hr, None, 0xC0000000, 0xC0002FFF)
st = cpu.run(entry=0x02000200, max_ins=4000000)
print('=== P-cold 对 0xC0000000-0xC0002FFF 的访问 ===')
print('  写: %d 次 / 读: %d 次' % (sum(mb_w.values()), sum(mb_r.values())))
for (pc, page), n2 in mb_w.most_common(6):
    print('   写 pc=%08X page=%08X n=%d' % (pc, page, n2))
for (pc, page), n2 in mb_r.most_common(6):
    print('   读 pc=%08X page=%08X n=%d' % (pc, page, n2))
print('  ins=%d stop=%s' % (cpu.ins, st.get('stop_reason')))
