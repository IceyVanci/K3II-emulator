"""Raw-byte scan for RIP-relative indirect calls to exception/VirtualAlloc imports."""
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64

DLL = r"C:\Users\16454\AppData\Local\Programs\Python\Python313\Lib\site-packages\unicorn\lib\unicorn.dll"
pe = pefile.PE(DLL, fast_load=True)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                                       pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXCEPTION"]])
iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    for imp in entry.imports:
        nm = imp.name.decode() if imp.name else "#%d" % imp.ordinal
        iat[imp.address - pe.OPTIONAL_HEADER.ImageBase] = nm
want = {rva: nm for rva, nm in iat.items() if nm in (
    "AddVectoredExceptionHandler", "RemoveVectoredExceptionHandler", "SetUnhandledExceptionFilter",
    "VirtualAlloc", "VirtualFree", "VirtualProtect", "VirtualQuery")}
img = bytes(pe.get_memory_mapped_image())
hits = []
for i in range(0x1000, 0x6f81fa):
    if img[i] == 0xFF and img[i + 1] in (0x15, 0x25):
        disp = struct.unpack_from("<i", img, i + 2)[0]
        target = i + 6 + disp
        if target in want:
            hits.append((i, want[target], "call" if img[i + 1] == 0x15 else "jmp"))
for h in hits:
    print("  0x%x %s %s" % h)


def pd_func(rva):
    for f in (getattr(pe, "DIRECTORY_ENTRY_EXCEPTION", None) or []):
        if f.struct.BeginAddress <= rva < f.struct.EndAddress:
            return f.struct.BeginAddress, f.struct.EndAddress
    return None


md = Cs(CS_ARCH_X86, CS_MODE_64)
for a, nm, kind in hits:
    if nm == "AddVectoredExceptionHandler":
        p = pd_func(a)
        print("--- around 0x%x in fn %s" % (a, ("0x%x..0x%x" % p) if p else None))
        if p:
            for ins in md.disasm(img[p[0]:min(p[1], p[0] + 0x300)], p[0]):
                mark = " <== CALL" if ins.address == a else ""
                print("  %08x  %-22s %s %s%s" % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str, mark))
