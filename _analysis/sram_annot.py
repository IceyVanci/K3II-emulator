# -*- coding: utf-8 -*-
"""sram_annot.py - blob 反汇编 + 局部常量传播注释 + MMIO 访问表 + 外设字面量表。

用法:
  & $PY -u _analysis/sram_annot.py --funcs 0x020DAF38,0x020DAF00 ... 
  & $PY -u _analysis/sram_annot.py --all            # 整 blob 注释反汇编
  & $PY -u _analysis/sram_annot.py --mmio           # 只打 MMIO 访问表 + 字面量表
"""
import sys, json, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from capstone.arm import ARM_OP_REG, ARM_OP_IMM, ARM_OP_MEM, ARM_REG_PC

IMG  = "_analysis/p0_image.bin"
BASE = 0x02000000
BLOB = 0x020DAC60
BLEN = 0xD898
BEND = BLOB + BLEN
SRAM = 0x01002400
data = open(IMG, "rb").read()
IMG_END = BASE + len(data)

def u32(a):
    o = a - BASE
    if o < 0 or o + 4 > len(data): return None
    return int.from_bytes(data[o:o+4], "little")

md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail = True
code = data[BLOB-BASE:BLOB-BASE+BLEN]
insns = {}
a = BLOB
while a < BEND:
    g = list(md.disasm(code[a-BLOB:a-BLOB+4], a, count=1))
    if g: insns[a] = g[0]
    a += 4

# ---- 已知函数入口 (来自 sram_disasm.py: push{..lr} 且是 bl 目标/外部入口) ----
try:
    funcs_json = json.load(open("_analysis/sram_funcs.json", encoding="utf-8"))
except Exception:
    funcs_json = []
FUNC_ENTRIES = set(f["addr"] for f in funcs_json if f["prologue"])
EXT_ENTRIES  = set(f["addr"] for f in funcs_json if f["n_ext"] > 0)
ALL_ENTRIES  = set(f["addr"] for f in funcs_json)

def mmio_class(v):
    if v is None: return ""
    if 0xF0000000 <= v <= 0xFFFFFFFF: return "MMIO? F-space"
    if 0x30000000 <= v <= 0x3002FFFF: return "MMIO? 0x3000_xxxx"
    if 0x30000000 <= v <= 0x3FFFFFFF: return "MMIO? 0x3xxx"
    if 0x40000000 <= v <= 0x40120000: return "MMIO? 0x4000_xxxx"
    if 0x40000000 <= v <= 0x4FFFFFFF: return "MMIO? 0x4xxx"
    if 0xD0000000 <= v <= 0xDFFFFFFF: return "MMIO? 0xD000_xxxx"
    if 0x00000000 <= v < 0x02000000:  return "RAM?" 
    if 0x02000000 <= v < 0x02120000:  return "in C-core subimage"
    if 0x02120000 <= v < IMG_END:     return "in image"
    return ""

def is_mem(m, k):
    return m.operands[k].type == ARM_OP_MEM

def fmt_ops(ins):
    return ins.op_str

