
import sys, time
sys.path.insert(0,".")
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

img=open("_analysis/p0_image.bin","rb").read()
CHECK=8_000_000
EXTRA=2_000_000
PATH="_analysis/_snap8m.k3s"

def diff_snaps(a, b, label):
    bad=[]
    if set(a.pages)!=set(b.pages):
        oa=set(a.pages)-set(b.pages); ob=set(b.pages)-set(a.pages)
        bad.append("页集合不同 +%d -%d" % (len(oa),len(ob)))
    for addr in set(a.pages)&set(b.pages):
        if a.pages[addr]!=b.pages[addr]:
            bad.append("页 0x%08X 内容不同" % addr)
            if len(bad)>8: break
    if a.regs!=b.regs:
        for k in a.regs:
            if a.regs.get(k)!=b.regs.get(k):
                bad.append("寄存器 %s: 直跑0x%X 恢复0x%X" % (k,a.regs[k],b.regs.get(k,-1)))
    if a.counters!=b.counters:
        for k in a.counters:
            if a.counters[k]!=b.counters.get(k):
                bad.append("计数器 %s: %r vs %r" % (k,a.counters[k],b.counters.get(k)))
    da=dict(a.devices); db=dict(b.devices)
    for n in da:
        if da[n]!=db.get(n):
            for k in da[n]:
                if da[n][k]!=db.get(n,{}).get(k):
                    bad.append("设备 %s.%s 不同" % (n,k))
            if len(bad)>12: break
    print("%s: %d 处差异" % (label, len(bad)))
    for x in bad[:10]: print("   ", x)
    return bad

t0=time.time()
c=Cpu(img,mode="strict",with_devices=True,track_pages=True)
c.timer_enable=True
c.run(max_ins=CHECK)
print("boot %d: %.2f s  stop=%s" % (CHECK, time.time()-t0, c._stop_reason))
snap0=S.save(c,label="p%dm"%(CHECK//1_000_000))
n=S.write(PATH,snap0); print("保存 %.2f MB" % (n/1048576))
s0=S.read(PATH)
print("文件往返自证差异:", len(S.verify(c,s0)))

t0=time.time()
c.resume(CHECK+EXTRA)
print("直跑 +%d: %.2f s  ins=%d stop=%s" % (EXTRA,time.time()-t0,c.ins,c._stop_reason))
snapA=S.save(c,label="direct")

t0=time.time()
c2,trest=S.restore(img, s0, mode="strict", with_devices=True)
print("恢复: %.2f s" % (time.time()-t0))
print("恢复自证差异:", len(S.verify(c2,s0)))
t0=time.time()
c2.resume(CHECK+EXTRA)
print("恢复后 +%d: %.2f s  ins=%d stop=%s" % (EXTRA,time.time()-t0,c2.ins,c2._stop_reason))
snapB=S.save(c2,label="restored")

print()
d=diff_snaps(snapA, snapB, "直跑 vs 恢复后（各执行 %d 条）" % EXTRA)
print()
print("PC  直跑=%s 恢复=%s" % (snapA.regs["PC"], snapB.regs["PC"]))
print("结论：%s" % ("完全一致 ★" if not d else "存在差异，需排查"))
