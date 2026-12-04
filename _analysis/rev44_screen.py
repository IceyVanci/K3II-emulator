
"""rev44：唤醒呈现任务（槽66），抓层表 0x404A7820 写与帧缓冲，并导出 PNG。"""
import sys, collections, hashlib, struct, zlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_CPSR
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1
from k3ii.engine import snapshot as S

IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None

TB0=0x409F8008; T66=TB0+66*0xF0
W={"present循环":0x02714DB0,"图层提交":0x02714D8C,"描述符":0x024B70D4,"编程DPU(校验)":0x024F3C20,
   "取帧缓冲":0x024F405C,"拷贝层表":0x024FC490,"显示入口":0x026C2550}
H=collections.Counter(); LAYW=collections.Counter(); FBW=collections.Counter(); DPUW=collections.Counter()
WP=collections.Counter()
def onw(uc,access,address,size,value,user):
    if 0x20800000<=address<0x20830000:
        DPUW[(address,value)]+=1
        try: WP[(uc.reg_read(UC_ARM_REG_PC),address)]+=1
        except Exception: pass
    if 0x404A7800<=address<0x404A7900: LAYW[(address,value)]+=1
    if 0x20A00000<=address<0x20D00000: FBW[address>>12]+=1
def oncode(uc,address,size,user):
    n=W.get(address)
    if n is not None: H[n]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
uc.hook_add(unicorn.UC_HOOK_CODE,oncode)

STUB=0x0F000FF0; STK=0x0F0007F0
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB,b"\xFE\xFF\xFF\xEA")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
done={"ok":False}
def p0(uc,a,s,user):
    if a==STUB: done["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80); uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
uc.reg_write(UC_ARM_REG_R0,T66); uc.reg_write(UC_ARM_REG_R1,0)
c.max_ins=c.ins+300_000; c._stop_reason=""
c.run(entry=0x0213F068,max_ins=c.max_ins)
uc.hook_del(h)
uc.reg_write(UC_ARM_REG_CPSR,cpsr0); uc.reg_write(UC_ARM_REG_SP,0x409F7FF8)

c.timer_enable=True; c._stop_reason=""
try:
    st=c.run(entry=pc0,max_ins=c.ins+60_000_000); stop=st["stop_reason"]
except Exception as e: stop="uc-error:"+repr(e)[:120]
print("stop=%s 槽66状态=%s"%(stop,u8(T66+0x3B)), flush=True)
print("命中:",dict(H), flush=True)
print("显示控制器写=%d  层表(0x404A78xx)写=%d  帧缓冲写=%d"%(sum(DPUW.values()),sum(LAYW.values()),sum(FBW.values())), flush=True)
print("=== 显示写点 pc 前 10 ===")
for (pc,a),n in WP.most_common(10): print("   pc=0x%08X write 0x%08X x%d"%(pc,a,n))
print("=== 层表写 前 12 ===")
for (a,v),n in sorted(LAYW.items())[:12]: print("   0x%08X <- 0x%08X x%d"%(a,v,n))
print("=== 帧缓冲页 前 8 ===")
for pg,n in sorted(FBW.items())[:8]: print("   页 0x%05X000 x%d"%(pg,n))
fb=hashlib.sha256(bytes(uc.mem_read(0x20A00000,512*368*4))).hexdigest()[:16]
print("主帧缓冲 SHA256[:16]=%s"%fb)

def png(path,w,h,rows):
    def chunk(t,d): return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xFFFFFFFF)
    ihdr=struct.pack(">IIBBBBB",w,h,8,2,0,0,0)
    dat=b"".join(b"\x00"+r for r in rows)
    open(path,"wb").write(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)+chunk(b"IDAT",zlib.compress(dat,9))+chunk(b"IEND",b""))
Wp,Hp=512,368; raw=bytes(uc.mem_read(0x20A00000,Wp*Hp*4))
rows=[]
for y in range(Hp):
    line=bytearray(); base=y*Wp*4
    for x in range(Wp):
        b0,b1,b2,_=raw[base+x*4:base+x*4+4]
        line+=bytes((b0,b1,b2))
    rows.append(bytes(line))
png("_analysis/rev44_frame.png",Wp,Hp,rows)
print("已写 _analysis/rev44_frame.png")
