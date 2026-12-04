
"""方法扫描：把显示管理器单例的虚表方法逐个调用一次，看谁会碰到未建模硬件。

目的：显示控制器地址无法靠静态字面量找到（显示模块不直接内联地址），
      也不能靠正常启动（启动不绘制），所以在 strict 模式下把方法逐个跑一遍，
      **strict 的未建模访问报错就是显示控制器地址**。

全部为实验性刺激：不改镜像、不改设备模型、每次调用都用全新恢复的检查点。
"""
import sys, struct
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
SNAP=S.read("_checkpoints/boot.k3s")
OBJ=0x4047CC28
VT=int(sys.argv[1],16) if len(sys.argv)>1 else 0x02A7483C
N=int(sys.argv[2]) if len(sys.argv)>2 else 28
def img32(a):
    o=a-0x02000000
    return struct.unpack_from("<I",IMG,o)[0]
print("vtable 0x%08X 前 %d 项："%(VT,N))
ents=[]
for k in range(N):
    v=img32(VT+4*k)
    ents.append(v)
    tag=""
    if 0x02000200<=(v&~1)<0x02A00000: tag=" code"
    print("   [%2d] 0x%08X%s"%(k,v,tag))
print("")
STUB=0x0F000FF0; STK=0x0F000800
for k,v in enumerate(ents):
    if not (0x02000200<=(v&~1)<0x02A00000): continue
    c,_=S.restore(IMG, SNAP, mode="strict", with_devices=True)
    uc=c.mu
    try: uc.mem_read(0x0F000000,4)
    except Exception: uc.mem_map(0x0F000000,0x1000)
    uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
    uc.write = None
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR, uc.reg_read(UC_ARM_REG_CPSR)|0x80)
    ret={"ok":False}
    def probe(uc,address,size,user,_r=ret):
        if address==STUB: _r["ok"]=True; unicorn.Uc.emu_stop(uc)
    uc.hook_add(unicorn.UC_HOOK_CODE, probe)
    uc.reg_write(UC_ARM_REG_LR, STUB); uc.reg_write(UC_ARM_REG_SP, STK)
    uc.reg_write(UC_ARM_REG_R0, OBJ); uc.reg_write(UC_ARM_REG_R1, 0)
    c.max_ins=c.ins+300_000; c._stop_reason=""
    n0=len(c.journal.records)
    nw0=c.router.writes
    st=c.run(entry=v & ~1, max_ins=c.max_ins)
    js=c.journal.records[n0:]
    rej=[r for r in js if r.kind in ("FETCH","READ","WRITE") and r.addr>=0x20000000 and r.addr<0x31000000]
    print("[%2d] 0x%08X ret=%-5s stop=%-22s journal+%-3d devw+%-4d rejects=%s"%(
        k,v,ret["ok"],st["stop_reason"],len(js),c.router.writes-nw0,
        ", ".join("0x%08X"%r.addr for r in rej[:4]) or "-"))
