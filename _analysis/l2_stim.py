
import sys
sys.path.insert(0,".")
from unicorn.arm_const import UC_ARM_REG_CPSR
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
SNAP=S.read("_checkpoints/boot.k3s")
IRQS=[27,29,48,64,65,66,68,69,76,77,79,80,81,83,84,85,86,87,88,89,90,92,93,94,96,99,
104,105,106,107,123,128,132,136,138,139,141,143,144,148,159,160,161,162,176,187,
194,195,196,197,198,199,201,206,208,209,211,219]
EM=0x409F80F8; BASE=0x409F8008; STRIDE=0xF0; N=120
def read_state(c):
    uc=c.mu
    em=uc.mem_read(EM+0x3B,1)[0]
    names=[]
    for i in range(N):
        a=BASE+i*STRIDE+0x1C
        try: b=bytes(uc.mem_read(a,8))
        except Exception: break
        s="".join(chr(x) for x in b if 32<=x<127)
        if s: names.append(s)
    return em, names
base=None
print("%-5s %-8s %-10s %s" % ("irq","EMstate","stop","有名字的任务"))
results=[]
for irq in [None]+IRQS:
    c,_=S.restore(img, SNAP, mode="strict", with_devices=True)
    if irq is None:
        tag="基准"; ok=None
    else:
        tag=str(irq)
        c.mu.reg_write(UC_ARM_REG_CPSR, c.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
        ok=c.raise_irq(irq)
    for _ in range(3):
        if c.ins >= 1_140_000_000 + 900_000: break
        c.resume(min(c.ins+300_000, 1_140_000_000+900_000))
        if c._stop_reason != "max-instructions": break
    em,names=read_state(c)
    if base is None: base=(em,names)
    mark = "" if (em,names)==base else "   <<< 变化"
    results.append((tag, ok, em, c._stop_reason, names, mark))
    print("%-5s %-8d %-10s %s%s" % (tag, em, c._stop_reason, ",".join(names), mark), flush=True)
