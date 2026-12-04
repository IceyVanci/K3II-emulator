
"""s3_analyze.py —— 读 s3_trace_*.bin，出「停止点 + 调用链 + 栈回溯 + 事件」报告。"""
import sys, json, bisect, collections
from array import array
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

BASE = 0x02000000
IMG = open("_analysis/p0_image.bin", "rb").read()
MD = Cs(CS_ARCH_ARM, CS_MODE_ARM)
TB = 0x409F8008 + 68 * 0xF0
LVS_OBJ = 0x40A02B28
STUB = 0x0F000FF0

def dis1(addr, n=1):
    off = addr - BASE
    if off < 0 or off + 4 > len(IMG): return "<no-code %08X>" % addr
    out = ["%08X  %-7s %s" % (i.address, i.mnemonic, i.op_str)
           for i in MD.disasm(IMG[off:off + n * 4], addr)]
    return " | ".join(out) if out else "<undecodable %08X>" % addr

CM = json.load(open("_analysis/s1_callmap.json"))
CSITES = {}
for k, v in CM["bl"].items():
    CSITES[int(k, 16)] = v[0] if v else 0
CTARGETS = sorted(set(CSITES.values()))
def func_of(pc):
    i = bisect.bisect_right(CTARGETS, pc)
    return CTARGETS[i - 1] if i > 0 else 0

def load(tag):
    raw = open("_analysis/s3_trace_%s.bin" % tag, "rb").read()
    n = len(raw) // 12
    P = array('I'); SP = array('I'); LR = array('I')
    P.frombytes(raw[0:4*n]); SP.frombytes(raw[4*n:8*n]); LR.frombytes(raw[8*n:12*n])
    meta = json.load(open("_analysis/s3_meta_%s.json" % tag))
    return P, SP, LR, meta

class Ctx:
    def __init__(self, P, SP, LR, meta):
        self.P, self.SP, self.LR, self.meta = P, SP, LR, meta
        self.N = len(P)
        # 调用点出现索引表（只记 BL 调用点，量小）
        self.occ = collections.defaultdict(list)
        for i, a in enumerate(P):
            if a in CSITES: self.occ[a].append(i)
    def last_call_before(self, addr, idx):
        lst = self.occ.get(addr)
        if not lst: return None
        j = bisect.bisect_right(lst, idx) - 1
        return lst[j] if j >= 0 else None
    def chain(self, idx, maxf=16):
        """用「LR = 当前最内层函数的返回地址」精确回推调用链。"""
        out = []; i = idx; seen = set()
        for _ in range(maxf):
            ret = self.LR[i]
            cs = ret - 4
            if cs not in CSITES: 
                out.append(("<-断<-", i, ret, None, None)); break
            j = self.last_call_before(cs, i)
            if j is None:
                out.append(("<-无记录<-", i, ret, cs, None)); break
            if j in seen: break
            seen.add(j)
            out.append((None, i, ret, cs, j))
            i = j
        return out
