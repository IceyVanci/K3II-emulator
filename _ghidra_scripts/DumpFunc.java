// DumpFunc.java - 反汇编区间 -> 建函数 -> 反编译
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;

public class DumpFunc extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 1) { println("need addr"); return; }
        long a = Long.parseLong(args[0].replace("0x",""), 16);
        int nbytes = args.length > 1 ? Integer.parseInt(args[1]) : 512;
        Address addr = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(a);
        Address cur = addr;
        Address end = addr.add(nbytes);
        int guard = 0;
        while (cur.compareTo(end) < 0 && guard++ < 5000) {
            if (!disassemble(cur)) break;
            Instruction ins = getInstructionAt(cur);
            if (ins == null) break;
            cur = cur.add(ins.getLength());
        }
        println("反汇编到 " + cur + "，共 " + guard + " 条");
        Function f = getFunctionAt(addr);
        if (f == null) { f = createFunction(addr, null); println("createFunction -> " + (f == null ? "失败" : f.getName())); }
        if (f == null) { println("函数创建失败"); return; }
        DecompInterface di = new DecompInterface();
        di.openProgram(currentProgram);
        DecompileResults r = di.decompileFunction(f, 90, monitor);
        if (r == null || !r.decompileCompleted()) { println("反编译失败"); return; }
        println("=== C 伪代码 ===");
        println(r.getDecompiledFunction().getC());
    }
}