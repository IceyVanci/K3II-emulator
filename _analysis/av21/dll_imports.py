"""List kernel32/ntdll imports used by unicorn.dll and callers of exception-related APIs."""
import pefile

DLL = r"C:\Users\16454\AppData\Local\Programs\Python\Python313\Lib\site-packages\unicorn\lib\unicorn.dll"
pe = pefile.PE(DLL, fast_load=True)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    names = [imp.name.decode() if imp.name else "#%d" % imp.ordinal for imp in entry.imports]
    interesting = [n for n in names if any(k in n for k in ("Exception", "Unwind", "Virtual", "Alloc", "Protect", "Fiber", "Tls", "Stack", "Signal"))]
    print(dll, "total", len(names), "interesting:", ", ".join(interesting))
    for imp in entry.imports:
        nm = imp.name.decode() if imp.name else "#%d" % imp.ordinal
        if nm in ("AddVectoredExceptionHandler", "RemoveVectoredExceptionHandler", "SetUnhandledExceptionFilter", "RtlAddFunctionTable", "RtlVirtualUnwind"):
            print("   %-36s IAT RVA 0x%x" % (nm, imp.address - pe.OPTIONAL_HEADER.ImageBase))