# ---------------- 常量传播遍历 ----------------
def walk(start, stop, regs=None, verbose=True, label=""):
    """从 start 顺序走到 stop, 打印注释; 返回 (文本行, 访问记录, 字面量记录)"""
    out = []
    acc = []          # (addr, kind, abs_addr, size, reg)
    lits = []         # (addr, value, how)
    R = dict(regs or {})
    a = start
    targets = set()
    # 预扫: 本区间内的分支目标 => 视为标签, 清空常量
    for x in range(start, stop, 4):
        ins = insns.get(x)
        if ins is None: continue
        if ins.mnemonic.startswith("b") or ins.mnemonic in ("cbz","cbnz"):
            t = ins.operands[-1]
            if t.type == ARM_OP_IMM:
                targets.add(t.imm)
            if ins.mnemonic in ("b","bx"): pass
    while a < stop:
        ins = insns.get(a)
        if ins is None:
            out.append("0x%08X  .word  0x%08X" % (a, u32(a) or 0))
            R.clear(); a += 4; continue
        if a in targets: R.clear()
        m = ins.mnemonic; o = ins.op_str
        ann = []
        # --- 处理 ---
        if m == "ldr" and is_mem(ins,1) and ins.operands[1].mem.base == ARM_REG_PC:
            tgt = a + 8 + ins.operands[1].mem.disp
            v = u32(tgt)
            rd = ins.operands[0].reg
            ann.append("=[0x%08X] 0x%08X %s" % (tgt, v or 0, mmio_class(v)))
            lits.append((a, tgt, v))
            if v is not None: R[rd] = v
        elif m in ("ldrb","ldrh","ldr","ldrsb","ldrsh") and is_mem(ins,1) \
             and ins.operands[1].mem.base != ARM_REG_PC:
            mb = ins.operands[1].mem
            base = mb.base; disp = mb.disp
            bv = R.get(base)
            if bv is not None:
                ea = (bv + disp) & 0xFFFFFFFF
                ann.append("[0x%08X] %s" % (ea, mmio_class(ea)))
                acc.append((a, m, ea, 4))
                if m in ("ldr","ldrb") and base in (13,14): pass
            if ins.operands[0].type == ARM_OP_REG:
                R.pop(ins.operands[0].reg, None)
        elif m in ("strb","strh","str") and is_mem(ins,1):
            mb = ins.operands[1].mem
            bv = R.get(mb.base)
            if bv is not None:
                ea = (bv + mb.disp) & 0xFFFFFFFF
                ann.append("[0x%08X] %s" % (ea, mmio_class(ea)))
                acc.append((a, m, ea, 4))
        elif m == "mov" or m == "mvn":
            oo = ins.operands
            if len(oo) == 2 and oo[1].type == ARM_OP_IMM:
                v = oo[1].imm & 0xFFFFFFFF
                if m == "mvn": v = (~v) & 0xFFFFFFFF
                R[oo[0].reg] = v
                if v >= 0x1000000 and mmio_class(v): ann.append("imm=0x%08X %s" % (v, mmio_class(v)))
            elif len(oo) == 2 and oo[1].type == ARM_OP_REG:
                if oo[1].reg in R: R[oo[0].reg] = R[oo[1].reg]
                else: R.pop(oo[0].reg, None)
        elif m in ("add","sub","and","orr","eor") and len(ins.operands) == 3:
            oo = ins.operands
            d, s1, s2 = oo[0], oo[1], oo[2]
            if d.type == ARM_OP_REG and s1.type == ARM_OP_REG and s1.reg in R:
                if s2.type == ARM_OP_IMM:
                    v1 = R[s1.reg]; v2 = s2.imm
                    v = {"add": v1+v2, "sub": v1-v2, "and": v1 & v2, "orr": v1 | v2, "eor": v1 ^ v2}[m] & 0xFFFFFFFF
                    R[d.reg] = v
                    if v >= 0x1000000 and mmio_class(v): ann.append("=0x%08X %s" % (v, mmio_class(v)))
                    if m == "add" and v1 == 0 and v2 >= 0x1000: ann.append("imm=0x%08X" % v2)
                elif s2.type == ARM_OP_REG and s2.reg in R:
                    v1, v2 = R[s1.reg], R[s2.reg]
                    v = {"add": v1+v2, "sub": v1-v2, "and": v1 & v2, "orr": v1 | v2, "eor": v1 ^ v2}[m] & 0xFFFFFFFF
                    R[d.reg] = v
                    if mmio_class(v): ann.append("=0x%08X %s" % (v, mmio_class(v)))
                else:
                    R.pop(d.reg, None)
        elif m in ("lsl","lsr","asr","ror") and len(ins.operands) == 3:
            oo = ins.operands
            if oo[1].type == ARM_OP_REG and oo[1].reg in R and oo[2].type == ARM_OP_IMM:
                v = R[oo[1].reg]; s = oo[2].imm
                v = {"lsl": (v << s), "lsr": (v >> s) if s else v, "asr": (v >> s) if s else v,
                     "ror": 0}[m] & 0xFFFFFFFF
                R[oo[0].reg] = v
        elif m in ("ldm","ldmia","pop"):
            for op in ins.operands:
                if op.type == ARM_OP_REG: R.pop(op.reg, None)
        elif m == "bl":
            t = ins.operands[-1]
            if t.type == ARM_OP_IMM:
                v = t.imm & 0xFFFFFFFF
                tag = ""
                if BLOB <= v < BEND: tag = "blob+0x%X" % (v - BLOB)
                elif SRAM <= v < SRAM + BLEN: tag = "sram+0x%X -> blob 0x%08X" % (v - SRAM, v - SRAM + BLOB)
                ann.append("-> 0x%08X %s" % (v, tag))
            R.clear()
        elif m in ("b","bx","blx") or (m.startswith("b")):
            R.clear()
        elif m in ("cmp","tst","teq","cmn"):
            pass
        # 打印
        line = "0x%08X  %-8s %-42s" % (a, m, o)
        if ann: line += "  ; " + " | ".join(ann)
        if label and a == start: pass
        out.append(line)
        a += 4
    return out, acc, lits


