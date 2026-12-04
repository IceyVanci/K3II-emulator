import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img) & ~3
WRAP = {0x0273D09C:"undef", 0x0273D0BC:"prefetch", 0x0273D0DC:"dataabort"}
# any ARM 'b' (cond=1110, 1010) targeting the wrappers
found = {t: [] for t in WRAP}
for off in range(0, N, 4):
    w = struct.unpack_from("<I", img, off)[0]
    if (w & 0x0F000000) != 0x0A000000:
        continue
    imm = w & 0x00FFFFFF
    if imm & 0x00800000: imm -= 0x01000000
    site = BASE + off
    tgt = (site + 8 + imm * 4) & 0xFFFFFFFF
    if tgt in found:
        found[tgt].append(site)
print("=== unconditional 'b' branches into the 3 print wrappers ===")
for t, n in WRAP.items():
    print("  0x%08X (%-9s): %s" % (t, n, ["0x%08X"%x for x in found[t]]))
print()
print("=== handler list at 0x40A10718 (from run, after) ===")
# re-run quickly to dump the list
from k3ii.engine.cpu import Cpu
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
st = cpu.run(max_ins=3000000)
RD = lambda a: int.from_bytes(bytes(cpu.mu.mem_read(a, 4)), "little")
node = 0x40A10718
seen = set()
for i in range(12):
    if node in seen: break
    seen.add(node)
    print("  node 0x%08X: [+0x00]=0x%08X [+0x04]=0x%08X [+0x10]=0x%08X [+0x14]=0x%08X" %
          (node, RD(node), RD(node+4), RD(node+0x10), RD(node+0x14)))
    node = RD(node)
print()
print("console=%r" % st["console"][:120])
