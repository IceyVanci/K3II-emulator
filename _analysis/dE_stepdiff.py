
import sys
sys.path.insert(0,".")
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

img=open("_analysis/p0_image.bin","rb").read()
CHECK=1_000_000
N=400

def steps(cpu, n):
    out=[]
    pc=cpu.mu.reg_read(UC_ARM_REG_PC)
    for i in range(n):
        out.append((pc,
                    cpu.mu.reg_read(UC_ARM_REG_R0),
                    cpu.mu.reg_read(UC_ARM_REG_R1),
                    cpu.mu.reg_read(UC_ARM_REG_R2),
                    cpu.mu.reg_read(UC_ARM_REG_R3)))
        try:
            cpu.mu.emu_start(pc,0,0,1)
        except Exception as e:
            out.append(("EXC",str(e),0,0,0)); break
        npc=cpu.mu.reg_read(UC_ARM_REG_PC)
        if npc==pc: out.append(("STUCK",hex(pc),0,0,0)); break
        pc=npc
    return out

c=Cpu(img,mode="strict",with_devices=True,track_pages=True)
c.timer_enable=True
c.run(max_ins=CHECK)
print("boot to %d: ins=%d stop=%s pc=%08X" % (CHECK,c.ins,c._stop_reason,c.mu.reg_read(UC_ARM_REG_PC)))
snap=S.save(c)
t=steps(c,N)

c2,_=S.restore(img,snap,mode="strict",with_devices=True)
print("verify:", S.verify(c2,snap)[:3])
t2=steps(c2,N)

print("direct steps=%d restored steps=%d" % (len(t),len(t2)))
for i,(a,b) in enumerate(zip(t,t2)):
    if a!=b:
        print("首个分歧在第 %d 步:" % i)
        for j in range(max(0,i-3), min(len(t),i+4)):
            mark = "  <<<" if j==i else ""
            print("   #%d direct=%s restored=%s%s" % (j, t[j], t2[j] if j<len(t2) else "-", mark))
        break
else:
    print("前 %d 步完全一致" % min(len(t),len(t2)))
