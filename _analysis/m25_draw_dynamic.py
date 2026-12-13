# -*- coding: utf-8 -*-
"""M25 步骤 2（动态）：「固件文本绘制链」在标准启动里到底有没有被固件自己调到。

看 4 个封装起点 / 4 个 draw_string 调用点 / draw_string / glyph_blit / present
(0x26FEB30 / 0x26FEBAC) 的**命中次数**（0 也明确写 0），以及调用者树里 100 个函数起点与
258 个调用点的覆盖情况。

三个阶段（profile 只用 _analysis/profiles.py 定义的，不自己拼参数）：
  P1  P-cold 同构：复位 0x02000200 起跑 max_ins=3,500,000（任务书指定窗口）
  P2  P-resume   ：_checkpoints/boot.k3s 续跑（内含 1.14e9 条历史 + 11399 tick，
                   84 个任务已创建）；**按"真正执行过的指令"计**默认 1,000,000 条
                   （WFI 会让 Cpu.ins 快进，所以 ins 不等于是执行数，必须分开报）
  P3  --cold N   ：P1 的 Cpu 继续跑到 ins>=N（可选）

另外记录：
  * 每次首次命中的 LR（回谁那儿）与 LR 所属函数起点 —— 命中路径的来源；
  * 封装被命中时栈上的固件帧数（G2(a) 判据：栈深 >=3 帧固件帧）；
  * 「正控」地址（SVC 派发入口 / 启动路径 pc）必须命中，用来证明钩子和窗口有效；
  * DPU 设备计数器（k3ii/devices/dpu.py）+ 0x20800000-0x2082FFFF 的写次数与写者 pc；
  * 旧称 present 的地址（0x02752FA4 / 0x02752074 / 0x02795764，来源 m14_b0_watch.py）
    与显示上传函数 0x024F4D14，用来判断固件有没有走到任何"推帧"代码。

用法：
    python _analysis/m25_draw_dynamic.py                  # P1 + P2
    python _analysis/m25_draw_dynamic.py --p1only
    python _analysis/m25_draw_dynamic.py --cold 12000000
    python _analysis/m25_draw_dynamic.py --resume-ins 3000000
"""
import sys, os, time, collections

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR)

BASE = 0x02000000
IMG_PATH = os.path.join(HERE, "p0_image.bin")
RESET = 0x02000200
DPU_LO, DPU_HI = 0x20800000, 0x20830000

CORE = [
    # —— 任务书要求的 10 个 ——
    (0x025C9744, "W0 封装起点"),
    (0x0269F430, "W1 封装起点"),
    (0x0283EDF4, "W2 封装起点"),
    (0x02862880, "W3 封装起点"),
    (0x025C97BC, "W0->draw_string"),
    (0x0269F4DC, "W1->draw_string"),
    (0x0283EE6C, "W2->draw_string"),
    (0x02862900, "W3->draw_string"),
    (0x0282AC54, "draw_string"),
    (0x026FEB30, "present A (W0 内 bl)"),
    # —— 附加上下文 ——
    (0x0282A940, "glyph_blit"),
    (0x026FEBAC, "present B (W0 尾跳)"),
    (0x02752FA4, "旧称 present shell"),
    (0x02752074, "旧称 present body"),
    (0x02795764, "旧称 commit wrapper"),
    (0x024F4D14, "显示上传函数（docs §29）"),
    (0x024F4D40, "显示上传循环体（docs §20.3）"),
    (0x0272C628, "D-cache 清/无效化（W0 尾跳真目标）"),
    (0x0271248C, "present A 内的一次性注册调用"),
    # —— 正控：必须命中，否则窗口/钩子无效 ——
    (0x022EC204, "正控：SVC 派发入口"),
    (0x02093ADC, "正控：启动路径 pc（m24 实测）"),
    (0x02151A30, "正控：idle 循环（P-resume 起点）"),
]

IMG_LEN = 0x100F000


def in_image(v):
    return BASE <= (v & 0xFFFFFFFE) < BASE + IMG_LEN


