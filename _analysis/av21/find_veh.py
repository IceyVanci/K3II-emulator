"""Locate unicorn.dll VEH registration and inspect its handler (evidence for lazy-commit mechanism)."""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from capstone.x86_const import X86_OP_MEM, X86_REG_RIP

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
print("IAT entries:", {nm: hex(rva) for rva, nm in want.items()})

img = pe.get_memory_mapped_image()
text_end = 0x6f8200
md = Cs(CS_ARCH_X86, CS_MODE_64)
md.detail = True
calls = []
for ins in md.disasm(img[0x1000:text_end], 0x1000):
    if ins.mnemonic not in ("call", "jmp"):
        continue
    ops = ins.operands
    if len(ops) == 1 and ops[0].type == X86_OP_MEM and ops[0].mem.base == X86_REG_RIP:
        target = ins.address + ins.size + ops[0].mem.disp
        if target in want:
            calls.append((ins.address, want[target]))
for a, nm in calls:
    print("  %s call at RVA 0x%x" % (nm, a))


def pd_func(rva):
    for f in (getattr(pe, "DIRECTORY_ENTRY_EXCEPTION", None) or []):
        if f.struct.BeginAddress <= rva < f.struct.EndAddress:
            return f.struct.BeginAddress, f.struct.EndAddress
    return None


for a, nm in calls:
    if nm == "AddVectoredExceptionHandler":
        print("--- around AddVectoredExceptionHandler call 0x%x (fn %s)" % (a, pd_func(a)))
        lo = a - 0x60
        for ins in md.disasm(img[lo:a + 0x30], lo):
            mark = " <== CALL" if ins.address == a else ""
            print("  %08x  %-22s %s %s%s" % (ins.address, ins.bytes.hex(), ins.mnemonic, ins.op_str, mark))
