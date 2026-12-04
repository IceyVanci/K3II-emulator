
import sys, time
sys.path.insert(0,".")
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

img=open("_analysis/p0_image.bin","rb").read()
CHECK=20_000_000
EXTRA=1_000_000

t0=time.time()
c=Cpu(img,mode="strict",with_devices=True,track_pages=True)
c.timer_enable=True
c.run(max_ins=CHECK)
t1=time.time()
print("boot to %d: %.2f s  ins=%d stop=%s" % (CHECK,t1-t0,c.ins,c._stop_reason))

t0=time.time(); snap=S.save(c,label="p20M"); t1=time.time()
print("save: %.3f s  pages=%d  (%.2f MB)" % (t1-t0,len(snap.pages),sum(len(v) for v in snap.pages.values())/1048576))

# 落盘/读回
t0=time.time(); n=S.write("_analysis/_snap20m.k3s", snap); t1=time.time()
print("write: %.3f s  %d bytes" % (t1-t0,n))
t0=time.time(); snap2=S.read("_analysis/_snap20m.k3s"); t1=time.time()
print("read : %.3f s" % (t1-t0))
assert snap2.pages==snap.pages, "pages mismatch after file roundtrip"
print("file roundtrip: pages identical, devices=%d regs=%d" % (len(snap2.devices),len(snap2.regs)))

# 直跑基准：继续同一个 cpu
jc=len(c.journal.records)
c.run(entry=c.mu.reg_read(UC_ARM_REG_PC), max_ins=CHECK+EXTRA)
direct=list(c.journal.records[jc:])
print("direct continue: ins=%d  journal+%d stop=%s" % (c.ins,len(direct),c._stop_reason))
dpc=c.mu.reg_read(UC_ARM_REG_PC); dins=c.ins

# 恢复
t0=time.time()
c2,trest=S.restore(img, snap2, mode="strict", with_devices=True)
t1=time.time()
print("restore: %.2f s  (新建 Cpu + 灌状态)" % (t1-t0))
bad=S.verify(c2, snap2)
print("verify diffs:", len(bad), bad[:5])
c2.max_ins=0
c2.run(entry=c2.mu.reg_read(UC_ARM_REG_PC), max_ins=CHECK+EXTRA)
rest=list(c2.journal.records)
print("restored continue: ins=%d  journal+%d stop=%s" % (c2.ins,len(rest),c2._stop_reason))
rpc=c2.mu.reg_read(UC_ARM_REG_PC); rins=c2.ins

print()
print("PC  direct=%08X restored=%08X  %s" % (dpc,rpc,"OK" if dpc==rpc else "MISMATCH"))
print("ins direct=%d restored=%d  %s" % (dins,rins,"OK" if dins==rins else "MISMATCH"))
same = (len(direct)==len(rest))
print("journal 条数 direct=%d restored=%d  %s" % (len(direct),len(rest),"OK" if same else "MISMATCH"))
if same:
    diff=[i for i,(a,b) in enumerate(zip(direct,rest)) if a!=b]
    print("journal 逐字段: %d 处不同" % len(diff))
    for i in diff[:5]:
        print("   #%d direct=%s" % (i,direct[i]))
        print("        rest =%s" % (rest[i],))
