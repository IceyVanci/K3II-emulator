
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

img=open("_analysis/p0_image.bin","rb").read()
CHECK=1_000_000
N=80

def mk():
    c=Cpu(img,mode="strict",with_devices=True,track_pages=True)
    c.timer_enable=True
    c.run(max_ins=CHECK)
    return c

def trace(cpu, n):
    log=[]
    def on(uc,a,sz,u):
        if len(log)<4000: log.append(a)
    h=cpu.mu.hook_add(unicorn.UC_HOOK_CODE,on)
    cpu.resume(n)
    cpu.mu.hook_del(h)
    return log

a=mk(); sna=S.save(a)
ta=trace(a, CHECK+N)

b,_=S.restore(img,sna,mode="strict",with_devices=True)
tb=trace(b, CHECK+N)

print("len a=%d b=%d" % (len(ta),len(tb)))
for i in range(min(len(ta),len(tb))):
    if ta[i]!=tb[i]:
        print("首个分歧在第 %d 步" % i)
        for j in range(max(0,i-6), min(len(ta),i+6)):
            mark=" <<<" if j==i else ""
            print("   #%d  a=%08X  b=%08X%s" % (j, ta[j], tb[j] if j<len(tb) else 0, mark))
        break
else:
    print("trace 完全一致（前 %d 条）" % min(len(ta),len(tb)))
