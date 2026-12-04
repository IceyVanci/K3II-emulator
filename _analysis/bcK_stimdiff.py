
"""显示请求刺激 + 页集合差分（一次跑完）。

步骤：
 1. 恢复开机完成检查点（strict，35 设备）；
 2. 摆上固件要求的唯一外部前置条件（byte[LVS+0xACAD]=1）；
 3. 从固件自己的显示请求入口 0x02667160 进入，跑到回程桩；
 4. 记录该调用期间的 journal（若严格模式报出未建模访问，就是显示控制器地址）；
 5. 继续让系统自由运行 N 条指令，收集执行页，与完整启动基线做差分。
"""
import sys, json
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_LR, UC_ARM_REG_PC
from k3ii.engine import snapshot as S

LVS = int(sys.argv[1], 16)
TAIL = int(sys.argv[2]) if len(sys.argv)>2 else 200_000_000
IMG=open("_analysis/p0_image.bin","rb").read()
base=json.load(open("_analysis/_bbP_pages.json"))
BP=base["pages"]; BLO=base["lo"]
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
print("LVS=0x%08X"%LVS)
print("before: [AC8C]=0x%08X byte[ACAD]=%s [9758]=0x%08X byte[D258]=%s"%(
    u32(LVS+0xAC8C) or 0,u8(LVS+0xACAD),u32(LVS+0x9758) or 0,u8(LVS+0xD258)))
if u8(LVS+0xACAD)==0:
    uc.mem_write(LVS+0xACAD,b"\x01"); print("stimulus: byte[LVS+0xACAD] := 1")
STUB=0x0F000FF0
try: uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
except Exception:
    uc.mem_map(0x0F000000,0x1000); uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
TARGETS={0x02714F18:"disp:arm",0x02714F54:"disp:start-work",0x02714E1C:"disp:task66main",
         0x02712304:"disp:task74main",0x02667160:"disp:request",0x026657FC:"disp:consume",
         0x02672CE0:"lvs:init",0x02674160:"lvs:update-call"}
hits={k:0 for k in TARGETS}
newpages={}
def probe(uc,address,size,user):
    if address in hits: hits[address]+=1
    if BLO<=address<BLO+len(BP)*4096:
        pg=(address-BLO)>>12
        if BP[pg]==0:
            newpages[pg]=newpages.get(pg,0)+1
c.mu.hook_add(unicorn.UC_HOOK_CODE, probe)

n0=len(c.journal.records)
uc.reg_write(UC_ARM_REG_LR, STUB); uc.reg_write(UC_ARM_REG_R0, LVS); uc.reg_write(UC_ARM_REG_R1, 0)
c.max_ins=0; c._stop_reason=""
err=None
try: uc.emu_start(0x02667160, 0, 0, 3_000_000)
except Exception as e: err=str(e)
print("")
print("== 调用显示请求 ==")
print("pc=0x%08X  stop=%s  err=%s"%(uc.reg_read(UC_ARM_REG_PC), c._stop_reason or "-", err))
print("byte[LVS+0xD258] after = %s"%u8(LVS+0xD258))
print("journal +%d"%(len(c.journal.records)-n0))
for r in c.journal.records[n0:n0+10]:
    print("   pc=0x%08X %s addr=0x%08X size=%d val=0x%08X %s %s"%(r.pc,r.kind,r.addr,r.size,r.value,r.region,r.reason))
print("")
print("== 继续自由运行 %d 条 =="%TAIL)
c.timer_enable=True
c._stop_reason=""
st=c.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=c.ins+TAIL)
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
print("关键地址命中：")
for a in sorted(TARGETS,key=lambda x:TARGETS[x]):
    print("   %-20s 0x%08X  %d"%(TARGETS[a],a,hits[a]))
print("")
print("新增执行页（相对完整启动基线）：%d"%len(newpages))
runs=[]
if newpages:
    ks=sorted(newpages)
    s0=ks[0]; prev=ks[0]
    for k in ks[1:]:
        if k==prev+1: prev=k; continue
        runs.append((s0,prev)); s0=k; prev=k
    runs.append((s0,prev))
    for a,b in runs:
        print("   0x%08X - 0x%08X  %d pages"%(BLO+(a<<12),BLO+((b+1)<<12),(b-a+1)))
