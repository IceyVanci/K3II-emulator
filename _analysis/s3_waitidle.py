
"""s3_waitidle.py —— 静态拆解 0x026C391C（wait_all_idle）里的全部等待块。

实测形态：函数体被「块」串起来（b 跳到下一块）：
    块首:       mov r0,#1
                bl  0x0270BF34      <- delay(1)
                ldr r0,[r4,#off]    <- 取对象 +off 处的子对象
                bl  <pred>          <- 忙谓词
                cmp r0,#0
                bne 块首            <- while(pred) delay(1)
                b   下一块
"""
import sys, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

BASE = 0x02000000
IMG = open("_analysis/p0_image.bin", "rb").read()
MD = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def dec(addr, n):
    off = addr - BASE
    return list(MD.disasm(IMG[off:off + 4 * n], addr))

def imm(s):
    try:
        t = s.split("#")[-1].strip().rstrip("]").rstrip(",").strip()
        return int(t, 0)
    except Exception:
        return None

def word_at(a):
    off = a - BASE
    if 0 <= off <= len(IMG) - 4:
        return int.from_bytes(IMG[off:off + 4], "little")
    return None

def describe_pred(paddr, maxn=16):
    ins = dec(paddr, maxn)
    base = None; offs = []; masks = []; rows = []
    for i in ins:
        rows.append("%08X  %-7s %s" % (i.address, i.mnemonic, i.op_str))
        if i.mnemonic == "ldr" and "[pc" in i.op_str and "#" in i.op_str:
            w = word_at(i.address + 8 + imm(i.op_str))
            if base is None and w is not None: base = w
        elif i.mnemonic == "ldr" and i.op_str.startswith("r0, [r0"):
            offs.append(imm(i.op_str) if "#" in i.op_str else 0)
        elif i.mnemonic.startswith("and") and "#" in i.op_str:
            masks.append(imm(i.op_str))
        elif i.mnemonic == "cmp" and "#" in i.op_str:
            masks.append(imm(i.op_str))
        if i.mnemonic == "bx" and i.op_str == "lr": break
        if i.mnemonic.startswith("pop") and "pc" in i.op_str: break
    return {"base": base, "offs": offs, "masks": masks, "asm": rows}

DELAY = 0x0270BF34

def scan(start=0x026C391C, end=0x026C3C00):
    ins = dec(start, (end - start) // 4)
    blocks = []
    for k, i in enumerate(ins):
        if not (i.mnemonic == "mov" and i.op_str == "r0, #1"): continue
        if k + 1 >= len(ins): continue
        nx = ins[k + 1]
        if not (nx.mnemonic == "bl" and imm(nx.op_str) == DELAY): continue
        blk = {"head": i.address, "obj_off": None, "pred": None, "bne": None, "next": None}
        j = k + 2
        while j < len(ins) and j < k + 12:
            ii = ins[j]
            if ii.mnemonic == "ldr" and ii.op_str.startswith("r0, [r4"):
                if "#" in ii.op_str: blk["obj_off"] = imm(ii.op_str)
            elif ii.mnemonic == "bl" and blk["pred"] is None and "#" in ii.op_str:
                blk["pred"] = imm(ii.op_str)
            elif ii.mnemonic == "bne" and "#" in ii.op_str:
                blk["bne"] = imm(ii.op_str)
                j += 1
                while j < len(ins) and j < k + 16:
                    jj = ins[j]
                    if jj.mnemonic == "b" and "#" in jj.op_str:
                        blk["next"] = imm(jj.op_str); break
                    if jj.mnemonic.startswith("pop") and "pc" in jj.op_str: break
                    if jj.mnemonic == "bx" and jj.op_str == "lr": break
                    j += 1
                break
            j += 1
        b = dict(blk)
        if blk["pred"]:
            d = describe_pred(blk["pred"])
            b.update(pred_base=d["base"], pred_offs=d["offs"], pred_masks=d["masks"], pred_asm=d["asm"])
        blocks.append(b)
    return blocks

if __name__ == "__main__":
    bl = scan()
    print("=== 0x026C391C 内的等待块 = %d 个 ===" % len(bl))
    print("序 块首      对象偏移  谓词入口   谓词基址   读偏移   掩码/比较   下一块")
    for n, b in enumerate(bl, 1):
        print("%-3d %08X %-9s %-10s %-10s %-9s %-12s %s" % (
            n, b["head"],
            ("+%#x" % b["obj_off"]) if b["obj_off"] is not None else "?",
            ("%08X" % b["pred"]) if b["pred"] else "?",
            ("%08X" % b["pred_base"]) if b.get("pred_base") else "?",
            ",".join("%#x" % o for o in (b.get("pred_offs") or [])) or "-",
            ",".join(str(m) for m in (b.get("pred_masks") or [])) or "-",
            ("%08X" % b["next"]) if b["next"] else "END"))
    uniq = {}
    for b in bl:
        if b.get("pred_base") is not None:
            uniq.setdefault(b["pred_base"], []).append(b)
    print("\n=== 去重「忙寄存器」基址 = %d 个 ===" % len(uniq))
    for base, lst in sorted(uniq.items()):
        offs = sorted(set(o for x in lst for o in (x.get("pred_offs") or []) if o is not None))
        masks = sorted(set(m for x in lst for m in (x.get("pred_masks") or []) if m is not None))
        print("   0x%08X 块数=%d 读偏移=%s 掩码=%s" % (base, len(lst), offs, masks))
    json.dump(bl, open("_analysis/s3_waitidle_blocks.json", "w"), indent=1)
