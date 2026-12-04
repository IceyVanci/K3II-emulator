
// Q.java - 通用查询：xrefs / decomp / findimm / fncount / info
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import ghidra.program.model.scalar.Scalar;
import ghidra.program.model.mem.Memory;

public class Q extends GhidraScript {
    Address addr(long a) {
        return currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(a);
    }
    long parse(String s) { return Long.parseLong(s.replace("0x","").replace("0X",""), 16); }

    @Override
    public void run() throws Exception {
        String[] a = getScriptArgs();
        if (a.length < 1) { println("用法: Q <mode> [args]"); return; }
        String mode = a[0];
        if (mode.equals("xrefs")) doXrefs(parse(a[1]));
        else if (mode.equals("decomp")) doDecomp(parse(a[1]));
        else if (mode.equals("findimm")) doFindImm(parse(a[1]));
        else if (mode.equals("fncount")) println("函数总数: " + currentProgram.getFunctionManager().getFunctionCount());
        else if (mode.equals("info")) doInfo(parse(a[1]));
        else println("未知模式: " + mode);
    }

    void doXrefs(long target) throws Exception {
        Address t = addr(target);
        ReferenceManager rm = currentProgram.getReferenceManager();
        ReferenceIterator it = rm.getReferencesTo(t);
        int n = 0;
        println("=== 指向 0x" + Long.toHexString(target) + " 的引用 ===");
        while (it.hasNext() && n < 200) {
            Reference r = it.next();
            Address from = r.getFromAddress();
            Function f = getFunctionContaining(from);
            String fn = (f == null) ? "<无函数>" : (f.getName() + " @0x" + Long.toHexString(f.getEntryPoint().getOffset()));
            println("  " + from + "  type=" + r.getReferenceType() + "  in=" + fn);
            n++;
        }
        println("引用总数: " + n);
        if (n == 0) {
            Memory mem = currentProgram.getMemory();
            Address base = t.subtract(0x20);
            println("附近 0x60 字节:");
            for (int row = 0; row < 6; row++) {
                StringBuilder sb = new StringBuilder();
                sb.append(String.format("%08x:", base.add(row*16).getOffset()));
                for (int i = 0; i < 16; i++) {
                    try { sb.append(String.format(" %02x", mem.getByte(base.add(row*16+i)) & 0xff)); }
                    catch (Exception e) { sb.append(" ??"); }
                }
                println("  " + sb.toString());
            }
        }
    }

    void doDecomp(long target) throws Exception {
        Address t = addr(target);
        Function f = getFunctionAt(t);
        if (f == null) f = getFunctionContaining(t);
        if (f == null) {
            Address cur = t;
            for (int i = 0; i < 800; i++) {
                if (!disassemble(cur)) break;
                Instruction ins = getInstructionAt(cur);
                if (ins == null) break;
                cur = cur.add(ins.getLength());
            }
            f = createFunction(t, null);
        }
        if (f == null) { println("无法建立函数"); return; }
        println("函数: " + f.getName() + " @0x" + Long.toHexString(f.getEntryPoint().getOffset()) + "  size=" + f.getBody().getNumAddresses());
        DecompInterface di = new DecompInterface();
        di.openProgram(currentProgram);
        DecompileResults r = di.decompileFunction(f, 120, monitor);
        if (r == null || !r.decompileCompleted()) { println("反编译失败"); return; }
        println("=== C 伪代码 ===");
        println(r.getDecompiledFunction().getC());
    }

    void doFindImm(long value) throws Exception {
        println("=== 搜索立即数 0x" + Long.toHexString(value) + " ===");
        InstructionIterator it = currentProgram.getListing().getInstructions(true);
        int n = 0;
        while (it.hasNext() && n < 120) {
            Instruction ins = it.next();
            for (int op = 0; op < ins.getNumOperands() && n < 120; op++) {
                Object[] objs = ins.getOpObjects(op);
                for (int k = 0; k < objs.length && n < 120; k++) {
                    if (objs[k] instanceof Scalar) {
                        long v = ((Scalar)objs[k]).getUnsignedValue();
                        if (v == value) {
                            Function f = getFunctionContaining(ins.getAddress());
                            println("  " + ins.getAddress() + "  " + ins.toString() + "  in=" + (f==null?"<无函数>":f.getName()));
                            n++;
                        }
                    }
                }
            }
        }
        println("命中: " + n);
    }

    void doInfo(long target) throws Exception {
        Address t = addr(target);
        println("地址 0x" + Long.toHexString(target));
        Function f = getFunctionContaining(t);
        println("  函数: " + (f==null?"<无>":f.getName()+" @0x"+Long.toHexString(f.getEntryPoint().getOffset())));
        Instruction ins = getInstructionAt(t);
        println("  指令: " + (ins==null?"<无>":ins.toString()));
    }
}
