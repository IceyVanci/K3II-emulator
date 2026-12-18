# v21 m74：148 条 `Windows fatal exception: access violation` 根因调查（2026-12-18）

调查者：av-investigator（子代理）｜工作目录 `F:\gfx100s-emulator\pentax` @ `513a84f`（master，tracked 树干净）
时间：2026-12-18 18:44–19:27 +08:00｜解释器：`C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe`（3.13.12）｜unicorn 2.1.4（pip）｜Windows x64
写权限：只写 `_analysis/av21/` 与本报告；**未改任何 tracked 文件**（`git status --short` 仅 `?? _analysis/av21/` 与本报告）。

> **一句话结论**：这 148 条不是事故，也不是“栈顶固定在 `mem_map` 的奇怪噪声”。它是 **unicorn 2.1.4 在 Windows 上对 TCG 代码缓冲的 lazy-commit（1 GB `MEM_RESERVE`，按 4 MB `MEM_COMMIT`）**：首次写入每个未提交 4 MB 块时触发 **first-chance 写 AV**，由 unicorn.dll 自己注册的 VEH（RVA `0x110a0`）捕获 → `VirtualAlloc(..., 0x400000, MEM_COMMIT, PAGE_EXECUTE_READWRITE)` → 返回 `EXCEPTION_CONTINUE_EXECUTION` 重试成功。
> **148 = 91 + 57**：91 条发生在每个新 `Uc` 引擎首次 `mem_map` 时的 TCG 序言/缓冲初始化（`unicorn.dll+0x379d0` 等写指令）；57 条发生在 `emu_start` 期间，每跨过一个 4 MB 代码缓冲块贡献 1 条。全部实测为 **write** AV、故障地址均为 1 GB 保留区内 **4 MB 对齐的 RESERVE/prot=0 块首**、全部被恢复。**执行结果不受影响**；单线程、exit 0、533 passed。

---

## 0. 结论摘要（先看这段）

1. **最小复现只需 2 行 unicorn API，不需要项目代码**：`Uc(UC_ARCH_ARM, UC_MODE_ARM)` + 第一次 `mem_map(0x02000000, 0x1000)` → 恰好 1 条 AV（`unicorn.dll+0x379d0`，write，故障地址 = 新保留区基址）。同一 `Uc` 的后续 `mem_map` / `mem_write` / 小规模 `emu_start` 均 0 条；新建 `Uc` 则再来 1 条（5/5 次均是 `(Uc=0, mem_map=1, emu_start=0)`）。
2. **类型/地址/现场**：全部是 **write** AV（`ExceptionInformation[0]=1`），故障页在 **故障瞬间** 的 `VirtualQuery` 恒为 `state=RESERVE, protect=0x0, AllocationProtect=0x40(PAGE_EXECUTE_READWRITE)`，区域基址 = 故障地址且 4 MB 对齐；同一引擎的连续 AV 故障地址严格相隔 `0x400000`，RESERVE 剩余大小依次 `0x40000000 → 0x3fc00000 → 0x3f800000 → …`（每次少 4 MB）。运行后同一段变为 `COMMIT, prot=0x40`。
3. **静态机制已定位到指令级**：`unicorn.dll` 导入 `AddVectoredExceptionHandler` / `VirtualAlloc`。RVA `0x10eb4` 的初始化函数 `VirtualAlloc(NULL, size, MEM_RESERVE, RWX)`（默认 `size=0x40000000`）并注册 VEH；VEH 入口 RVA `0x110a0` 判断 `ExceptionCode==0xC0000005`、故障地址落在保留区内，则 `VirtualAlloc(fault_addr, 0x400000, MEM_COMMIT, PAGE_EXECUTE_READWRITE)`，成功返回 `0xFFFFFFFF`（继续执行）。**这个 4 MB 常量写死在 `0x110d7: mov edx, 0x400000`**，它同时解释了 AV 的 4 MB 步进。
4. **真实 pytest 中验证（VEH 探针，不改仓库）**：`tests/test_armv7_semantics.py` = 9 条 AV（全部 `unicorn.dll+0x379d0` write，`cpu.py:102`，9/9 at-fault VQ 为 RESERVE/prot=0）；`tests/test_console_breakthrough.py` = 9 条（baseline 4 + tick 5），与 e66 全量日志里该文件的 9 个 block 按“测试 + mem_map/emu_start 阶段”**逐条 1:1 吻合**。
5. **全量 148 的构成**（e66 run_01，按 faulthandler block 栈顶解析）：`unicorn.py:831 mem_map` **91** 条（`cpu.py:102` 81 + `secondcore.py:153` 9 + `test_cpsr.py:25` 1）；`unicorn.py:763 emu_start` **57** 条（`cpu.py:364` 54 + `secondcore.py:373` 2 + `secondcore.py:341` 1）。crashhunt 报告 §6.1 写的“栈顶固定是 `mem_map`”需要更正为 **91 mem_map + 57 emu_start，同一根因**。
6. **能否消除**：调用侧无解 —— 映射大小/对齐/预映射/多次 map 均不影响首次 AV（只是每个 `Uc` 固定 1 条 + 代码缓冲每 4 MB 1 条）；`ctl_get_tcg_buffer_size()` 只会把首次 AV 提前到该 getter；`UC_CTL_TCG_BUFFER_SIZE` **设成 <4 MB 会把 first-chance AV 变成真 `OSError`（实测 1 MB/2 MB/3 MB 均失败）**，≥4 MB 仍每 4 MB 一条（4/8/16/64 MB/1 GB 实测仍是首次 map 1 条）。不建议动这个参数。
7. **噪声为何可见**：只在 Python `faulthandler` 启用时打印。`pytest.ini` 默认 `-p no:faulthandler` → 不打印；soak 传 `-X faulthandler` + `PYTHONFAULTHANDLER=1`；`check_all.py` 用 `-o addopts=` 清空 addopts，意外/顺带重新启用了 pytest 的 faulthandler 插件。`-X faulthandler` 下最小复现打印 3 行/2622 B/exit 0；不带则 0 行/0 B/exit 0。
8. **建议**：v21 不改生产代码；保留 exit code + pytest 摘要为判据、AV 行数（148）作为已知基线指标记录，raw stderr 留档。可在报告/文档里更新审计口径；不建议为“日志干净”全局关 faulthandler（它是 crashhunt 定位真原生崩溃的唯一栈来源）。详见 §7。

