# -*- coding: utf-8 -*-
"""sram_disasm.py - 全量逐字 ARM 反汇编 0x020DAC60..0x020E84F8, 聚合函数边界 + 调用图。

用法:  & $PY -u _analysis/sram_disasm.py 2>&1 | Out-File -FilePath _analysis/sram_disasm.txt -Encoding utf8
输出:  _analysis/sram_disasm.txt / _analysis/sram_funcs.json
"""
import sys, json, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB
from capstone.arm import ARM_OP_REG, ARM_OP_IMM, ARM_OP_MEM, ARM_REG_PC, ARM_REG_LR

IMG   = "_analysis/p0_image.bin"
BASE  = 0x02000000
BLOB  = 0x020DAC60
BLEN  = 0xD898
BEND  = BLOB + BLEN
SRAM  = 0x01002400
SRAM_END = SRAM + BLEN
data = open(IMG, "rb").read()

def u32(a):
    o = a - BASE
    if o < 0 or o + 4 > len(data): return None
    return int.from_bytes(data[o:o+4], "little")

code = data[BLOB-BASE:BLOB-BASE+BLEN]
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail = True

insns = {}
undecodable = []
a = BLOB
while a < BEND:
    g = list(md.disasm(code[a-BLOB:a-BLOB+4], a, count=1))
    if g: insns[a] = g[0]
    else: undecodable.append((a, code[a-BLOB:a-BLOB+4].hex()))
    a += 4
