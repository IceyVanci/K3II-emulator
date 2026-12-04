
import sys, json
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a):
    try:
        o = a - BASE
        if 0 <= o <= len(img)-4:
            return int.from_bytes(img[o:o+4], "little")
    except Exception:
        pass
    return None
rows = json.load(open("_analysis/w6_getters.json"))
# guard literal 地址 = (getter + 8 + imm)，从 w6 里我们能反推：存的是 guard 值；
# 这里改用「guard 字面量槽 + 4」取对象地址
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for r in rows:
    g = r["getter"]
    off = g - BASE
    lits = []
    for i in md.disasm(img[off:off+0x40], g):
        if i.mnemonic == "ldr" and "[pc," in i.op_str:
            try: imm = int(i.op_str.split("#")[-1].rstrip("]"), 0)
            except Exception: continue
            lits.append(i.address + 8 + imm)
        if i.mnemonic == "pop" and "pc" in i.op_str:
            break
    r["lit_slots"] = lits

c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
s = c.run(max_ins=30_000_000)
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
print("ran ins=%d" % s["instructions"])
print("idx getter      storage    *storage   vptr       name")
for r in rows:
    lits = r.get("lit_slots") or []
    if len(lits) < 2:
        continue
    # 最后一个字面量槽通常是返回对象地址
    stor = W(lits[-1])
    if stor is None or not (0x40000000 <= stor < 0x41000000):
        continue
    v = rd(stor)
    vptr = rd(stor)
    name = ""
    ti = rd((vptr or 0) - 4) if vptr else None
    if ti:
        np = rd(ti + 4)
        if np:
            try:
                b = bytes(c.mu.mem_read(np, 64)).split(b"\x00")[0]
                name = b.decode("latin-1", "replace")
            except Exception: name = "?"
    print("%3d 0x%08X  0x%08X 0x%08X 0x%08X %s" % (r["idx"], r["getter"], stor, v or 0, vptr or 0, name))
