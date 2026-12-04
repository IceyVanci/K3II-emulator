
import sys
sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

# 1) 静态抽出这个函数里按顺序的 bl 目标
start = 0x022ED46C
off = start - BASE
seq = []
end = None
for i in md.disasm(img[off:off+0x2000], start):
    if i.mnemonic == "bl" and i.op_str.startswith("#0x"):
        seq.append(int(i.op_str[1:], 16))
    elif i.mnemonic == "pop" and "pc" in i.op_str:
        end = i.address
        break
    elif i.mnemonic == "bx" and i.op_str == "lr":
        end = i.address
        break
print("function 0x%08X body ends at %s, %d bl targets" % (start, hex(end) if end else "?", len(seq)))

# 2) 跑一遍拿执行集合
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
ex = set()
def on_code(uc, a, s, u): ex.add(a)
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=30_000_000)
print("ran ins=%d console=%d distinct_pc=%d" % (s["instructions"], s["console_chars"], len(ex)))
print()
print("subsystem init sequence (index, getter, executed?):")
hit = 0
for k, t in enumerate(seq):
    e = t in ex
    if e: hit += 1
    print("  %3d  0x%08X  %s" % (k, t, "EXEC" if e else "----"))
print("executed fraction: %d/%d" % (hit, len(seq)))
