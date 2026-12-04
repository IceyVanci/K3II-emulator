
"""rev108：验证「补一个 0x010026D8 桩就能让按键路径跑起来」。

这是本夜最可落地的结论的直接验证：
  CMatrixSwitchService::sample(0x0209BFE8) 只依赖 0x010026D8 返回一组开关位图。
  我们在缺失段里放一个返回指定位图的桩，看边沿检测是否按预期产出。
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR,UC_ARM_REG_R0,
                               UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_PC)
from k3ii.engine import snapshot as S

IMG=open("_analysis/p0_image.bin","rb").read()
HAL=0x01000000
STUB=0x010026D8
OBJ=0x0F002000
STK=0x0F0007F0
RET=0x0F000FF0

def setup(bitmask):
    c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
    uc=c.mu
    for base,size in ((0x0F000000,0x10000),(HAL,0x30000)):
        try: uc.mem_read(base,4)
        except Exception: uc.mem_map(base,size)
    # 桩：ldr r0,[pc,#0] ; bx lr ; .word bitmask
    uc.mem_write(STUB, (0xE59F0000).to_bytes(4,"little") +
                       (0xE12FFF1E).to_bytes(4,"little") +
                       (bitmask & 0xFFFFFFFF).to_bytes(4,"little"))
    # 返回陷阱
    uc.mem_write(RET, (0xEAFFFFFE).to_bytes(4,"little"))
    # 对象：+0x08 当前 group（设为 0 让前置处理直接返回），+0x24 端口描述符
    uc.mem_write(OBJ, b"\x00"*0x100)
    uc.mem_write(OBJ+8, b"\x00")
    uc.mem_write(OBJ+0x24, (0x40B00000).to_bytes(4,"little"))
    return c,uc

def call(c, uc, entry, args):
    done={"ok":False}
    def oncode(uc_,a,s,u):
        if a==RET: done["ok"]=True; unicorn.Uc.emu_stop(uc_)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,oncode)
    cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
    uc.reg_write(UC_ARM_REG_LR,RET); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args[:4]):
        uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+200_000; c._stop_reason=""
    try: c.run(entry=entry,max_ins=c.max_ins)
    except Exception as e: pass
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
    return done["ok"]

def state(uc, obj=OBJ, group=0):
    base=obj+group
    return tuple(uc.mem_read(base+off,1)[0] for off in (9,0xC,0xF,0x12))

print("=== 第一次采样：位图 = 0b00000101 (按下 SW0 与 SW2) ===")
c,uc=setup(0b00000101)
ok=call(c,uc,0x0209BFE8,[OBJ,0])
print("  调用返回:", ok, " 字段(当前,松开,按下,变化) =", tuple("0x%02X"%x for x in state(uc)))

print("")
print("=== 第二次采样：位图 = 0b00000100 (只按 SW2，SW0 松开) ===")
# 改桩里的位图字
uc.mem_write(STUB+8, (0b00000100).to_bytes(4,"little"))
ok=call(c,uc,0x0209BFE8,[OBJ,0])
cur,rel,pre,chg=state(uc)
print("  调用返回:", ok)
print("  当前=0x%02X  松开=0x%02X  按下=0x%02X  变化=0x%02X"%(cur,rel,pre,chg))

print("")
print("=== 第三轮：走 poll 入口 0x0209C02C，三组一起采 ===")
c2,uc2=setup(0b01000000)
for g in (0,1,2):
    uc2.mem_write(OBJ+8, bytes([g]))     # 让前置处理对当前 group 直接返回
    call(c2,uc2,0x0209BFE8,[OBJ,g])
for g in (0,1,2):
    print("  group %d: 当前=0x%02X 按下=0x%02X"%(g,state(uc2,OBJ,g)[0],state(uc2,OBJ,g)[2]))