class Watch:
    """一个全局代码钩子 + 字典查表；顺带统计 DPU 写。"""

    def __init__(self, cpu, extra=()):
        self.cpu = cpu
        self.names = dict(CORE)
        self.names.update(dict(extra))
        self.counts = {a: 0 for a in self.names}
        self.first = {a: None for a in self.names}
        self.lr = {}                 # 地址 -> (lr, sp, 所属函数起点)
        self.frames = {}
        self.executed = 0            # 真正执行过的指令数（钩子触发次数）
        self.dpu_writes = 0
        self.dpu_pcs = collections.Counter()
        self.dpu_addrs = collections.Counter()
        self.cpu.mu.hook_add(UC_HOOK_CODE, self._on_code)
        self.cpu.mu.hook_add(UC_HOOK_MEM_WRITE, self._on_dpu_write,
                             begin=DPU_LO, end=DPU_HI - 1)

    def _on_code(self, uc, address, size, user):
        self.executed += 1
        n = self.counts.get(address)
        if n is None:
            return
        self.counts[address] = n + 1
        if n:
            return
        self.first[address] = self.cpu.ins
        try:
            lr = uc.reg_read(UC_ARM_REG_LR)
            sp = uc.reg_read(UC_ARM_REG_SP)
        except UcError:
            return
        self.lr[address] = (lr, sp, containing_func(lr))
        if address in (0x025C9744, 0x0269F430, 0x0283EDF4, 0x02862880):
            self.frames[address] = self._frame_chain(uc)

    @staticmethod
    def _frame_chain(uc):
        try:
            sp = uc.reg_read(UC_ARM_REG_SP)
            lr = uc.reg_read(UC_ARM_REG_LR)
            words = [int.from_bytes(bytes(uc.mem_read(sp + i * 4, 4)), "little")
                     for i in range(16)]
            return {"lr": lr, "sp": sp,
                    "fw_frames": sum(1 for w in [lr] + words if in_image(w)),
                    "stack": words}
        except UcError as exc:
            return {"error": str(exc)}

    def _on_dpu_write(self, uc, access, address, size, value, user):
        self.dpu_writes += 1
        self.dpu_pcs[uc.reg_read(UC_ARM_REG_PC)] += 1
        self.dpu_addrs[address] += 1

    def report(self, title, base_counts=None):
        base_counts = base_counts or {}
        print("\n--- %s ---" % title)
        print("  实际执行 %d 条指令（Cpu.ins 计数到 %d）"
              % (self.executed, self.cpu.ins))
        zero = hit = 0
        for a, name in sorted(self.names.items()):
            c = self.counts[a] - base_counts.get(a, 0)
            if c == 0:
                zero += 1
            else:
                hit += 1
            line = "  0x%08X  %-28s 命中 %-5d" % (a, name, c)
            if c:
                f = self.first[a]
                line += " 首次 ins=%s" % (f if f is not None else "?")
                if a in self.lr:
                    lr, sp, fn = self.lr[a]
                    line += "  LR=0x%08X(=函数 0x%08X)" % (lr, fn if fn else 0)
            print(line)
        print("  合计 %d 个地址：**%d 个命中过，%d 个为 0**" % (len(self.names), hit, zero))
        if self.frames:
            print("  封装命中时的帧链（G2(a) 判据）：")
            for a, fr in self.frames.items():
                print("    0x%08X %s" % (a, fr))


def containing_func(addr):
    try:
        import m25_draw_callers as ST
        fs, _ = ST.func_start(addr)
        return fs
    except Exception:
        return None


def run_to_ins(cpu, entry, total_ins, chunk=100_000, verbose=True):
    """分块跑到 cpu.ins >= total_ins（注意：WFI 会让 ins 快进）。"""
    t0 = time.time()
    pc = entry
    stop = ""
    while cpu.ins < total_ins:
        cpu._stop_reason = ""
        tgt = min(cpu.ins + chunk, total_ins)
        try:
            cpu.run(entry=pc, max_ins=tgt)
        except UcError as exc:
            return "uc-error:%s" % exc, pc, time.time() - t0
        pc = cpu.mu.reg_read(UC_ARM_REG_PC)
        stop = cpu._stop_reason
        if stop in ("idle-wfi", "strict-unknown-access", "mapping-inconsistency",
                    "aux-wfi"):
            break
        if stop not in ("max-instructions",):
            break
    if verbose:
        print("  ins=%d（%.1fs，stop=%s，pc=0x%08X）"
              % (cpu.ins, time.time() - t0, stop or "max-instructions", pc))
    return stop or "max-instructions", pc, time.time() - t0


def run_executed(cpu, watch, entry, target_exec, chunk=200_000,
                 wall_limit=180.0, ins_limit=200_000_000):
    """跑到 watch.executed（真正执行的指令）>= target_exec 或撞到墙钟/ins 上限。"""
    t0 = time.time()
    pc = entry
    stop = ""
    ins_stop = cpu.ins + int(ins_limit)
    while watch.executed < target_exec and time.time() - t0 < wall_limit:
        if cpu.ins > ins_stop:
            stop = "ins-limit"
            break
        cpu._stop_reason = ""
        try:
            cpu.run(entry=pc, max_ins=cpu.ins + chunk)
        except UcError as exc:
            return "uc-error:%s" % exc, pc, time.time() - t0
        pc = cpu.mu.reg_read(UC_ARM_REG_PC)
        stop = cpu._stop_reason
        if stop in ("strict-unknown-access", "mapping-inconsistency", "uc-error"):
            break
    return stop or "target-executed", pc, time.time() - t0


def dpu_report(cpu):
    dpu = None
    for d in cpu.router.devices:
        if d.name == "dpu":
            dpu = d
    if dpu is None:
        print("  （没有 dpu 设备）")
        return
    print("  DPU 计数器：commits=%d  upload_writes=%d  expand_writes=%d  "
          "other_writes=%d  ident_reads=%d"
          % (dpu.commits, dpu.hits, dpu.expand_writes, dpu.other_writes,
             dpu.ident_reads))
    print("  设备写总数 router.writes=%d" % cpu.router.writes)