---

## 1. 背景样本与事实核对

- 任务：v21 m74，HEAD `513a84f`，533 tests。每次全量 pytest 的 stderr 出现 148 条 `Windows fatal exception: access violation`（661,798 B），exit 0、533 passed。soak e64/e65/e66 每次 run 同样 148 条。
- 本次核对 9 个 soak stderr（e64/e65/e66 × run 1–3）：**全部 148 条、全部 661,798 B、全部 exit 0**；sha256 前 16 位各不相同（`e64: 5d7d3c4c…, 7b2595d1…, cc47e236…`；`e65: b9a5e402…, 5cb91cc9…, 3cf7c039…`；`e66: 875d69b7…, 385835b9…, d9c80eb5…`），说明确实每次重新生成、但计数稳定。
- soak_result.json：e64 `e64-v20-final` 532 passed ×3（HEAD 75019c2，av_noise_lines=148，stderr_bytes=661798）；e65 `e65-v20-final2` 533 passed ×3（HEAD 48069b4）；e66 `e66-v20-reviewed` 533 passed ×3（HEAD 95d59f0）。v21 的 `_analysis/m73_gate_full_533_final2.txt`：533 passed in 360.29s、AV 噪声 148 行、四项检查全部通过。
- 因此 148 与测试 532→533 的增量无关，是引擎初始化次数 + 生成代码量（4 MB 块数）的函数，在这几个版本上稳定为 148。
- 相关文件：`k3ii/engine/cpu.py:97-103`（`Uc(...)` → `ctl_set_cpu_model` → `mem_map(image_base, size)`）、`cpu.py:362-364`（`self.mu.emu_start(pc, 0, 0, 0)`）；`k3ii/engine/secondcore.py:118-167`（`_map_from_host` 首个 `uc.mem_map`）、`:337-341`、`:353-373`；`pytest.ini:2`；`_analysis/check_all.py:26-31, 34-36, 67-70`；`_analysis/soak/soak_pytest.py:70, 460`。
- crashhunt 报告 `_analysis/crashhunt/REPORT-2026-12-14.md` §6.1 的单文件样本（`test_armv7_semantics.py` 9 条，栈顶 `mem_map`）本次完全复现；但其“栈顶固定是 mem_map”的概括不完整（全量 57/148 的栈顶是 `emu_start`）。§0/§7 的 0xC0000005 退出崩溃是另一回事：那是 worker 线程仍在 `uc_emu_start` 时解释器 finalize 调 `uc_close` 造成的真 AV（read、非 4 MB 边界、进程退出码非 0），与本文的 first-chance 写 AV 机制不同。

---

## 2. 最小复现（脱离项目代码）

脚本：`_analysis/av21/min_repro.py`（3 次 `Uc(ARM, ARM)` + `mem_map(0x02000000, 0x1000)`）。

```text
python -X faulthandler _analysis/av21/min_repro.py   -> exit 0，3 条 AV，stderr 2622 B
python              _analysis/av21/min_repro.py        -> exit 0，0 条 AV，stderr 0 B
```

（原样输出见 `_analysis/av21/min_repro_with_fh.stderr.txt`，空文件 `min_repro_no_fh.stderr.txt`。）

### 2.1 逐调用计数（`probe_min.py` / `probe_heavy.py`）

| 操作（新建 `Uc(ARM, ARM)` 后） | 新增 AV | 说明 |
|---|---:|---|
| `Uc(...)` 构造 | 0 | 还没碰 TCG 代码缓冲 |
| `ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)` | 0 | |
| 第 1 次 `mem_map(0x02000000, 0x1000)` | **1** | `unicorn.dll+0x379d0`，write，故障地址 = 保留区基址 |
| 第 2 次 `mem_map(0x03000000, 0x1000)` / 第 3 次 `mem_map(0x04000000, 0x4000)` | 0 / 0 | 第一块 4 MB 已提交 |
| `mem_write(...)` | 0 | |
| `emu_start(..., count=2)` ×2 | 0 / 0 | 代码量远小于 4 MB |
| 新建 5 个 `Uc` 重复上述流程 | 每个 `(create=0, mem_map=1, emu_start=0)` | 每个引擎有自己的保留区 |

首次 AV 的现场（`probe_min.py uc`）：

