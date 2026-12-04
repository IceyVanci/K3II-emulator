
import sys, time
sys.path.insert(0,".")
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

img=open("_analysis/p0_image.bin","rb").read()
CHECK=20_000_000
EXTRA=2_000_000
PATH="_analysis/_snap20m.k3s"

def diff_snaps(a, b, label):
    bad=[]
    if set(a.pages)!=set(b.pages):
        only_a=set(a.pages)-set(b.pages); only_b=set(b.pages)-set(a.pages)
        bad.append("页集合不同 +%d -%d" % (len(only_a),len(only_b)))
        for x in list(only_a)[:3]: bad.append("  仅直跑有 0x%08X" % x)
        for x in list(only_b)[:3]: bad.append("  仅恢复有 0x%08X" % x)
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
    da=dict((n,raw) for n,raw in a.devices); db=dict((n,raw) for n,raw in b.devices)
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
print("boot %d: %.2f s" % (CHECK, time.time()-t0))

snap0=S.save(c,label="p20M")
n=S.write(PATH,snap0); print("保存 %.2f MB" % (n/1048576))
s0=S.read(PATH)
bad0=S.verify(c, s0); print("文件往返后对原 cpu 自证差异:", len(bad0), bad0[:3])

# 直跑
t0=time.time()
c.run(entry=c.mu.reg_read(UC_ARM_REG_PC), max_ins=CHECK+EXTRA)
tdirect=time.time()-t0
snapA=S.save(c,label="direct+2M")
print("直跑 +%d: %.2f s  ins=%d stop=%s" % (EXTRA,tdirect,c.ins,c._stop_reason))

# 恢复后再跑
t0=time.time()
c2,trest=S.restore(img, s0, mode="strict", with_devices=True)
print("恢复: %.2f s" % trest)
bad=S.verify(c2, s0)
print("恢复自证:", len(bad), bad[:3])
c2.max_ins=0
t0=time.time()
c2.run(entry=c2.mu.reg_read(UC_ARM_REG_PC), max_ins=CHECK+EXTRA)
trest_run=time.time()-t0
snapB=S.save(c2,label="restored+2M")
print("恢复后 +%d: %.2f s  ins=%d stop=%s" % (EXTRA,trest_run,c2.ins,c2._stop_reason))

print()
d=diff_snaps(snapA, snapB, "直跑 vs 恢复后（%d 条指令后）" % EXTRA)
print()
print("结论：%s" % ("完全一致" if not d else "存在差异，需排查"))