# ---------------- 任意镜像区间的反汇编/注释 (sram_annot_img) ----------------
_IMG_CACHE = {}
def img_insns(start, end):
    key = (start, end)
    if key in _IMG_CACHE: return _IMG_CACHE[key]
    m = {}
    a = start
    while a < end:
        o = a - BASE
        if o < 0 or o+4 > len(data): break
        g = list(md.disasm(data[o:o+4], a, count=1))
        if g: m[a] = g[0]
        a += 4
    _IMG_CACHE[key] = m
    return m

def walk_img(start, end):
    m = img_insns(start, end)
    R = {}
    out = []
    targets = set()
    for x in range(start, end, 4):
        ins = m.get(x)
        if ins and ins.mnemonic.startswith("b") and ins.operands and ins.operands[-1].type == ARM_OP_IMM:
            targets.add(ins.operands[-1].imm)
    a = start
    while a < end:
        ins = m.get(a)
        if ins is None:
            out.append("0x%08X  .word  0x%08X" % (a, u32(a) or 0)); a += 4; R.clear(); continue
        if a in targets: R.clear()
        mn = ins.mnemonic; o = ins.op_str; ann = []
        if mn == "ldr" and is_mem(ins,1) and ins.operands[1].mem.base == ARM_REG_PC:
            tgt = a + 8 + ins.operands[1].mem.disp; v = u32(tgt); rd = ins.operands[0].reg
            ann.append("=[0x%08X] 0x%08X %s" % (tgt, v or 0, mmio_class(v)))
            if v is not None: R[rd] = v
        elif mn in ("ldrb","ldrh","ldr","ldrsb","ldrsh") and is_mem(ins,1) and ins.operands[1].mem.base != ARM_REG_PC:
            mb = ins.operands[1].mem; bv = R.get(mb.base)
            if bv is not None:
                ea = (bv + mb.disp) & 0xFFFFFFFF
                ann.append("[0x%08X] %s" % (ea, mmio_class(ea)))
            if ins.operands[0].type == ARM_OP_REG: R.pop(ins.operands[0].reg, None)
        elif mn in ("strb","strh","str") and is_mem(ins,1):
            mb = ins.operands[1].mem; bv = R.get(mb.base)
            if bv is not None:
                ea = (bv + mb.disp) & 0xFFFFFFFF
                ann.append("[0x%08X] %s" % (ea, mmio_class(ea)))
        elif mn in ("mov","mvn"):
            oo = ins.operands
            if len(oo)==2 and oo[1].type == ARM_OP_IMM:
                v = oo[1].imm & 0xFFFFFFFF
                if mn=="mvn": v=(~v)&0xFFFFFFFF
                R[oo[0].reg]=v
                if v>=0x1000000 and mmio_class(v): ann.append("imm=0x%08X %s"%(v,mmio_class(v)))
            elif len(oo)==2 and oo[1].type==ARM_OP_REG:
                if oo[1].reg in R: R[oo[0].reg]=R[oo[1].reg]
                else: R.pop(oo[0].reg,None)
        elif mn in ("add","sub","and","orr","eor") and len(ins.operands)==3:
            oo=ins.operands; d,s1,s2=oo[0],oo[1],oo[2]
            if d.type==ARM_OP_REG and s1.type==ARM_OP_REG and s1.reg in R and s2.type==ARM_OP_IMM:
                v1=R[s1.reg]; v2=s2.imm
                v={"add":v1+v2,"sub":v1-v2,"and":v1&v2,"orr":v1|v2,"eor":v1^v2}[mn]&0xFFFFFFFF
                R[d.reg]=v
                if v>=0x1000000 and mmio_class(v): ann.append("=0x%08X %s"%(v,mmio_class(v)))
            elif d.type==ARM_OP_REG: R.pop(d.reg,None)
        elif mn in ("bl","blx","b","bx"):
            if mn=="bl":
                t=ins.operands[-1]
                if t.type==ARM_OP_IMM:
                    v=t.imm&0xFFFFFFFF; tag=""
                    if BLOB<=v<BEND: tag="BLOB+0x%X"%(v-BLOB)
                    elif SRAM<=v<SRAM+BLEN: tag="SRAM+0x%X"%(v-SRAM)
                    ann.append("-> 0x%08X %s"%(v,tag))
            R.clear()
        elif mn in ("ldm","ldmia","pop"):
            for op in ins.operands:
                if op.type==ARM_OP_REG: R.pop(op.reg,None)
        out.append("0x%08X  %-8s %-42s%s" % (a,mn,o,("  ; "+" | ".join(ann)) if ann else ""))
        a += 4
    return out

