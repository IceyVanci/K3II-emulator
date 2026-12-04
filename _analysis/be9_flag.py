
"""把 byte[disp+0x44] 置 1（这是 start-work 做完后固件自己会做的事），然后让系统自由跑，
看显示任务（槽 66）是否被唤醒、是否出现新的执行页。"""
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
DISP=0x40BBDA60
T={0x02714E1C:"disp task66 main",0x02714F54:"start-work",0x02714F18:"arm",
   0x02714E24:"disp task66 body",0x02712304:"disp task74 main",
   0x02139934:"tick ISR(对照)"}
h={k:0 for k in T}
def probe(uc,address,size,user):
    if address in h: h[address]+=1
uc.hook_add(unicorn.UC_HOOK_CODE,probe)
def rd(a,n=4):
    try: return int.from_bytes(bytes(uc.mem_read(a,n)),"little")
    except Exception: return None
TB=0x409F8008; STR=0xF0
def slot(n,off,n2=4): return rd(TB+n*STR+off,n2)
print("置 1 前: byte[disp+0x44]=%s ; slot66 state=%s"%(rd(DISP+0x44,1),slot(66,0x3B,1)))
uc.mem_write(DISP+0x44, b"\x01")
print("置 1 后: byte[disp+0x44]=%s"%rd(DISP+0x44,1))
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=c.ins+50_000_000)
print("跑完: stop=%s ins=%d ticks=%d"%(st["stop_reason"],st["instructions"],st["timer_ticks"]))
for a in sorted(T,key=lambda x:T[x]):
    print("   %-22s 0x%08X  %d"%(T[a],a,h[a]))
print("")
print("槽 66 state=%s  cur=0x%08X ready=0x%08X"%(slot(66,0x3B,1),rd(0x409F6820) or 0,rd(0x409F6824) or 0))