```text
rip  = 0x7ffb725679d0  (unicorn.dll+0x379d0)   rsp=0xad026dea48  rdx=0x55
r11  = 0x224b7ff0000   (故障地址)              r10/rbx/r14=0x224b7b44e20 (TCG/引擎结构)
rsi=0x2000000  r9=0x2000  r15=0x40000000     ; 与 mem_map 的参数/1 GB 保留大小对应
params=(1, 0x224b7ff0000)                     ; write, fault address
at-fault VirtualQuery: base=0x224b7ff0000 size=0x40000000 state=RESERVE allocprot=0x40 prot=0x0
稍后 VirtualQuery:     base=0x224b7ff0000 allocbase=0x224b7ff0000 size=0x400000 state=COMMIT allocprot=0x40 prot=0x40 type=0x20000
Python 栈（VEH handler 内取帧）: unicorn.py:831:mem_map <- ...
```

### 2.2 大量代码生成时：每个 4 MB 块 1 条（`probe_heavy.py`）

线性执行 N 条 `add r0, r0, #1` 后 `emu_start`：

| N 条指令 | 首次 mem_map | emu_start 期间 AV | 合计 | 轨迹 |
|---:|---:|---:|---:|---|
| 200,000 | 1 | 0 | 1 | — |
| 1,000,000 | 1 | 1 | 2 | 故障地址 `reserve_base+0x400000`，`unicorn.dll+0x8aeb4`（write） |
| 3,000,000 | 1 | 5 | 6 | 故障地址 `+0x400000, +0x800000, +0xC00000, +0x1000000, +0x1400000`；站点 `0x8aeb4`×3、`0xa75df`×1、`0x379d0`×1 |

3M 跑时 5 条 emu AV 的 at-fault `VirtualQuery` 全部是 `state=RESERVE, allocprot=0x40, prot=0x0`，且 region base = 故障地址、size 依次 `0x3fc00000, 0x3f800000, 0x3f400000, 0x3f000000, 0x3ec00000`；运行后整段变 `COMMIT, prot=0x40`。**AV 次数 = 触碰的 4 MB 块数**。

---

## 3. 真实 pytest 内验证（VEH 探针，不改 tracked 文件）

方法：`_analysis/av21/veh.py` 用 `AddVectoredExceptionHandler` 装一个只记录、返回 `EXCEPTION_CONTINUE_SEARCH` 的探针，记录 `ExceptionCode / ExceptionAddress / ExceptionInformation[0..1] / 全部 GP 寄存器 / RSP 起 96 个 qword / 故障瞬间 VirtualQuery / Python 帧链`；`_analysis/av21/veh_plugin.py` 是 pytest 插件，按测试统计并落 JSON 到 `AV21_OUT`。全程不拦截、不改写任何东西。

### 3.1 `tests/test_armv7_semantics.py`

- VEH：**9 条 AV / 7 个用例**；9/9 为 write，9/9 `unicorn.dll+0x379d0`，9/9 Python 栈顶 `unicorn.py:831:mem_map ← cpu.py:102:__init__`，9/9 at-fault VQ `state=RESERVE prot=0x0`。
- 同期 faulthandler stderr 也是 9 条；e66 全量日志里该文件也是 9 条（全是 `mem_map ← cpu.py:102`）。
- 证据：`veh_pytest_armv7.json`、`veh_pytest_armv7.log`。

### 3.2 `tests/test_console_breakthrough.py`（同时出现 mem_map 与 emu_start 两类）

单文件复跑两次（`veh_pytest_console2.*`，日志 9 条 faulthandler 行；VEH 9 条，3 passed in 44.27s，exit 0）：

| 用例 | 阶段（Python 栈顶） | 故障指令所在模块+RVA | 故障指令 | 故障地址 − 保留区基址 | 故障瞬间 VQ |
|---|---|---|---|---:|---|
| baseline | mem_map | `unicorn.dll+0x379d0` | `mov byte ptr [r11], dl` | `+0x0` | base=+0 size=0x40000000 RESERVE prot=0x0 |
| baseline | emu_start | `unicorn.dll+0x38593` | `mov byte ptr [rax], bl` | `+0x400000` | size=0x3fc00000 RESERVE prot=0x0 |
| baseline | emu_start | `VCRUNTIME140.dll+0xfd50` | `mov qword ptr [rax], rcx` | `+0x800000` | size=0x3f800000 RESERVE prot=0x0 |
| baseline | emu_start | `unicorn.dll+0x385f5` | `mov byte ptr [rcx+1], sil` | `+0xC00000` | size=0x3f400000 RESERVE prot=0x0 |
| tick | mem_map | `unicorn.dll+0x379d0` | `mov byte ptr [r11], dl` | `+0x0` | size=0x40000000 RESERVE prot=0x0 |
| tick | emu_start | `unicorn.dll+0xa765c` | `mov qword ptr [rax], rsi` | `+0x400000` | size=0x3fc00000 RESERVE prot=0x0 |
| tick | emu_start | `unicorn.dll+0x35852` | `mov byte ptr [rax], 0x15` | `+0x800000` | size=0x3f800000 RESERVE prot=0x0 |
| tick | emu_start | `unicorn.dll+0x379d0` | `mov byte ptr [r11], dl` | `+0xC00000` | size=0x3f400000 RESERVE prot=0x0 |
| tick | emu_start | `unicorn.dll+0x387b2` | `mov dword ptr [rax], ebx` | `+0x1000000` | size=0x3f000000 RESERVE prot=0x0 |

