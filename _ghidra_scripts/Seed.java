
// Seed.java - 为 raw binary 播种代码入口，让后续自动分析能展开
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;

public class Seed extends GhidraScript {
    // 已知代码地址（来自本项目实测）
    static final long[] SEEDS = {
        0x02000000L, 0x02000018L, 0x02000048L, 0x02000200L,
        0x02086D5CL, 0x02089354L, 0x02088EE4L, 0x02088A24L,
        0x0208FDBCL,
        0x021365E0L, 0x0213EBA4L, 0x0213EC4CL, 0x0213ED38L,
        0x0213F068L, 0x0213F0C8L, 0x0213F3D8L, 0x02151BACL,
        0x02151A2CL, 0x02153550L, 0x021537F0L, 0x02131720L,
        0x022EC29CL, 0x022F5464L, 0x022F5478L,
        0x02308258L, 0x0230827CL,
        0x0247D489L,
        0x024C49ECL, 0x024C5388L, 0x024C53A0L, 0x024C53B4L, 0x024C53D0L,
        0x024D8640L, 0x024DA594L, 0x024DD37CL, 0x024DDE3CL,
        0x024E4D68L, 0x024E4D70L, 0x024E4D84L, 0x024E4DD4L, 0x024E4E90L,
        0x024E4F30L, 0x024F3100L, 0x024F3BF0L, 0x024F4ABCL,
        0x025184F8L, 0x025186FCL, 0x02518734L, 0x025188D0L, 0x025189A8L,
        0x02518B10L, 0x02518BECL, 0x02524C08L, 0x02524C98L,
        0x02544CB8L, 0x025CD6DCL, 0x025B0268L, 0x025B7E20L,
        0x02614960L, 0x026162E8L, 0x026CA4FCL, 0x026CA780L, 0x026CA97CL,
        0x026C2550L, 0x026C391CL, 0x026C5A3CL, 0x0270C1DCL,
        0x02703B88L, 0x02703BB4L, 0x02703BD4L, 0x02704050L,
        0x02707380L, 0x027128BCL, 0x0271DC18L, 0x0273F828L
    };
    @Override
    public void run() throws Exception {
        int ok = 0, fail = 0;
        for (long s : SEEDS) {
            Address a = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(s);
            try {
                if (getFunctionAt(a) == null) {
                    Address cur = a;
                    for (int i = 0; i < 2000; i++) {
                        if (!disassemble(cur)) break;
                        ghidra.program.model.listing.Instruction ins = getInstructionAt(cur);
                        if (ins == null) break;
                        cur = cur.add(ins.getLength());
                    }
                    createFunction(a, null);
                }
                ok++;
            } catch (Exception e) { fail++; }
        }
        println("播种完成: 成功 " + ok + " 失败 " + fail);
    }
}
