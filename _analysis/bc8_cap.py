
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_R4, UC_ARM_REG_PC
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
cap={}
def probe(uc,address,size,user):
    if address==0x02674160:
        cap["r4"]=uc.reg_read(UC_ARM_REG_R4)
        cap["ins"]=c.ins
        uc.emu_stop()
c.mu.hook_add(unicorn.UC_HOOK_CODE, probe)
c.timer_enable=True
st=c.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=20_000_000)
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
print("captured r4 = 0x%08X at ins=%d"%(cap.get("r4",0),cap.get("ins",-1)))
def u32(a):
    try: return int.from_bytes(bytes(c.mu.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(c.mu.mem_read(a,1)),"little")
    except Exception: return None
o=cap.get("r4")
if o:
    for name,off in [("+0xAC8C",0xAC8C),("+0x9758",0x9758)]:
        print("  [obj%s] = 0x%08X"%(name,u32(o+off) or 0))
    for name,off in [("+0xACAD",0xACAD),("+0xD258",0xD258)]:
        print("  byte[obj%s] = 0x%02X"%(name,u8(o+off) or 0))
    print("  first 8 words of obj:", " ".join("0x%08X"%(u32(o+k*4) or 0) for k in range(8)))
