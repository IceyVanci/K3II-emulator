"""Disassemble a function/RVA range in unicorn.dll; list exports and pdata entry."""
import sys
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

DLL = r"C:\Users\16454\AppData\Local\Programs\Python\Python313\Lib\site-packages\unicorn\lib\unicorn.dll"


def load():
    pe = pefile.PE(DLL, fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"],
                                           pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXCEPTION"],
                                           pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DEBUG"]])
    return pe


def exports(pe):
    out = []
    exp = getattr(pe, "DIRECTORY_ENTRY_EXPORT", None)
    if exp:
        for s in exp.symbols:
            out.append((s.address, s.name.decode() if s.name else "#%d" % s.ordinal))
    out.sort()
    return out


def pd_func(pe, rva):
    for f in (getattr(pe, "DIRECTORY_ENTRY_EXCEPTION", None) or []):
        if f.struct.BeginAddress <= rva < f.struct.EndAddress:
            return f.struct.BeginAddress, f.struct.EndAddress
    return None


def dis(pe, lo, hi, base_rva=None):
    img = pe.get_memory_mapped_image()
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    for ins in md.disasm(img[lo:hi], lo):
        print("  %08x  %-22s %s %s" % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str))


if __name__ == "__main__":
    pe = load()
    cmd = sys.argv[1]
    if cmd == "exports":
        for a, n in exports(pe):
            print("  0x%06x  %s" % (a, n))
        dbg = getattr(pe, "DIRECTORY_ENTRY_DEBUG", None) or []
        for d in dbg:
            print("DEBUG", d.struct.Type, d.struct.AddressOfRawData, d.struct.PointerToRawData, d.struct.SizeOfData)
    elif cmd == "dis":
        lo = int(sys.argv[2], 0)
        hi = int(sys.argv[3], 0) if len(sys.argv) > 3 else lo + 0x100
        p = pd_func(pe, lo)
        print("pdata:", ("0x%x..0x%x" % p) if p else None)
        dis(pe, lo, hi)
    elif cmd == "fn":
        rva = int(sys.argv[2], 0)
        p = pd_func(pe, rva)
        if not p:
            print("no pdata for 0x%x" % rva)
        else:
            print("fn 0x%x..0x%x" % p)
            dis(pe, p[0], p[1])