（baseline 保留区基址 `0x27107340000`，tick 基址 `0x271cef60000`；两个新 `Uc` 各 1 次 mem_map 初始化 AV，随后 baseline 用掉 3 个额外 4 MB 块、tick 用掉 4 个。全部 `access=write`，故障指令都是某种对“新代码块首地址”的写：寄存器里 `r11/rax/r8/rdx` 恰为故障地址。）

**与全量日志对照**：e66 run_01 中 `test_console_breakthrough.py` 的 9 个 block = baseline `:22 mem_map`×1 + `:23 emu_start`×3；tick `:32 mem_map`×1 + `:34 emu_start`×4 —— 与上表 9 条逐条同构同计数。`test_armv7_semantics.py` 9 条同样与 VEH 9 条吻合。

说明：`VCRUNTIME140.dll+0xfd50` 是 MSVC 运行库的块拷贝例程（`0xfc40..0x10051`，非导出；同一 DLL 导出 `memcpy` 0x13010→`jmp 0x113f0`（`memmove`）、`memmove` 0x113f0、`memset` 0x11a90，`0xfc40` 为同类的分支拷贝实现；静态未追到具体调用者，但故障现场寄存器/指令为 `mov qword ptr [rax], rcx`，`rax`=故障块首），某条代码生成路径把生成字节批量写入代码缓冲；它同样在写 RESERVE 块首时触发 AV。**首轮 `veh_pytest_console.json`/`veh_pytest_baseline.json` 把该地址误标成 `unicorn.dll+0xfd50`（插件当时硬编码模块名前缀），以 `…console2.json`/`…baseline2.json` 的真实 `mod/rva` 字段为准。**

---

## 4. 静态机制：unicorn.dll 的 Windows lazy-commit（机器码级证据）

目标模块：`C:\Users\16454\AppData\Local\Programs\Python\Python313\Lib\site-packages\unicorn\lib\unicorn.dll`（9,598,976 B，SHA-256 `010D85DCE84B8F6FFAEC3D5420F1B5F7768F859EB831BE574C7DA23E656EE8F1`）；VCRUNTIME140.dll SHA-256 `052AD6A20D375957E82AA6A3C441EA548D89BE0981516CA7EB306E063D5027F4`。

### 4.1 导入与定位

- `unicorn.dll` 导入 `AddVectoredExceptionHandler`（IAT RVA `0x6f9090`）、`RemoveVectoredExceptionHandler`（`0x6f9098`）、`VirtualAlloc`（`0x6f9038`）、`VirtualFree`（`0x6f9040`）、`VirtualProtect`（`0x6f9120`）、`SetUnhandledExceptionFilter`、`RtlVirtualUnwind`。源码路径字符串显示其为 QEMU TCG 系（`qemu/tcg/i386/tcg-target.inc.c`、`qemu/tcg/tcg.c`、`qemu/accel/tcg/translate-all.c`）。
- 用 capstone 原始字节扫描所有 RIP 相对间接调用（`find_veh2.py`）：`AddVectoredExceptionHandler` 在 RVA `0x10fe2` 被调用；`VirtualAlloc` 在 `0x10f63`、`0x1101d`、`0x110e8` 被调用。

### 4.2 初始化函数 `0x10eb4..0x11068`（抽象）

- 默认 `size = 0x40000000`（1 GB，`rdx==0` 时），下限 `0x100000`、上限 `0x80000000`；保存到 TCG 结构 `+0xb8`。
- 若已有旧缓冲：`RemoveVectoredExceptionHandler` + `VirtualFree(..., MEM_RELEASE)` 清理。
- `0x10f63`: `VirtualAlloc(NULL, 0x1000, MEM_COMMIT|MEM_RESERVE=0x3000, PAGE_EXECUTE_READWRITE=0x40)` 拿一页，在页内生成小 trampoline（保存上下文指针 `rdi` 与 `0x110a0` 入口）；`0x10fe2` 调 `AddVectoredExceptionHandler`。
- `0x1101d`: `VirtualAlloc(NULL, size, MEM_RESERVE=0x2000, PAGE_EXECUTE_READWRITE=0x40)` 拿 **1 GB 仅保留** 的代码缓冲（这就是故障现场 `VirtualQuery` 看到的 `RESERVE/allocprot=0x40/prot=0`，以及寄存器里的 `r15=0x40000000`）。

### 4.3 VEH 处理函数 `0x110a0..0x11103`（逐条，capstone 反汇编见 `disasm_range.py fn 0x110a0`）

