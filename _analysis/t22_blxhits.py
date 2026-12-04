# -*- coding: utf-8 -*-
# T-22：在 0x02038738 的 blx 处抓现场：对象是谁、vtable 是什么、vtable[2] 是什么。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R2, UC_ARM_REG_LR, UC_ARM_REG_SP
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
WIN = (0xC0000000, 0xC0010000); DRAM = (0x40000000, 0x40C00000)
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ''; cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
core.uc.mem_write(DRAM[0], bytes(cpu.mu.mem_read(DRAM[0], DRAM[1]-DRAM[0])))
def u32(u, a):
    try: return int.from_bytes(bytes(u.mem_read(a & 0xFFFFFFFF, 4)), 'little')
    except Exception: return -1
recs = []
def on_blx(u, address, size, user):
    r4 = u.reg_read(UC_ARM_REG_R4); r5 = u.reg_read(UC_ARM_REG_R5)
    r2 = u.reg_read(UC_ARM_REG_R2)
    obj = u32(u, r4 + 4)
    vt = u32(u, obj) if obj > 0 else -1
    ent = u32(u, vt + 8) if vt > 0 else -1
    if len(recs) < 60:
        recs.append((u.reg_read(UC_ARM_REG_PC), r4, r5, obj, vt, ent, r2))
core.uc.hook_add(UC_HOOK_CODE, on_blx, begin=0x02038738, end=0x02038738)
core.uc.hook_add(UC_HOOK_CODE, on_blx, begin=0x0203874C, end=0x0203874C)
core.uc.hook_add(UC_HOOK_CODE, on_blx, begin=0x02038760, end=0x02038760)
for step in range(1, 200):
    r = core.run(max_ins=10000, timeout_s=10.0)
    if r['reason'] != 'count': break
print('第二核跑到约 %d 条，停止=%s pc=0x%08X' % (step*10000, r['reason'], r['pc']))
print('在这几个 blx 处命中 %d 次' % len(recs))
print('')
print('pc         r4          obj=[r4+4]  vtable       vtable[2]   r2(实际目标)  正常?')
for pc, r4, r5, obj, vt, ent, r2 in recs[:25]:
    ok = '是' if (0x02000000 <= (ent & 0xFFFFFFFF) < 0x03010000 or 0x00000000 <= (ent & 0xFFFFFFFF) < 0x00110000) else '**否**'
    print('0x%08X  0x%08X  0x%08X  0x%08X  0x%08X  0x%08X  %s' % (pc, r4, obj & 0xFFFFFFFF, vt & 0xFFFFFFFF, ent & 0xFFFFFFFF, r2 & 0xFFFFFFFF, ok))
print('')
bad = [r for r in recs if not (0x02000000 <= (r[5] & 0xFFFFFFFF) < 0x03010000 or 0x00000000 <= (r[5] & 0xFFFFFFFF) < 0x00110000)]
print('vtable[2] 不是合法代码地址的次数: %d' % len(bad))
for pc, r4, r5, obj, vt, ent, r2 in bad[:5]:
    print('   坏例: pc=0x%08X r4=0x%08X obj=0x%08X vt=0x%08X ent=0x%08X' % (pc, r4, obj & 0xFFFFFFFF, vt & 0xFFFFFFFF, ent & 0xFFFFFFFF))
