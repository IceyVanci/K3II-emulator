
import sys
sys.path.insert(0,".")
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
cands = {
 "LDRT r0,[r1]": [0xE4510000, 0xE4D10000, 0xE6510000],
 "STRT r0,[r1]": [0xE4410000, 0xE4C10000, 0xE6410000],
}
for want, ws in cands.items():
    for w in ws:
        ins=list(md.disasm(w.to_bytes(4,"little"),0))
        txt = ins[0].mnemonic+" "+ins[0].op_str if ins else "??"
        mark = "  <<< 用这个" if txt.replace(" ","").startswith(want.split()[0].lower()) and "r0, [r1]" in txt.replace(" "," ").replace(",",", ") or want.split()[0].lower() in txt else ""
        print("%s  %08X -> %-28s" % (want, w, txt))
