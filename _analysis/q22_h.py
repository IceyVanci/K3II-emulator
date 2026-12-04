
import sys
sys.path.insert(0, ".")
import unicorn, collections
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
cpu.timer_enable = True

dev = None
for d in cpu.router.devices:
    if d.base == 0x20040000:
        dev = d
        break
print("device at 0x20040000:", type(dev).__name__, getattr(dev, "name", "?"), "size", hex(dev.size))

orig_write = dev.write
state = {"done": 0}
def patched(off, value, size=4):
    r = orig_write(off, value, size)
    o = off & ~3
    if o == 0x20:
        # 假设 H-BLK4-24：把 bit0 写 1 = 启动一次操作，完成后 +0x24 的 bit0 置 1
        state["done"] = value & 1
        return ([(0x24, (state["done"]).to_bytes(4, "little"))] if state["done"] else r)
    return r
dev.write = patched

cnt = collections.Counter()
def on_code(uc, a, s, u):
    if cpu.ins > 5_000_000:
        cnt[a] += 1
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
st = cpu.run(max_ins=8000000)
print("with H-BLK4-24: stop=%s ins=%d ticks=%d taken=%d wfi=%d console=%d" % (
    st["stop_reason"], st["instructions"], st["timer_ticks"], st["irq"]["taken"],
    st["wfi"], st["console_chars"]))
print("console:", repr(st["console"][:200]))
print("top PCs after 5M:")
for a, n in cnt.most_common(8):
    print("   0x%08X %d" % (a, n))
