
"""rev45：LV（修复版假虚表/供位） + 呈现任务(槽66) 同时驱动，看能否出真画面。"""
import sys, collections, hashlib, struct, zlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR,
                               UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)
from k3ii.engine import snapshot as S

LVS=0x41800000; FAKE_VT=0x41900000; FAKE_STUB=0x41920000
STUB=0x0F000FF0; STK=0x0F0007F0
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
uc.mem_write(FAKE_VT,b"\x00"*0x1000); uc.mem_write(FAKE_STUB,b"\x00"*0x1000)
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
    uc.reg_write(UC_ARM_REG_CPSR,cpsr0); uc.reg_write(UC_ARM_REG_SP,0x409F7FF8)
    return done["ok"]

TB=0x409F8008+68*0xF0
T66=0x409F8008+66*0xF0
call(0x02662C04,[LVS],500_000)
for off in range(0,0x1000,4): w32(FAKE_VT+off,FAKE_STUB)
w32(LVS,FAKE_VT); w32(LVS+8,FAKE_VT); w32(LVS+4,FAKE_VT); w32(LVS+0x0C,FAKE_VT)
sp=u32(TB+0xE0); w32(sp,LVS+0x14); w32(sp+0x54,0x026743B0)
call(0x0213F068,[TB,0],300_000)
# ★ 同时唤醒呈现任务
call(0x0213F068,[T66,0],300_000)
print("LV 槽68 状态=%s  呈现槽66 状态=%s"%(u8(TB+0x3B),u8(T66+0x3B)), flush=True)

W={"显示入口":0x026C2550,"present循环":0x02714DB0,"图层提交":0x02714D8C,
   "描述符构建":0x024B70D4,"编程DPU":0x024F3C20,"取帧":0x024F4050}
H=collections.Counter(); DPUW=collections.Counter(); LAYW=collections.Counter(); FBW=collections.Counter()
WP=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000:
        DPUW[(address,value)]+=1
        try: WP[(uc.reg_read(UC_ARM_REG_PC),address)]+=1
        except Exception: pass
    if 0x404A7800<=address<0x404A7900: LAYW[(address,value)]+=1
    if 0x20A00000<=address<0x20D00000: FBW[address>>12]+=1
def onr(uc,access,address,size,value,user):
    if 0x20000000<=address<0x30000000:
        try:
            cur=int.from_bytes(bytes(uc.mem_read(address,4)),"little")
            if (cur & 3)==3: uc.mem_write(address,(cur & 0xFFFFFFFC).to_bytes(4,"little"))
        except Exception: pass
def oncode(uc,address,size,user):
    n=W.get(address)
    if n is not None: H[n]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
uc.hook_add(unicorn.UC_HOOK_CODE,oncode)

c.timer_enable=True; c._stop_reason=""
try:
    st=c.run(entry=pc0,max_ins=c.ins+60_000_000); stop=st["stop_reason"]
except Exception as e: stop="uc-error:"+repr(e)[:120]
print("stop=%s"%stop, flush=True)
print("槽68=%s 槽66=%s"%(u8(TB+0x3B),u8(T66+0x3B)), flush=True)
print("命中:",dict(H), flush=True)
print("显示写=%d 层表写=%d 帧缓冲写=%d"%(sum(DPUW.values()),sum(LAYW.values()),sum(FBW.values())), flush=True)
for (pc,a),n in WP.most_common(10): print("   pc=0x%08X -> 0x%08X x%d"%(pc,a,n))
for (a,v),n in sorted(LAYW.items())[:10]: print("   层表 0x%08X <- 0x%08X x%d"%(a,v,n))
fb=hashlib.sha256(bytes(uc.mem_read(0x20A00000,512*368*4))).hexdigest()[:16]
print("主帧缓冲 SHA256[:16]=%s"%fb)
def png(path,w,h,rows):
    def chunk(t,d): return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xFFFFFFFF)
    dat=b"".join(b"\x00"+r for r in rows)
    open(path,"wb").write(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))
                          +chunk(b"IDAT",zlib.compress(dat,9))+chunk(b"IEND",b""))
Wp,Hp=512,368; raw=bytes(uc.mem_read(0x20A00000,Wp*Hp*4))
rows=[]
for y in range(Hp):
    line=bytearray(); base=y*Wp*4
    for x in range(Wp):
        b0,b1,b2,_=raw[base+x*4:base+x*4+4]
        line+=bytes((b0,b1,b2))
    rows.append(bytes(line))
png("_analysis/rev45_frame.png",Wp,Hp,rows)
print("已写 _analysis/rev45_frame.png")