# ---------------- 主 ----------------
args = sys.argv[1:]
ALL_LITS = []
if "--all" in args:
    txt, acc, lits = walk(BLOB, BEND)
    for l in txt: print(l)
    ALL_LITS = lits
elif "--funcs" in args:
    spec = args[args.index("--funcs")+1]
    addrs = [int(x, 16) for x in spec.split(",")]
    for ad in addrs:
        # 找到函数范围: 从 sram_funcs.json 找
        rng = None
        for f in funcs_json:
            if f["addr"] == ad: rng = (f["addr"], f["end"]); break
        if rng is None: rng = (ad, min(ad + 0x100, BEND))
        print("\n===== 0x%08X .. 0x%08X  (sram alias 0x%08X)  %s =====" % (
            rng[0], rng[1], rng[0]-BLOB+SRAM,
            ("prologue" if rng[0] in FUNC_ENTRIES else "no-push-lr")))
        txt, acc, lits = walk(rng[0], rng[1])
        for l in txt: print(l)
        if acc:
            print("  -- 绝对地址访问 / MMIO --")
            for x in acc: print("     %s" % (x,))
elif "--range" in args:
    i = args.index("--range")
    s = int(args[i+1], 0); e = int(args[i+2], 0)
    print("\n===== range 0x%08X .. 0x%08X  (sram alias 0x%08X) =====" % (s, e, s-BLOB+SRAM))
    txt, acc, lits = walk(s, e)
    for l in txt: print(l)
    if acc:
        print("  -- 绝对地址访问 / MMIO --")
        for x in acc: print("     %s" % (x,))
elif "--img" in args:
    i = args.index("--img")
    s = int(args[i+1], 0); e = int(args[i+2], 0)
    print("\n===== IMAGE range 0x%08X .. 0x%08X =====" % (s, e))
    for l in walk_img(s, e): print(l)
elif "--mmio" in args:
    txt, acc, lits = walk(BLOB, BEND)
    ALL_LITS = lits
    print("===== blob 内所有绝对地址访问 (常量可解析的) =====")
    for x in acc:
        print("  0x%08X %-6s 0x%08X  %s" % (x[0], x[1], x[2], mmio_class(x[2])))
    print("\n===== 所有 pc 相对字面量加载 =====")
    for a, tgt, v in lits:
        print("  0x%08X -> [0x%08X] = 0x%08X  %s" % (a, tgt, v or 0, mmio_class(v)))
else:
    print("usage: --all | --funcs 0xADDR,.. | --mmio")

# ---------------- 指令内立即数型外设地址 ----------------
print("\n===== mov/movw 型大立即数 (可能是基址) =====")
seen = collections.Counter()
for a in sorted(insns):
    ins = insns[a]
    if ins.mnemonic in ("mov","movw","mvn"):
        for op in ins.operands:
            if op.type == ARM_OP_IMM:
                v = op.imm & 0xFFFFFFFF
                if v >= 0x1000000 and mmio_class(v):
                    print("  0x%08X  %-8s %-30s  -> 0x%08X %s" % (a, ins.mnemonic, ins.op_str, v, mmio_class(v)))