```asm
0x110a0  sub rsp, 0x28
0x110a4  mov rcx, qword ptr [rcx]          ; ExceptionRecord = ExceptionPointers->ExceptionRecord
0x110a7  cmp dword ptr [rcx], 0xc0000005   ; STATUS_ACCESS_VIOLATION ?
0x110ad  jne 0x110fd                      ; 否 -> return 0 (EXCEPTION_CONTINUE_SEARCH)
0x110af  mov rax, qword ptr [rdx + 0x2f0]  ; rdx 由 trampoline 传入的引擎/CPU 状态
0x110b6  mov rdx, qword ptr [rax + 0xa8]   ; 代码缓冲保留区 base
0x110bd  test rdx, rdx ; je 0x110fd
0x110c2  mov rcx, qword ptr [rcx + 0x28]   ; ExceptionInformation[1] = 故障地址
0x110c6  cmp rcx, rdx ; jb 0x110fd        ; fault < base -> 不处理
0x110cb  add rdx, qword ptr [rax + 0xb0]   ; base + size
0x110d2  cmp rcx, rdx ; jae 0x110fd        ; fault >= end -> 不处理
0x110d7  mov edx, 0x400000                 ; *** 一次提交 4 MB ***
0x110dc  mov r9d, 0x40                     ; PAGE_EXECUTE_READWRITE
0x110e2  mov r8d, 0x1000                   ; MEM_COMMIT
0x110e8  call qword ptr [rip + 0x6e7f4a]   ; -> IAT 0x6f9038 = VirtualAlloc(rcx=fault_addr, 4MB, MEM_COMMIT, RWX)
0x110ee  test rax, rax ; je 0x110fd
0x110f3  mov eax, 0xffffffff               ; EXCEPTION_CONTINUE_EXECUTION（重试故障指令）
0x110f8  add rsp, 0x28 ; ret
0x110fd  xor eax, eax                      ; EXCEPTION_CONTINUE_SEARCH（交回系统/其他 VEH，如 faulthandler）
0x110ff  add rsp, 0x28 ; ret
```

这一段同时解释了：(a) 为什么只有对保留区内的写 AV 被吞掉（读/越界/释放后访问仍会外抛）；(b) 为什么地址严格 4 MB 步进（`0x110d7`）；(c) 为什么 `VirtualQuery` 在故障瞬间看到 RESERVE/prot=0、事后变成 COMMIT/prot=0x40。

### 4.4 首次 `mem_map` 的 AV 为何发生（Python 栈与原生返回链）

- VEH 捕获的 Python 栈：`unicorn.py:831:mem_map ← k3ii/engine/cpu.py:102:__init__ ← …`。
- 对首次 AV 的 `RSP` 起 96 个 qword 做栈扫描，落在 unicorn.dll 内的返回地址/函数入口（`veh.stack_in_module`）：`+0xaaf4b`（fn `0xaaec0`）→ `+0xa98d5`（fn `0xa9860`）→ `+0x8c1d4`（fn `0x8c0f0`）→ `+0x53b4`（fn `0x5360`）→ `+0x3810`（fn `0x3740`）→ `+0x38be`（fn `0x3890` = 导出 `uc_mem_map`）。
- `0xaaec0` 是 TCG 序言/代码发射器：它先向 `rcx+0x30/0x70/0x78` 写常量，然后以 `edx=0x55` 等参数调用 `0x378a0`（`0xaaec0` 内 `0xaaf46: call 0x378a0`）；`0x378a0` 就是发射 `push rbp` 等 x86 字节的函数，`0x379d0: mov byte ptr [r11], dl` 是它的一个写路径（`r11 = [rcx+0x88] = code_gen_ptr`）。
- 因此链路是：`uc_mem_map`（`0x3890`）→ `0x3740` 懒初始化 → `0x5360` 引擎初始化 → `0x8c0f0` → `0xa9860` → `0xaaec0` 发射 TCG 序言 → `0x378a0` 首次写代码缓冲基址 → 写到尚未 COMMIT 的保留页 → first-chance AV。
- 旁证：在首次 `mem_map` 之前先调 `ctl_get_tcg_buffer_size()`，同一 AV（`0x379d0`）发生在该 getter 里（`after_ctl=1, after_map=0`），说明 AV 跟随“TCG 代码缓冲首次被写”而不是特定 API；随后再 `ctl_set_cpu_model` 会按文档限制抛 `UcError`。

---

## 5. 全量 148 的构成（e66 run_01 stderr 解析）

解析脚本逻辑：按 `Windows fatal exception: access violation` 切块（148 块）；每块线程号均为同一线程 `0x00005e4c`；取 Python 栈前两帧归类。

### 5.1 按栈顶（`unicorn.py` 行号）

| 栈顶（第一帧） | 数量 | 第二帧分布 |
|---|---:|---|
| `unicorn.py:831 in mem_map` | **91** | `cpu.py:102 __init__` 81；`secondcore.py:153 _map_from_host` 9；`tests/test_cpsr.py:25 test_unicorn_a9_really_has_the_bug` 1 |
| `unicorn.py:763 in emu_start` | **57** | `cpu.py:364 run` 54；`secondcore.py:373 call` 2；`secondcore.py:341 run` 1 |
| 合计 | **148** | |

91 次 = 本次运行里新建的 `Uc` 引擎数（每个新引擎首次 `mem_map` 触发 1 次序言写）；57 次 = 这些引擎在执行期间合计触碰的额外 4 MB 代码块数（≈ 57×4 MB = 228 MB 生成代码；加上各引擎首块共 148×4 MB = 592 MB 上限，末块未用满）。

### 5.2 按测试文件（首帧含 `tests\`/`_analysis\` 的最近应用帧；fixture 归属定义文件）

