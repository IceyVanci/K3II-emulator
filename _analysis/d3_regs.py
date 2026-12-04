
import sys
sys.path.insert(0,".")
import unicorn.arm_const as AC
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()

names=[n for n in dir(AC) if n.startswith("UC_ARM_REG_")]
print("reg constants:", len(names))
sample=[n for n in names][:20]
print("sample:", sample)

c=Cpu(img,mode="strict",with_devices=True)
c.timer_enable=True
c.run(max_ins=3_539_094)

regs={}
fail=[]
for n in names:
    rid=getattr(AC,n)
    try:
        regs[rid]=c.mu.reg_read(rid)
    except Exception as e:
        fail.append((n,type(e).__name__))
print("read ok:", len(regs), " failed:", len(fail))
print("fail sample:", fail[:10])

# restore into fresh cpu
c2=Cpu(img,mode="strict",with_devices=True)
wf=[]
for rid,v in regs.items():
    try:
        c2.mu.reg_write(rid,v)
    except Exception as e:
        wf.append((rid,type(e).__name__))
print("write ok:", len(regs)-len(wf), " failed:", len(wf))
print("write fail sample:", wf[:10])

# verify
diff=[]
for rid,v in regs.items():
    try:
        if c2.mu.reg_read(rid)!=v: diff.append((rid,v,c2.mu.reg_read(rid)))
    except Exception:
        pass
print("verify diffs:", len(diff), diff[:8])