def watch_set():
    extra = {}
    try:
        import m25_draw_callers as ST
        cg = ST.build_callgraph()
        nodes, sites = ST.collect_tree(cg)
        for a in sorted(nodes):
            extra[a] = "调用者树 函数"
        for a in sorted(sites):
            extra[a] = "调用者树 L1 调用点"
        print("监视集：核心 %d + 树函数 %d + L1 调用点 %d"
              % (len(CORE), len(nodes), len(sites)))
    except Exception as exc:
        print("（调用者树不可用：%r；只监视核心 %d 个）" % (exc, len(CORE)))
    return list(extra.items())


def main():
    argv = sys.argv[1:]
    p1only = "--p1only" in argv
    cold_extra = int(argv[argv.index("--cold") + 1].replace("_", "")) if "--cold" in argv else 0
    resume_exec = (int(argv[argv.index("--resume-ins") + 1].replace("_", ""))
                   if "--resume-ins" in argv else 1_000_000)

    extra = watch_set()
    print("镜像 %s  %d B" % (IMG_PATH, os.path.getsize(IMG_PATH)))

    # ---------------- P1：复位起跑 3.5M ----------------
    from k3ii.engine.cpu import Cpu
    t0 = time.time()
    cpu = Cpu(open(IMG_PATH, "rb").read())   # P-cold 同构：strict、timer 关
    print("\n[P1] 新建 Cpu（%.2fs）mode=%s timer_enable=%s devices=%d"
          % (time.time() - t0, cpu.mode, cpu.timer_enable, len(cpu.router.devices)))
    w = Watch(cpu, extra)
    stop, pc, secs = run_to_ins(cpu, RESET, 3_500_000)
    print("  结果：ins=%d stop=%s pc=0x%08X 耗时 %.1fs"
          % (cpu.ins, stop, pc, secs))
    uart = ""
    for d in cpu.router.devices:
        if hasattr(d, "get_text"):
            uart = d.get_text()
    print("  控制台 %d 字符：%r；WFI=%d；SVC=%s"
          % (len(uart), uart[:120], cpu.wfi_count,
             cpu.exc.summary().get("counts")))
    w.report("P1 复位起跑 max_ins=3,500,000 窗口")
    print("  DPU MMIO 写（0x%08X-0x%08X）：%d 次，写者 pc：%s"
          % (DPU_LO, DPU_HI - 1, w.dpu_writes,
             dict(w.dpu_pcs.most_common(8)) if w.dpu_pcs else "无"))
    dpu_report(cpu)

    # ---------------- P3（可选）：P1 继续跑 ----------------
    if cold_extra > cpu.ins:
        before = dict(w.counts)
        ex_before = w.executed
        print("\n[P3] 同一 Cpu 继续跑到 ins>=%d" % cold_extra)
        stop, pc, secs = run_to_ins(cpu, pc, cold_extra)
        w.report("P3 长窗口（累计到 ins=%d；本窗口新执行 %d 条）"
                 % (cpu.ins, w.executed - ex_before), before)

    if p1only:
        return

    # ---------------- P2：boot.k3s 成熟启动态 ----------------
    print("\n[P2] P-resume：从 _checkpoints/boot.k3s 续跑，目标 %d 条**实际执行**指令"
          % resume_exec)
    try:
        from k3ii.engine import snapshot as S
        t0 = time.time()
        cpu2, _ = S.restore(open(IMG_PATH, "rb").read(),
                            S.read(os.path.join(ROOT, "_checkpoints", "boot.k3s")),
                            mode="strict", with_devices=True)
        print("  恢复（%.2fs）：ins=%d ticks=%d pc=0x%08X"
              % (time.time() - t0, cpu2.ins, cpu2.timer_ticks,
                 cpu2.mu.reg_read(UC_ARM_REG_PC)))
        cpu2.timer_enable = True        # P-resume 轮廓
        cpu2.timer_irq = 29
    except Exception as exc:
        print("  快照恢复失败：%r —— P2 跳过" % (exc,))
        return
    w2 = Watch(cpu2, extra)
    entry = cpu2.mu.reg_read(UC_ARM_REG_PC)
    stop, pc, secs = run_executed(cpu2, w2, entry, resume_exec)
    print("  结果：执行 %d 条 / ins=%d / ticks=%d / stop=%s / pc=0x%08X / %.1fs"
          % (w2.executed, cpu2.ins, cpu2.timer_ticks, stop, pc, secs))
    w2.report("P2 成熟启动态（P-resume）窗口")
    print("  DPU MMIO 写：%d 次，写者 pc：%s"
          % (w2.dpu_writes, dict(w2.dpu_pcs.most_common(8)) if w2.dpu_pcs else "无"))
    dpu_report(cpu2)


if __name__ == "__main__":
    main()