| 文件 | 合计 | mem_map | emu_start |
|---|---:|---:|---:|
| tests/test_host_core2boot.py | 13 | 12 | 1 |
| tests/test_intmap.py | 12 | 3 | 9 |
| tests/test_armv7_semantics.py | 9 | 9 | 0 |
| tests/test_console_breakthrough.py | 9 | 2 | 7 |
| tests/test_irq_level.py | 9 | 3 | 6 |
| tests/test_gpio_table.py | 8 | 2 | 6 |
| tests/test_snapshot.py | 8 | 8 | 0 |
| tests/test_wfi.py | 8 | 2 | 6 |
| tests/test_wfi_semantics.py | 8 | 2 | 6 |
| tests/test_cli.py | 7 | 4 | 3 |
| tests/test_secondcore.py | 7 | 6 | 1 |
| tests/test_supply.py | 6 | 2 | 4 |
| tests/test_determinism.py | 5 | 5 | 0 |
| tests/test_device_state_restore.py | 4 | 4 | 0 |
| tests/test_host_display.py | 4 | 1 | 3 |
| _analysis/profiles.py | 4 | 1 | 3 |
| tests/test_cpsr.py | 3 | 2 | 1 |
| tests/test_diag.py | 3 | 3 | 0 |
| tests/test_dpu.py | 3 | 3 | 0 |
| tests/test_key_reach.py | 3 | 3 | 0 |
| tests/test_host_fwstate.py | 2 | 2 | 0 |
| tests/test_host_fwtext.py | 2 | 2 | 0 |
| tests/test_irq.py | 2 | 2 | 0 |
| tests/test_keypad.py | 2 | 2 | 0 |
| tests/test_boot.py | 1 | 1 | 0 |
| tests/test_display_bringup.py | 1 | 1 | 0 |
| tests/test_host_probe.py | 1 | 1 | 0 |
| tests/test_keypad_matrix.py | 1 | 0 | 1 |
| tests/test_timer.py | 1 | 1 | 0 |
| tests/test_ui_glyph_atlas.py | 1 | 1 | 0 |
| tests/test_ui_matrix_keys.py | 1 | 1 | 0 |
| **合计** | **148** | **91** | **57** |