print("blob 0x%08X..0x%08X len=0x%X  sram alias 0x%08X..0x%08X" % (BLOB, BEND, BLEN, SRAM, SRAM_END))
print("words=%d decoded=%d undecodable=%d" % (BLEN//4, len(insns), len(undecodable)))
for x in undecodable[:40]: print("   UNDEC 0x%08X %s" % x)

def ml(ins): return ins.mnemonic
def ol(ins): return ins.op_str

prologues, pool_loads, pool_targets, adr_targets, bls, bxlr, blx_reg = [], {}, collections.Counter(), {}, {}, [], []
for a in sorted(insns):
    ins = insns[a]; m = ins.mnemonic; o = ins.op_str
    if m in ("push","stmdb") and "lr" in o: prologues.append(a)
    if m in ("bl","blx"):
        t = ins.operands[-1]
        if t.type == ARM_OP_IMM:
            tgt = t.imm & 0xFFFFFFFF
            bls[a] = tgt
            if m == "blx" and (tgt & 1): blx_reg.append((a, tgt, "blx imm odd"))
        else:
            blx_reg.append((a, None, "blx reg " + o))
    if m == "ldr" and len(ins.operands) >= 2 and ins.operands[0].type == ARM_OP_REG \
       and ins.operands[1].type == ARM_OP_MEM and ins.operands[1].mem.base == ARM_REG_PC:
        tgt = a + 8 + ins.operands[1].mem.disp
        pool_loads[a] = (ins.operands[0].reg, tgt); pool_targets[tgt] += 1
    if m in ("add","sub") and len(ins.operands) == 3:
        oo = ins.operands
        if oo[1].type == ARM_OP_REG and oo[1].reg == ARM_REG_PC and oo[2].type == ARM_OP_IMM:
            adr_targets[a] = (oo[0].reg, a + 8 + (oo[2].imm if m=="add" else -oo[2].imm))
    if m == "bx" and ins.operands and ins.operands[0].type == ARM_OP_REG and ins.operands[0].reg == ARM_REG_LR:
        bxlr.append(a)

print("push/stmdb lr=%d  bl/blx=%d  poolload=%d distinctpool=%d  adr=%d  bx lr=%d  blx=%d"
      % (len(prologues), len(bls), len(pool_loads), len(pool_targets), len(adr_targets), len(bxlr), len(blx_reg)))
print("blx details:", [(hex(x), hex(y) if y else None, z) for x, y, z in blx_reg])

pt = sorted(pool_targets); runs = []; i = 0
while i < len(pt):
    j = i
    while j+1 < len(pt) and pt[j+1] == pt[j]+4: j += 1
    runs.append((pt[i], pt[j]+4)); i = j+1
print("pool ranges=%d bytes=%d" % (len(runs), sum(b-a for a, b in runs)))

# 整镜像扫描: bl 目标落在 SRAM 窗口 = 从外部进入 blob 的入口
ext = collections.defaultdict(list)
for aa in range(BASE, BASE + len(data) - 4, 4):
    w = int.from_bytes(data[aa-BASE:aa-BASE+4], "little")
    if (w & 0x0F000000) == 0x0B000000:      # bl (cond=AL/others low nibble)
        imm = w & 0x00FFFFFF
        if imm & 0x800000: imm -= 0x1000000
        tgt = (aa + 8 + (imm << 2)) & 0xFFFFFFFF
        if SRAM <= tgt < SRAM_END:
            ext[tgt - SRAM + BLOB].append(aa)
print("external bl -> sram window: %d sites, %d distinct entries" % (sum(len(v) for v in ext.values()), len(ext)))

pool_vals_in_blob = set(t for t in pt if BLOB <= t < BEND)
bl_in_blob = set(t for t in bls.values() if BLOB <= t < BEND)
adr_in = set(t for (r, t) in adr_targets.values() if BLOB <= t < BEND)
entries = sorted(set([x for x in prologues] + list(bl_in_blob) + list(pool_vals_in_blob) + list(adr_in) + list(ext.keys())))
print("candidate entries:", len(entries))

def is_prologue(a):
    ins = insns.get(a); return bool(ins and ins.mnemonic in ("push","stmdb") and "lr" in ins.op_str)

def term(ins):
    m = ins.mnemonic; o = ins.op_str
    if m == "bx" and o == "lr": return "ret"
    if m == "pop" and "pc" in o: return "ret"
    if m == "ldm" and "pc" in o: return "ret"
    if m == "mov" and o.replace(" ","") in ("pc,lr","r15,lr"): return "ret"
    if m == "b": return "tail"
    if m in ("udf","svc"): return "trap"
    if m == "b" and ins.mnemonic.startswith("b"): return "tail"
    return None

funcs = []
for idx, e in enumerate(entries):
    nxt = entries[idx+1] if idx+1 < len(entries) else BEND
    terms = []
    a = e
    while a < nxt:
        ins = insns.get(a)
        if ins is None: break
        t = term(ins)
        if t: terms.append((a, t))
        a += 4
    body_end = terms[-1][0] + 4 if terms else nxt
    callers = sorted(c for c, t in bls.items() if t == e)
    callees = sorted(set(t for c, t in bls.items() if e <= c < body_end))
    expl = ext.get(e, [])
    funcs.append(dict(addr=e, span=nxt-e, end=body_end, bodylen=body_end-e, prologue=is_prologue(e),
        head=(insns[e].mnemonic + " " + insns[e].op_str) if e in insns else None,
        n_callers=len(set(callers)), callers=["0x%08X"%c for c in callers],
        n_ext=len(expl), ext=["0x%08X"%c for c in expl],
        callees=["0x%08X"%c for c in callees], n_callees=len(callees),
        n_terms=len(terms), last_term=("0x%08X"%terms[-1][0]) if terms else None))
json.dump(funcs, open("_analysis/sram_funcs.json","w",encoding="utf-8"), indent=1)

print("\n===== 函数清单 (%d) =====" % len(funcs))
print("%-10s %-10s %5s %5s %4s %4s %4s %-30s %s" % ("entry","bodyend","span","body","prlg","inbl","ext","head","lastterm"))
for f in funcs:
    print("%-10s %-10s %5d %5d %4d %4d %4d %-30s %s" % ("0x%08X"%f["addr"],"0x%08X"%f["end"],
        f["span"],f["bodylen"],1 if f["prologue"] else 0,f["n_callers"],f["n_ext"],(f["head"] or "")[:30],f["last_term"]))

# 覆盖分析
cov = [False]*(BLEN//4)
for f in funcs:
    for a in range(f["addr"], min(f["addr"]+f["span"], BEND), 4):
        cov[(a-BLOB)//4] = True
i=0; gaps=[]
while i < len(cov):
    if not cov[i]:
        j=i
        while j+1 < len(cov) and not cov[j+1]: j+=1
        gaps.append((BLOB+i*4, BLOB+(j+1)*4)); i=j+1
    else: i+=1
print("\n===== 无函数覆盖区间: %d 段 %d 字节 =====" % (len(gaps), sum(b-a for a,b in gaps)))
for x,y in gaps:
    print("   0x%08X..0x%08X (%d) %s" % (x,y,y-x, data[x-BASE:x-BASE+16].hex()))

# 字面量池明细
print("\n===== 字面量池明细 =====")
for s,e2 in runs:
    print("  pool 0x%08X..0x%08X: %s" % (s,e2," ".join("%08X"%u32(x) for x in range(s,e2,4))))

print("\n===== 校验 0x020DAF38 =====")
for a in range(0x020DAF38, 0x020DAF38+0x28, 4):
    ins = insns.get(a); print("0x%08X  %-8s %s" % (a, ins.mnemonic, ins.op_str))
print("\n===== blob 头 0x020DAC60 =====")
for a in range(BLOB, BLOB+0x60, 4):
    ins = insns.get(a); print("0x%08X  %-8s %s" % (a, ins.mnemonic, ins.op_str))
