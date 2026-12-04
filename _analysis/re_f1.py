
import json, struct, collections, re, sys
from capstone import *
from capstone.arm import *

IMG = open('_analysis/p0_image.bin','rb').read()
BASE = 0x02000000
END  = BASE + len(IMG)
def w32(va):
    o = va - BASE
    if 0 <= o <= len(IMG)-4:
        return int.from_bytes(IMG[o:o+4],'little')
    return None
def inimg(va, n=4):
    o = va - BASE
    return 0 <= o and o+n <= len(IMG)

words = array_I = None
import array
arr = array.array('I')
arr.frombytes(IMG[:len(IMG)//4*4])
n = len(arr)
print("words", n)

push_lr = []
bl_sites = []   # (site_addr, target)
for i in range(n):
    w = arr[i]
    if (w & 0xFFFF4000) == 0xE92D4000:
        push_lr.append(BASE + i*4)
    if (w >> 24) == 0xEB:
        imm = w & 0xFFFFFF
        if imm & 0x800000: imm -= 0x1000000
        bl_sites.append((BASE + i*4, BASE + i*4 + 8 + (imm<<2)))
print("push_lr", len(push_lr), "bl", len(bl_sites))

bl_index = collections.defaultdict(list)
for site,tgt in bl_sites:
    bl_index[tgt].append(site)

entries = sorted(set(push_lr) | set(bl_index.keys()))
ent_set = set(entries)
print("entries", len(entries))

md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
md.detail = True

def decode_range(a0, a1, limit=6000):
    out=[]
    a=a0
    while a < a1 and len(out)<limit:
        got=False
        for ins in md.disasm(IMG[a-BASE:a-BASE+4], a, 1):
            out.append(ins); got=True
        if not got:
            break
        a += 4
    return out

TERM_MN = ('bx','b','pop','mov')
def is_term(ins):
    m = ins.mnemonic
    if m == 'bx' and ins.op_str.strip() in ('lr',): return True
    if m == 'pop' and 'pc' in ins.op_str: return True
    if m == 'mov' and ins.op_str.replace(' ','').startswith('pc,lr'): return True
    if m == 'ldm' and 'pc' in ins.op_str: return True
    return False

import bisect
def containing_entry(pc, maxdist=0x3000):
    i = bisect.bisect_right(entries, pc) - 1
    if i < 0: return None, 99
    e = entries[i]
    if pc - e > maxdist: return None, pc-e
    return e, pc-e

# funcs of interest: functions containing profile PCs + their entries
prof = json.load(open('_analysis/lv_supply_profile.json',encoding='utf-8'))['sat']
pc_addr = collections.defaultdict(list)
for a,(pc,w) in prof.items():
    pc_addr[int(pc,16)].append(int(a,16))
print("uniq pc", len(pc_addr))

pc_func = {}
bad = []
for pc in sorted(pc_addr):
    e,d = containing_entry(pc)
    pc_func[pc] = (e,d)
    if e is None: bad.append((pc,d))
print("unresolved pc", len(bad), [hex(p) for p,_ in bad[:10]])
for pc in [0x024E4D88,0x024C53D4,0x024C5630,0x025CD37C,0x0273F878,0x024E69CC,0x0254D590,0x0271DC38,0x024C75B0,0x024C9F90,0x024C741C,0x024F3118,0x025B026C,0x02740A30,0x025501D0,0x02551618,0x02551A90,0x0254F118,0x0254D050]:
    print("  pc %08X -> entry %s dist %s"%(pc, hex(pc_func[pc][0]) if pc_func[pc][0] else None, pc_func[pc][1]))

json.dump({"pc_func":{hex(k):[hex(v[0]) if v[0] else None, v[1]] for k,v in pc_func.items()}}, open('_analysis/re_f1_pcf.json','w'), indent=0)
print("saved re_f1_pcf.json")