注：`test_keypad_matrix.py` 的 `core`/`matrix` fixture 复用 `test_secondcore.py` 的定义，其首次 `mem_map` AV 的栈里最近 `tests\` 帧来自 `test_secondcore.py`，所以该文件的 `mem_map` 计在 `test_secondcore.py`；它自身只贡献 1 条发生在测试体 `secondcore.py:373 call → emu_start` 的 AV。这只是归属约定，不改变“每个新引擎首次 mem_map 1 条”的结论。

### 5.3 耗时/退出状态

- e66 run_01：exit 0，533 passed in 341.25s，stderr 5881 行 / 661,798 B；148 条 AV 全在同一个主线程。
- 本次真实 VEH 复跑：test_armv7_semantics.py 15.55s、exit 0、7 passed；test_console_breakthrough.py 44.27s、exit 0、3 passed。

---

## 6. 问题回答

### 6.1 是否影响执行结果？

**不影响。** 每条 AV 都被 unicorn 自己的 VEH 同步处理：提交该 4 MB 块后 `EXCEPTION_CONTINUE_EXECUTION` 重试原指令。故障指令是写未提交的保留页，页内无旧数据可破坏；提交后为 RWX，重试成功。全部实跑 exit 0、测试数一致、pytest 摘要完整；soak 三次 3/3 均 ok。没有证据表明它改变任何寄存结果或内存内容（对照：test_armv7 9 次 AV、7 passed；console 9 次 AV、3 passed，断言含 cold boot 精确指令数 3,539,094 / console 字符数等）。

### 6.2 是否可能掩盖真 AV？

**会降低 grep 的判别力，但不能把“有 AV 行”当失败，也不能把“无 AV 行”当健康。** 具体：

- 同一句 `Windows fatal exception: access violation` 既用于 first-chance 也被 faulthandler 用于真致命 AV；光看日志行无法区分。
- 但本噪声有稳定特征（本次两条独立路线都验证）：(1) 栈顶只出现在 `unicorn.py:831 mem_map` 或 `unicorn.py:763 emu_start`，单线程；(2) VEH 下全是 **write**、故障地址落在 `RESERVE/prot=0` 且 4 MB 对齐的 unicorn 1 GB 保留区、故障指令是 unicorn TCG 写代码缓冲的 store 或 VCRUNTIME memcpy 写新块；(3) 计数稳定（148），进程 exit 0 且摘要在。
- 真事故（crashhunt 的 `probe_app_exit2` 等）是另一形态：进程以 `0xC0000005`（-1073741819 或 NTSTATUS）退出、无完成摘要；dump 里是 read AV（PC=`unicorn.dll+0x59A8`，目标为已释放地址）、worker 线程在 `uc_emu_start` 而主线程在 `uc_close`。若把 148 行当“正常”而忽略退出码/摘要，才可能漏报；反之若把 148 当失败则永远红。
- 审计口径建议：以 exit code + pytest 摘要 + 测试数为主判据；AV 行数作为已知期望值（v20/v21 全量 148）记录，明显偏离（例如新增几十/几百或出现其它栈顶）时人工看 raw stderr / dump。

### 6.3 能否通过调用方式（映射大小/对齐、预先保留、Uc 参数、环境变量/unicorn 版本）消除或降低？

| 尝试 | 实测结果 | 结论 |
|---|---|---|
| 改 `mem_map` 地址/大小/对齐（0x1000、0x4000、多次 map） | 每个新 `Uc` 首次 map 固定 1 条；之后同引擎再 map 0 条；与 size/地址无关 | 无效 |
| 只 `Uc()` 不 map / 先 `mem_write` | 不触发 AV；首次 map 仍 1 条 | 只是推迟 |
| 预映射/暖机 | 每个引擎独立 1 GB 保留区；暖机把 AV 提前发生或增加 4 MB 块数 | 不能减少总数 |
| `ctl_set_cpu_model(A9)` | 无影响（实测 0 条在 ctl 上） | 无效 |
| 先 `ctl_get_tcg_buffer_size()` | 首次 AV 移到该 getter（`after_ctl=1, after_map=0`），后续 `ctl_set_cpu_model` 还会因调用顺序报 `UcError` | 只是搬家，不可取 |
| `ctl_set_tcg_buffer_size(0x100000/0x200000/0x300000)` | 首次写时照样 AV，随后 VEH 想 commit 4 MB 但 reservation 不足 → `VirtualAlloc` 失败 → AV 外抛成 **`OSError: exception: access violation writing 0x…`**，`mem_map` 失败 | **危险，反而变成真错误；不要用** |
| `ctl_set_tcg_buffer_size` = 4 MB / 8 MB / 16 MB / 64 MB / 1 GB | 仍各有 1 条首次 map AV、mem_map/emu 正常（r0=500） | 无效；commit 粒度固定 4 MB，调小只会更频繁 |
| 环境变量 | 未发现 unicorn 侧控制 lazy commit 的环境变量；唯一的“开关”是 Python `faulthandler` 是否启用 | 只能控显示，不能改机制 |
| 升级/降级 unicorn | 未测（本机 PyPI 不可达，也未尝试替换解释器包）；不同版本/构建可能不同 | 不建议在 v21 为噪声动依赖 |

**因此从调用侧无法安全消除**；降低只能靠 (a) 不启用 Python faulthandler（代价：失去原生崩溃栈，不建议全局做），或 (b) 报告/日志层对 stderr 做展示过滤、保留原始日志。

### 6.4 现有 `check_all` 148 行 / soak `av_noise_lines` 是否足够？

**足够作为现状的可观测与回归指标**，前提是口径写清：

- `check_all.py` 全量跑：用 `-o addopts=`，使 pytest 自带 faulthandler 插件生效 → stderr 产生 148 行；它已同时打印 pytest 摘要 + `pytest AV 噪声…：148 行`（m67），但成功时不落 stderr 原文。exit code 仍能抓真崩溃。
- soak：显式 `-X faulthandler` + `PYTHONFAULTHANDLER=1`，保存 `run_XX.stderr.log` 原文与 `av_noise_lines`/`stderr_bytes`；足以事后区分 4 MB 步进的良性栈与其它栈。
- 不足：两者都只存“计数/原文”，没有自动区分“148 条良性”与“含一条真 AV 的 148 条”。但真 AV 若致命会导致非零退出/缺摘要，soak/CI 已能捕获；若需更强保证，可另加“exit 0 且 summary 行存在”的硬判据（check_all 已有 summary/exit；soak 已解析 test_counts）。

---

## 7. 给 lead 的可执行建议（低风险优先）

1. **生产代码：不动。** 根因在 unicorn 2.1.4 Windows 运行库的 lazy-commit 设计，不在 `k3ii`；改 `mem_map`/`Uc` 调用方式无效，改 `UC_CTL_TCG_BUFFER_SIZE` 有真实失败风险。v21 保持现状、接受 148 为已知基线。
2. **文档/审计口径更新（推荐，零风险）**：在 v21 收口/审计答复中写：148 = 91 条首 map 初始化 + 57 条 emu_start 期间 4 MB 代码块提交；全部 first-chance 写 AV、被 unicorn VEH 提交后重试；exit 0、533 passed；e64/e65/e66 9/9 次 run 均 148 / 661,798 B。若引用旧报告，注明 crashhunt §6.1 的“栈顶固定 mem_map”应更正为 91 mem_map + 57 emu_start（同一根因），§0/§7 的退出崩溃是另一机制。
3. **可选：让 CI 日志更干净（只在 lead 明确要求时）**。两条路：
   - a) 保持现状：`check_all` 只打印计数 148；soak 只落裸日志。**推荐**，零风险、保留原生栈可见性。
   - b) 仅对“展示”过滤：子进程 raw stderr 照旧落盘；终端/摘要只输出非 `Windows fatal exception` 块（或按已知 unicorn TCG 栈 + 4 MB 特征过滤）。不要改 `pytest.ini` 或全局关 faulthandler；也不要在 `check_all.py` 里加 `-p no:faulthandler` 作为唯一措施（虽能立刻让 148 变 0，但真崩溃时失去 Python 栈）。
4. **不要把 `ctl_set_tcg_buffer_size` 当修复**；如有人在别处实验，请加 ≥4 MB 下限或在测试里避免。
5. **真崩溃排查口径**：看 exit code / 缺摘要 / dump；用 WER `%LOCALAPPDATA%\CrashDumps` 或 VEH 探针（`_analysis/av21/veh_plugin.py`）看 access 类型与故障页状态。真 AV 若为 read 或不在 RESERVE 4 MB 边界，立刻区分。
6. **验证已足够**：无需再跑全量/soak 来复证；若 lead 想要 v21 全量 148 的逐条 RVA 证据，可在空闲窗口用 `veh_plugin.py` 跑一次全量（预计 +~360s；本轮按约束未与 root 并发跑全量）。

---

## 8. 复现命令与交付物

```powershell
cd F:\gfx100s-emulator\pentax
$py = "C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe"

# 1) 最小复现（v21 噪声显示开关）
& $py -X faulthandler _analysis\av21\min_repro.py      # 3 条 AV / 2622 B / exit 0
& $py _analysis\av21\min_repro.py                       # 0 条 / 0 B / exit 0

