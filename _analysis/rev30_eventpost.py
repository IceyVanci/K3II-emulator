
"""rev30：用固件自己的事件 API 给句柄 0x9A 置位，看 LV 是否越过闸门。"""
import sys, collections, hashlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,
                               UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S

LVS=0x41800000; FAKE_VT=0x41900000; FAKE_STUB=0x41920000
STUB=0x0F000FF0; STK=0x0F0007F0
PARAM=0x0F000E00          # 事件 API 参数块
HANDLE=0x9A

IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
def w32(a,v): uc.mem_write(a,(v&0xFFFFFFFF).to_bytes(4,"little"))

for base,size in ((0x0F000000,0x1000),(0x41900000,0x1000),(0x41920000,0x1000)):
    try: uc.mem_read(base,4)
    except Exception: uc.mem_map(base,size)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
uc.mem_write(LVS,b"\x00"*0x10000)
uc.mem_write(FAKE_VT,b"\x00"*0x1000)
uc.mem_write(FAKE_STUB,b"\x00"*0x1000)
w32(FAKE_STUB,0xE3A00000); w32(FAKE_STUB+4,0xE12FFF1E)
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)

def call(entry,args=(),limit=2_000_000):
    done={"ok":False}
    def p0(uc,a,s,user):
        if a==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
    h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
    c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
    c.timer_enable=False; c.irq_period=0
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
    for i,a in enumerate(args[:4]): uc.reg_write([UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3][i],a)
    c.max_ins=c.ins+limit; c._stop_reason=""
    c.run(entry=entry,max_ins=c.max_ins)
    uc.hook_del(h)
    uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
    return done["ok"]

TB=0x409F8008+68*0xF0
call(0x02662C04,[LVS],500_000)
for off in range(0,0x1000,4): w32(FAKE_VT+off,FAKE_STUB)
w32(LVS,FAKE_VT)
sp=u32(TB+0xE0); w32(sp,LVS+0x14); w32(sp+0x54,0x026743B0)
call(0x0213F068,[TB,0],300_000)

W={"present循环":0x02714DB0,"图层提交":0x02714D8C,"描述符构建":0x024B70D4,"编程DPU":0x024F3C20,
   "显示入口":0x026C2550,"内核阻塞":0x0213F3D8,"事件发送API":0x0212A7DC}
H=collections.Counter()
D=collections.Counter(); LAY=collections.Counter(); FB=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000: D[(address,value)]+=1
    if 0x404A7900<=address<0x404A7980: LAY[(address,value)]+=1
    if 0x20A00000<=address<0x20D00000: FB[address>>12]+=1
def oncode(uc,address,size,user):
    for k,v in W.items():
        if address==v: H[k]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
hh=uc.hook_add(unicorn.UC_HOOK_CODE,oncode)

def run(n):
    c.timer_enable=True; c._stop_reason=""
    try:
        st=c.run(entry=pc0,max_ins=c.ins+n); return st["stop_reason"]
    except Exception as e:
        import traceback; traceback.print_exc()
        return "uc-error:"+repr(e)[:200]

def report(tag):
    print("%-14s 槽68状态=%s waitobj=0x%08X  显示写=%d 层表写=%d 帧缓冲写=%d  命中=%s"%(
        tag, u8(TB+0x3B), u32(TB+0x4C) or 0, sum(D.values()), sum(LAY.values()), sum(FB.values()),
        dict(H)))

# 阶段 1：跑到 LV 阻塞
s1=run(10_000_000)
report("阶段1(%s)"%s1)
print("  LVS+0xAC40 事件句柄 = 0x%08X"%(u32(LVS+0xAC40) or 0))
print("  对象 +0x1C 状态位图 = 0x%08X"%(u32(0x40A02B28+0x1C) or 0))

# 阶段 2：用固件自己的事件 API 置位
w32(PARAM,HANDLE); w32(PARAM+4,0xFFFFFFFF)
ok=call(0x0212A7DC,[PARAM],500_000)
print("  事件 API 调用 %s；之后 对象+0x1C=0x%08X 槽68状态=%s"%(
    "成功" if ok else "未返回", u32(0x40A02B28+0x1C) or 0, u8(TB+0x3B)))

# 阶段 3：继续跑
s3=run(40_000_000)
report("阶段3(%s)"%s3)
fb=hashlib.sha256(bytes(uc.mem_read(0x20A00000,512*368*4))).hexdigest()[:16]
print("  主帧缓冲 SHA256[:16]=%s"%fb)
for (a,v),n in sorted(D.items())[:12]: print("   显示 0x%08X <- 0x%08X x%d"%(a,v,n))
for (a,v),n in sorted(LAY.items())[:12]: print("   层表 0x%08X <- 0x%08X x%d"%(a,v,n))