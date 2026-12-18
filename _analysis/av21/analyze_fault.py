"""Statically analyse the AV site inside unicorn.dll (RVA given on argv)."""
import sys
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

DLL = r"C:\Users\16454\AppData\Local\Programs\Python\Python313\Lib\site-packages\unicorn\lib\unicorn.dll"


def main():
    rva = int(sys.argv[1], 0) if len(sys.argv) > 1 else 0x379d0
    back = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x40
    ahead = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x40
    pe = pefile.PE(DLL, fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"],
                                           pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXCEPTION"]])
    base = pe.OPTIONAL_HEADER.ImageBase
    print("DLL", DLL)
    print("ImageBase 0x%x  SizeOfImage 0x%x" % (base, pe.OPTIONAL_HEADER.SizeOfImage))
    for s in pe.sections:
        name = s.Name.rstrip(b"\x00").decode("ascii", "replace")
        lo, hi = s.VirtualAddress, s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData)
        if lo <= rva < hi:
            print("section: %s RVA 0x%x..0x%x raw 0x%x len 0x%x  (target=+0x%x)" % (name, lo, hi, s.PointerToRawData, s.SizeOfRawData, rva - lo))
    # nearest exports
    exps = []
    for sym in getattr(pe, "DIRECTORY_ENTRY_EXPORT", None).symbols if getattr(pe, "DIRECTORY_ENTRY_EXPORT", None) else []:
        exps.append((sym.address, sym.name.decode() if sym.name else "#%d" % sym.ordinal))
    exps.sort()
    before = [e for e in exps if e[0] <= rva]
    after = [e for e in exps if e[0] > rva]
    print("exports total", len(exps))
    print("nearest export before:", ("0x%x %s" % before[-1]) if before else None)
    print("nearest export after: ", ("0x%x %s" % after[0]) if after else None)
    # pdata function containing rva
    pdata = getattr(pe, "DIRECTORY_ENTRY_EXCEPTION", None) or []
    hits = [(f.struct.BeginAddress, f.struct.EndAddress, f.struct.UnwindData) for f in pdata if f.struct.BeginAddress <= rva < f.struct.EndAddress]
    print("pdata entries", len(pdata), "containing:", [("0x%x..0x%x unwind 0x%x" % h) for h in hits])
    # disassemble
    start_rva = rva - back
    try:
        start_off = pe.get_offset_from_rva(start_rva)
        code = pe.get_memory_mapped_image()[start_rva:rva + ahead]
    except Exception as e:
        print("map err", e)
        return
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    print("--- disasm RVA 0x%x..0x%x" % (start_rva, rva + ahead))
    for ins in md.disasm(code, start_rva):
        mark = " <== FAULT" if ins.address == rva else (" <-- +" if ins.address == rva - 1 else "")
        print("  %08x  %-24s %s %s%s" % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str, mark))


if __name__ == "__main__":
    main()