# 2) 调用计数、大小、对齐、TCG buffer 大小（每项独立进程）
& $py _analysis\av21\probe_min.py all
& $py _analysis\av21\probe_heavy.py 3000000
& $py _analysis\av21\one_tcgsize.py default
& $py _analysis\av21\one_tcgsize.py 0x100000            # 观察 OSError

# 3) 静态：导出/导入、VEH 调用点、处理函数、故障指令
& $py _analysis\av21\dll_imports.py
& $py _analysis\av21\find_veh2.py
& $py _analysis\av21\disasm_range.py fn 0x110a0
& $py _analysis\av21\disasm_range.py fn 0x10eb4
& $py _analysis\av21\analyze_fault.py 0x379d0 0x60 0x50

# 4) 真实 pytest + VEH 插件（单文件，避免全量并发）
$env:PYTHONPATH = "F:\gfx100s-emulator\pentax\_analysis\av21"
$env:AV21_OUT = "F:\gfx100s-emulator\pentax\_analysis\av21\veh_pytest_armv7.json"
& $py -X faulthandler -m pytest tests\test_armv7_semantics.py -q -p veh_plugin -o addopts= -p no:cacheprovider
$env:AV21_OUT = "F:\gfx100s-emulator\pentax\_analysis\av21\veh_pytest_console2.json"
& $py -X faulthandler -m pytest tests\test_console_breakthrough.py -q -p veh_plugin -o addopts= -p no:cacheprovider
```

交付物（全部在 `_analysis/av21/`，除本报告 `_analysis/m74_av_noise_investigation.md`）：

| 文件 | 内容 |
|---|---|
| `veh.py` | VEH 探针核心：捕获异常码/RIP/访问类型/故障地址/全部寄存器/栈字/Python 帧链/故障瞬间 VirtualQuery；模块归属 |
| `veh_plugin.py` | pytest 插件：逐用例 AV 计数与 JSON 明细 |
| `min_repro.py` + `min_repro_with_fh.stderr.txt` / `min_repro_no_fh.stderr.txt` | 最小 faulthandler 复现（3 条 / 2622 B；0 条 / 0 B） |
| `probe_min.py` | 逐调用计数（Uc / ctl / mem_map / mem_write / emu_start / 5 次重复） |
| `probe_heavy.py` | 20 万/100 万/300 万条指令下的 4 MB 步进 AV |
| `one_tcgsize.py`、`probe_tcgsize.py`、`probe_tcgsize2.py` | `UC_CTL_TCG_BUFFER_SIZE` 实验（1 MB 失败；≥4 MB 仍 AV；getter 搬家） |
| `analyze_fault.py`、`disasm_range.py`、`dll_imports.py`、`find_veh.py`、`find_veh2.py` | PE/导出/导入/`.pdata`/capstone 静态分析；`find_veh.py` 是早期扫描（capstone 操作数类型写错未命中，结论以 `find_veh2.py` 的原始字节扫描为准） |
| `veh_pytest_armv7.json` / `.log` | armv7 文件：9 AV / 7 用例 / 全 RESERVE；日志 80,976 B |
| `veh_pytest_console2.json` / `.log`（及首轮 `console.*`、`baseline.*`、`baseline2.*`） | console 文件 9 AV 明细（以 `*2` 的真实模块归属为准）；`console2.log` 81,096 B，3 passed in 44.27s |

---

## 9. 局限与明确未完成

1. **未对 v21 全量 533 用例逐条装 VEH 采 148 条 RVA**（遵守“不与 root 并发跑重 CPU 全量”约束）：逐条 VEH 证据来自 2 个真实 pytest 文件（18 条 AV）+ 合成场景（3M 指令）；全量 148 的组成来自 e66 stderr 的 Python 栈解析（91/57）与两个文件的 1:1 对照。若需全量逐条 RVA，可在空窗口用 `veh_plugin.py` 跑一次（约 6 分钟）。
2. 静态分析无 PDB/符号：`0xaaec0`/`0x378a0`/`0x8c0f0` 等函数名按行为/调用关系描述为“TCG 序言/代码发射/引擎初始化链路”，未声称 QEMU 源码符号名；`VCRUNTIME140+0xfd50` 的 `0xfc40` 函数非导出，按指令模式与 `memcpy/memmove` 导出关系描述为 memcpy/memmove 家族的块拷贝路径；其直接调用者未在静态中追出（不影响 lazy-commit 结论）。
3. 未下载 unicorn 源码、未测试其它 unicorn 版本；`UC_CTL_TCG_BUFFER_SIZE` 只采样了 1/2/3/4/8/16/64 MB 与 1 GB；1 MB 失败已复现，2/3 MB 在 `probe_tcgsize.py` 首轮出现 OSError（当时尚未修正调用顺序），未单独重测但机制相同（commit 固定 4 MB 超过 reservation）。
4. 探针在 VEH 里调用 Python/ctypes/VirtualQuery，曾在前一轮“先触发未处理 OSError 后同进程继续”实验中出现 `Fatal Python error: _PyThreadState_Attach: non-NULL old thread state`（`probe_tcgsize2.py` 单进程多 size 实验）；随后每个 size 改为独立进程后全部干净，故视为探针/异常后 Python 状态问题，不影响对正常路径的结论。
5. 本次没有改动任何生产/测试代码；`_analysis/av21/__pycache__` 为脚本运行产物。
