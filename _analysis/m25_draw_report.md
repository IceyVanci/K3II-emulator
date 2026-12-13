# M25 报告：固件文本绘制链的**触发**与**推帧**（T2a / T2b）

固件 `_analysis/p0_image.bin`（16,838,656 B @ 0x02000000，零补丁、只读）
模拟器：Unicorn ARMv7-A Cortex-A9（`k3ii/engine/cpu.py`）
轮廓：P-cold 同构（复位 0x02000200、timer 关、strict）/ P-resume（`_checkpoints/boot.k3s`）
本轮只新增 3 个脚本 + 本报告；**未改** `k3ii/`、`tests/`、`docs/`、`README`，未改镜像，未 commit。

证据标注：**【实测】**=跑出来/逐条读出来的；**【推断】**=由实测+结构推出、未直接验证；**【未知】**=没查到，不编。
所有"存在/不存在"都带**发生次数**。

---

## ① 结论三行

| 问题 | 结论 | 等级 |
|---|---|---|
| **触发 = 固件自己还是宿主？** | **宿主**。标准启动的两个窗口里，4 个封装起点 + 4 个 draw_string 调用点 + draw_string + glyph_blit **命中全为 0**；连"往上 3 层"的 100 个上层函数与 258 个调用点也**全为 0**。但固件**有能力**自己触发（258 个 BL 调用点、38 个直接调用函数都在代码里，入口经**虚表**），只是那些界面（服务/开发/测试/错误提示屏）在本模拟器的运行里从没被调度过。 | 【实测】+【推断】 |
| **推帧 = 固件自己还是宿主？** | **宿主**。W0 的收尾 `bl 0x026FEB30` + `b 0x026FEBAC` **不是 present**：0x026FEB30 = 一次性单例 getter（**0 条 store**，全镜像 **135 处 BL** / 91 个函数在用它），0x026FEBAC = 4 字节跳板 → **0x0272C628 = D-cache 全清 + 无效化（CP15 c7,c14,2 循环）**（**0 条 store**，跳板被 **100 处 BL** / 63 个函数调用）。两者 2 层被调闭包内**没有任何设备块写**；DPU 窗口 0x20800000–0x2082FFFF 在两个动态窗口里**写 0 次**（commits=0）。 | 【实测】 |
| **用户菜单文本走不走这条链？** | **不走**。258 个调用点里有 **168 条常量串引用（137 条不同串）**，全部是**明文 ASCII**（0x025C9xxx / 0x0283xxxx–0x0286xxxx）；**落在编码文本块 0x02E38F53–0x02E50217 内的引用 = 0 条**。⇒ m22 的"宿主解码 → 固件绘制"标注不变。 | 【实测】 |

一句话：**这条链是"固件的服务/开发/错误提示屏 + 一段通用 cache 刷新"，不是"用户界面的 present"。在现在的模拟器里，触发和推帧都只能由宿主做——这跟代码结构一致，不是模拟器缺陷。**

---

## 1. 方法与脚本（全部新增）

| 脚本 | 作用 | 耗时 |
|---|---|---|
| `_analysis/m25_draw_callers.py` | 静态：全镜像 BL/BLX 调用图（字级，624,365 个目标 / 872,943 条边）→ 4 个封装函数体反汇编 + 1/2/3 层调用者树 + 258 个调用点的常量串/格式串/常量坐标 | ~12 s |
| `_analysis/m25_draw_dynamic.py` | 动态：380 个地址的命中次数（P1 复位 3.5M；P2 成熟启动态按**实际执行**指令计 1,001,820 条）+ DPU 计数器 + 正控 | ~30 s |
| `_analysis/m25_draw_present.py` | 推帧：0x26FEB30 / 0x26FEBAC / 其真目标 0x272C628 反汇编 + store→MMIO 解析 + 2 层闭包 + 固件上下文**直调**并 hook 全部写 | ~25 s |

复现：

```powershell
$py = "C:\Users\16454\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py _analysis\m25_draw_callers.py                 # ②③ 的静态数据
& $py _analysis\m25_draw_dynamic.py                 # ② 的动态命中（P1 + P2）
& $py _analysis\m25_draw_dynamic.py --p1only        # 只跑任务书指定的 3.5M 窗口
& $py _analysis\m25_draw_dynamic.py --cold 12000000 # P1 继续跑长窗口
& $py _analysis\m25_draw_present.py                 # ④ 静态 + 直调
& $py _analysis\m25_draw_present.py --static        # ④ 只静态
```

---

## ② 4 个封装的调用者树（带次数）

### 2.1 4 个封装：起始/结束地址与规模【实测】

| 封装 | 起址..终址 | 指令数 | 体内 `bl` 目标 | draw_string 调用点 | 收尾 | **BL 调用点** | **直接调用函数** |
|---|---|---|---|---|---|---|---|
| W0 | **0x025C9744..0x025C97D4** | 36 | 0x27114C4 ×3、0x2707650、0x27DB54C、0x27DB554、0x282A938、**0x282AC54**、**0x26FEB30** | 0x025C97BC | `bl 0x26FEB30` + `pop{..,lr}` + `b 0x26FEBAC` | **27** | **11** |
| W1 | **0x0269F430..0x0269F4EC** | 47 | 0x27114C4 ×3、0x2707650、0x27DB54C、0x27DB554、0x282A938 ×2、**0x282AC54** | 0x0269F4DC | `pop{..,pc}`（无收尾） | **224** | **22** |
| W2 | **0x0283EDF4..0x0283EE7C** | 34 | 0x27114C4 ×3、0x2707650、0x27DB54C、0x27DB554、0x282A938、**0x282AC54** | 0x0283EE6C | `pop{..,pc}` | **2** | **1** |
| W3 | **0x02862880..0x02862910** | 36 | 0x27114C4 ×3、0x2707650、0x27DB54C、0x27DB554、**0x282AC54** | 0x02862900 | `pop{..,pc}` | **5** | **4** |
| 合计 | | 153 | | 4 | | **258** | **38** |

**只有 W0 有"收尾"**——W1/W2/W3 都是直接 `pop {..,pc}` 返回。这一点改写了 m22 里"收尾有的…有的…"的模糊表述：【实测】4 个封装里 **1/4** 有收尾。

### 2.2 树的规模与形状【实测】

```
W0 0x025C9744  <- 27 条 BL / 11 个函数
W1 0x0269F430  <- 224 条 BL / 22 个函数      ← 主要来源
W2 0x0283EDF4  <- 2 条 BL / 1 个函数
W3 0x02862880  <- 5 条 BL / 4 个函数
第2层边 46 条；第3层边 52 条；去重节点合计 100 个函数
```

### 2.3 W0 的调用者（11 个函数，全部覆盖）【实测】

| 函数起址 | 本函数内 BL→W0 | 本函数自己被 BL | 函数体里的串线索（身份） | 第 2 层 |
|---|---|---|---|---|
| 0x025C9C28 | 7 | 2 | `CAMERA LOG DATA`、`TOTAL COUNT: %6ld`、`WIRELESS CH: %6ld` | 0x0283664C ← 0x0283744C |
| 0x025CA2F8 | 6 | 1 | `AF PINT OFFSET`、`[MENU] Exit`、`ICCD PINT: %4d[UM]` | 0x0285A830 ← 0x0285A874 |
| 0x025C97D4 | 4 | 1 | `%s`、`DSP VER:%d.%02d.%02d.%02d`、`REGION CODE: %02ld` | 0x0283664C ← 0x0283744C |
| 0x025C9F44 | 3 | 2 | `RELEASE TIMES`、`%4d`、`%4d / %4d` | 0x0285DEF0←0x0285DF40；0x02860438←0x02860880 |
| 0x025C9900 | 1 | **0** | — | — |
| 0x025C9948 | 1 | **0** | `CPU VER:%d.%02d.%02d.%02d` | — |
| 0x025C9AA4 | 1 | 1 | `DSP VER:%d.%02d` | 0x025C9BE4（自身 0 个 BL 调用者、0 处地址字面量） |
| 0x025C9B5C | 1 | 3 | `%s` | 0x025C9BE4 |
| 0x025CA220 | 1 | 1 | `I-CCD PINT OFF CLR...` | 0x0283664C |
| 0x025CA2B0 | 1 | 1 | `COLOR PINT COR CLR...` | 0x0283664C |
| 0x025CA734 | 1 | 1 | `SUPERIMPOSE ALL ON...` | 0x0285EA48 ← 0x0285EA84 |

⇒ W0 = **机内日志/服务信息屏**（CAMERA LOG、AF PINT OFFSET、CPU/DSP VER、RELEASE TIMES）。【实测+推断】

### 2.4 W1 的调用者（22 个函数，224 条 BL）【实测】

| 函数起址 | BL→W1 | 自己被 BL | 串线索（身份） | 第 2 层（个数） |
|---|---|---|---|---|
| 0x0285EC18 | **47** | 1 | `SWR/SWS/PRV/ISO/GREEN/GPS/DOOR/RAW/AEL/SD1/SD2/ERASE/4WOK/DISP/AF/LIVE/MENU/INFO/GRIP/36/MIC/HED/(B)` | 1 |
| 0x0285E090 | 19 | 2 | `LENS ROM READ/WRITE`、`READ`、`WRITE`、`Exit` | 2（均 0 调用者） |
| 0x0283664C | 18 | 1 | `WAIT...`、`COMPLETE...`、`C:KB%03ldDSP.BIN` | 1（←0x0283744C） |
| 0x0285B538 | 18 | 1 | `NOW LOADING`、`===LENS CPU F/W UPDATE===`、`---CURRENT INFO---`、`---UPDATE  INFO---`、`C:LENSCPU.bin` | 1（0 调用者） |
| 0x0285D5D8 | 17 | 2 | `Development Menu5`、`DSP CHIP VER`、`DISPLAY TEST`、`DUST REDUCTION TEST`、`MEDIA   TEST`、`BOARD    VER` | 2（均 0 调用者） |
| 0x028375EC | 14 | 3 | `Development Menu1`、`[MENU]`、`Cancel`、`[OK]`、`OK` | 2（均 0 调用者） |
| 0x02837EC0 | 12 | 2 | `Development Menu2`、`AF PINT DISP`、`CAMERA LOG DISP`、`SWITCH TEST` | 2（均 0 调用者） |
| 0x0283851C | 12 | 2 | `Development Menu3`、`DSP ADJ DAT CAMERA=>SD`、`DSP ADJ DAT SD=>CAMERA` | 2（均 0 调用者） |
| 0x02838BD4 | 11 | 2 | `Development Menu4`、`LENS CPU FWUP` | 2（均 0 调用者） |
| 0x0285C464 | 10 | 1 | `Strength` | 1（←0x0285C86C，自身 BL 2） |
| 0x0285D044 | 10 | **0** | `DRAM TEST Err %p`、`%p`（地址字面量 1 处） | — |
| 0x0285D378 | 7 | **0** | `MEMORY TEST 50Mbyte`、`0ch:Read  Mode`、`0ch:Write Mode`、`1ch:Read/Write`（字面量 1 处） | — |
| 0x0285C124 | 6 | 1 | `TestType`、`Read` | 1 |
| 0x0285C2E8 | 6 | 1 | `SDR104`、`Disable` | 1 |
| 0x0285C6F0 | 6 | 1 | `Slot`、`Slot0` | 1 |
| 0x0285AAC4 | 2 | **0** | （空白行） | — |
| 0x0285AC24 | 2 | **0** | `DISPLAY TEST`、`[OK] NEXT` | — |
| 0x0285AFBC | 2 | **0** | `PZ On`、`SDM On` | — |
| 0x0285BD44 | 2 | 5 | — | 5（←0x0285C86C 等） |
| 0x0283878C | 1 | **0** | `C:KB%03ldCPU.ADJ`、`C:KB%03ld.ADJ` | — |
| 0x0285B1E0 | 1 | **0** | `VLENS CTRL`（字面量 1 处） | — |
| 0x0285B3D8 | 1 | 1 | — | 1（0 调用者） |

⇒ W1 = **工厂/开发菜单族**：Development Menu1–5、DISPLAY TEST、MEMORY/DRAM TEST、LENS CPU FW UPDATE、DSP ADJ DAT 传输、SDR104 测试。【实测+推断】

### 2.5 W2 / W3 的调用者【实测】

| 封装 | 层 | 地址 | BL 次数 | 备注 |
|---|---|---|---|---|
| W2 | L1 | 0x0283EE7C | 2（调用点 0x0283F054 / 0x0283F0EC） | 该函数**自己 0 个 BL 调用者**、地址字面量 1 处 |
| W3 | L1 | 0x02862978 | 2（0x02862A14 / 0x02862A34） | 串 `Unknown Error`、`Command Error`、`Command Not Support`、`Script is Finished`；自身被 BL 8 次 |
| W3 | L2 | 0x0283A9B4 | 1 | 自身被 BL **32** 次；L3 有 12 个函数（0x0283B30C×11、0x0283B5D8×6、0x0283BCEC×4…） |
| W3 | L2 | 0x0283A8C8 / 0x0283A680 / 0x0283A804 / 0x0283AE74 / 0x0283AEE4 / 0x0283AF90 / 0x0283BC38 | 各 1–4 | 全部落在 0x0283xxxx 错误/命令处理区 |
| W3 | L1 | 0x0283AADC / 0x0283AB7C / 0x02862910 | 各 1 | 0x02862910 自己 0 个调用者 |

⇒ W2/W3 = **错误/命令结果对话框**（"Unknown Error / Command Error / Command Not Support / Script is Finished"）。【实测+推断】

### 2.6 树的顶层入口是**虚表**，不是 BL【实测】

第 2/3 层里有 6 个函数"**被 BL 0 次**"，其中 4 个的地址以**字面量**出现在 0x02A5xxxx/0x02A6xxxx：

```
0x0285A9C4 -> 字面量 @0x02A5FC60      0x0285E588 -> @0x02A5BD6C
0x0285E85C -> @0x02A5BD70            0x0285BAFC -> @0x02A6B0CC
0x025C9BE4 -> 0 处字面量（起点可能仍有偏差，或经计算地址调用）【未知】
```

⇒ "往上走 3 层"能走到的是"**屏幕绘制函数 ← 屏幕对象方法 ← 虚表槽**"。再往上的"谁调度这个屏幕"在 BL 图上**不存在**，必须先定位这些 0x02A5/0x02A6 表属于哪个类/对象的构造，才能继续。【实测+推断】

---

## ③ 常量字符串候选表

### 3.1 总账【实测】

| 指标 | 数值 |
|---|---|
| 扫描的 draw_string 调用点 | **258**（27+224+2+5） |
| 命中"常量串指针"的引用 | **168 条**（去重后 **137 条不同串**） |
| 分级 | `T1-arg3`（窗口内直接算出并作为 r3 传入）= **165**；`T3-window`（窗口内出现但没能证明是 r3）= **3** |
| 编码 | **ascii 168 / enc 0**；**落在编码文本块 0x02E38F53–0x02E50217 内的引用 = 0 条** |
| 界面的"格式串"（窗口内 bl/blx 时 r1/r0/r2 指向的常量串） | **320 条**（去重后含 `%01X` ×38、`%X` ×36、`NUMBER.%04X` ×15、`VER.%01d.%02d.%02d.%02d` ×14、`C:KB%03ldCPU.ADJ` ×11…） |
| 常量坐标（r1=y / r2=x 的最后定义，只统计 <0x1000） | y ∈ {0..9}（9 出现 28 次、4 出现 26 次、3 出现 22 次…）；x ∈ {0..23}（x=2 出现 50 次 = 左边距、x=18/22 = 右下按键提示） |

**两个结构性结论**（都影响判读）：
1. **很多屏是"画格式化缓冲区"**：调用点前窗口里有 `blx` 到 sprintf 类函数，字符串写在栈上（如 W0 的调用点 `0x025C9820` 的 r3 = `sp+8`）⇒ 屏幕上那些数字/版本串是**运行期拼出来的**，不是常量；能定位界面的反而是它的**格式串**（见 3.3）。【实测】
2. **坐标是写死的格子值**（y=行、x=列，24px/48px 见 m22），每个屏都是"标题 y=1 + 数据行 y=2..8 + 按键提示 y=9"，与 m22 的排版结论一致。【实测】

### 3.2 直接作为 r3 传入的常量串（按"像什么界面"排序，节选）

| 排序组 | 串地址 | 解码文字 | 次数 | 封装 | 调用点（所在函数） | y,x |
|---|---|---|---|---|---|---|
| **A 警告/错误** | 0x0285B7D4 | `ERROR` | 1 | W1 | 0x0285BA44 (0x0285B538) | 4,10 |
| A | 0x02862AE0 | `Command Not Support` | 1 | W3 | 0x02862A14 (0x02862978) | 0,0 |
| A | 0x02862AF4 | `Script is Finished` | 1 | W3 | 0x02862A34 (0x02862978) | 1,0 |
| **B 菜单标题** | 0x0283798C | `Development Menu1` | **6** | W1 | 0x02837790/0x028377C8/0x028377F8/… (0x028375EC) | 1,4 / 2,2 / 3,2 |
| B | 0x028381C0 | `Development Menu2` | 1 | W1 | 0x02838034 (0x02837EC0) | 1,4 |
| B | 0x0283884C | `Development Menu3` | 1 | W1 | 0x02838624 (0x0283851C) | 1,4 |
| B | 0x02838F00 | `Development Menu4` | 1 | W1 | 0x02838C68 (0x02838BD4) | 1,4 |
| B | 0x0285D960 | `Development Menu5` | 1 | W1 | 0x0285D73C (0x0285D5D8) | 1,4 |
| B 按键提示 | 0x02837AC8 / 0x02837AD0 / 0x02837AD8 / 0x02837AE0 | `[MENU]` / `Cancel` / `[OK]` / `OK` | 各 1（Menu2/3/4 同样各 1） | W1 | 0x028378FC/0x02837918/0x02837938/0x02837954 (0x028375EC) | 9,2 / 9,8 / 9,18 / 9,22 |
| B 按键提示 | 0x0285ACF4 | `[OK] NEXT` | 1 | W1 | 0x0285AC80 (0x0285AC24) | 9,2 |
| B 测试屏 | 0x0285ACE4 | `DISPLAY TEST` | 1 | W1 | 0x0285AC64 (0x0285AC24) | 1,2 |
| B 测试屏 | 0x0285D9E8 | `DISPLAY TEST` | 1 | W1 | 0x0285D7F8 (0x0285D5D8) | 6,2 |
| B 测试屏 | 0x0285DA04 | `MEMORY  TEST` | **3** | W1 | 0x0285D81C/0x0285D850/0x0285D884 (0x0285D5D8) | 7,2 / 8,2 / 8,14 |
| B 测试屏 | 0x0285D4C8 | `MEMORY TEST 50Mbyte` | 1 | W1 | 0x0285D3DC (0x0285D378) | 1,2 |
| B 测试屏 | 0x028381D8 | `SWITCH TEST` | **2** | W1 | 0x02838060/0x02838090 (0x02837EC0) | 2,2 / 3,2 |
| B 测试屏 | 0x0285D9B0 | `DUST REDUCTION TEST` | 1 | W1 | 0x0285D7B0 (0x0285D5D8) | 4,2 |
| B 测试屏 | 0x0285D51C | `[OK] Start  [SWS] Stop` | 1 | W1 | 0x0285D49C (0x0285D378) | 9,2 |
| B 测试屏 | 0x0285D4DC/0x0285D4EC/0x0285D4FC/0x0285D50C | `0ch:Read  Mode` / `0ch:Write Mode` / `1ch:Read  Mode` / `1ch:Write Mode` | 各 1 | W1 | 0x0285D3FC/0x0285D41C/0x0285D43C/0x0285D45C | 2..5,4 |
| **C 启动/维护** | 0x0285BA6C | `===LENS CPU F/W  UPDATE===` | 1 | W1 | 0x0285B868 (0x0285B538) | 1,0 |
| C | 0x0285BA88 / 0x0285BAC0 | `---CURRENT INFO---` / `---UPDATE  INFO---` | 各 1 | W1 | 0x0285B888 / 0x0285B910 | 2,4 / 5,4 |
| C | 0x0285B7DC | `NOW LOADING` | 1 | W1 | 0x0285B568 (0x0285B538) | 4,7 |
| C | 0x02838894 / 0x028388AC | `DSP ADJ DAT CAMERA=>SD` / `DSP ADJ DAT SD=>CAMERA` | 各 1 | W1 | 0x02838698 / 0x028386BC (0x0283851C) | 4,2 / 5,2 |
| C | 0x0285D994 | `DSP CHIP VER` | 1 | W1 | 0x0285D78C (0x0285D5D8) | 3,2 |
| **D 机内日志/服务** | 0x025C9DF4 | `CAMERA LOG DATA` | 1 | W0 | 0x025C9C74 (0x025C9C28) | 2,6 |
| D | 0x025CA4FC | `AF PINT OFFSET` | 1 | W0 | 0x025CA398 (0x025CA2F8) | 1,6 |
| D | 0x025CA174 | `RELEASE TIMES` | 1 | W0 | 0x025C9FA4 (0x025C9F44) | 2,5 |
| D | 0x025C9E40 | `[MENU] Exit` | 1 | W0 | 0x025CA3B8 (0x025CA2F8) | 9,2 |
| D | 0x025CA194 | `END` | 1 | W0 | 0x025CA0BC (0x025C9F44) | 6,8 |
| D 外设测试 | 0x0285E51C / 0x0285E54C / 0x0285E554 / 0x0285E564 | `LENS ROM READ/WRITE` / `READ` / `WRITE` / `Exit` | 各 1 | W1 | 0x0285E254/0x0285E470/0x0285E490/0x0285E4D0 (0x0285E090) | 1,3 / 6,2 / 7,2 / 8,8 |
| D 外设测试 | 0x0285B284 | `VLENS CTRL` | 1 | W1 | 0x0285B21C (0x0285B1E0) | 3,7 |
| D 外设测试 | 0x0285D940 | `(((DUST REDUCTION)))` | 1 | W1 | 0x0285D6BC (0x0285D5D8) | 4,2 |
| D 外设测试 | 0x0285E508..0x0285E518 | 空白格（`>` 空格串） | 各 1 | W1 | 0x0285E184/0x0285E1D0/0x0285E214 | ,0 / ,18 |
| D 状态条 | 0x0285F038…0x028602EC + 0x0285F450…0x0285F888 | `SWS`/`SWR`/`PRV`/`AF`/`LIVE`/`GREEN`/`GPS`/`DOOR`/`RAW`/`AEL`/`SD1`/`SD2`/`ERASE`/`4WOK`/`4WR`/`4WL`/`4WD`/`4WU`/`DISP`/`MENU`/`INFO`/`ISO`/`XVAVSET`/`AFAREA-S`/`AFMD-S`/`AEMD`/`GRIP`/`36`/`MIC`/`HED`/`(B)` | **47 条 / 44 个不同串** | W1 | 0x0285ECB0…0x0285FF28（**全部在函数 0x0285EC18 内**，该函数对 W1 有 47 条 BL） | 多数 y=1..6 |
| D 其他 | 0x02837404/0x02837414/0x02837424 | `AF F5.6 Only` / `AF F2.8 Only` / `No Lens G200 Drive` | 各 1 | W1 | 0x02837230/0x0283728C/0x028372E8 (0x0283664C) | 4,6 |
| D 空白 | 0x0285C6DC / 0x0285C028 / 0x0285D370 / 0x0285D364 | 空白填充串 | 6 / 4 / 4 / 2 | W1 | 见脚本输出 | — |

**界面猜测分组（次数 = 引用该组的调用点数）**：
```
A 警告/错误提示              1
B 菜单/设置项/按键提示       65
C 启动/维护提示              3
D 通用/未定                 99
```
（分级口径是关键词匹配，见脚本 `ui_guess()`；"D 通用/未定"里绝大多数是空格/单字母状态位，无法单独判断身份。【推断】）

### 3.3 格式串（说明"屏幕文字是拼出来的"）TOP 12【实测】

| 地址 | 格式串 | 引用次数 | 出现在哪个函数 |
|---|---|---|---|
| 0x0285E53C | `%01X` | 38 | 0x0285EC18（状态条屏） |
| 0x0285FD48 | `%X` | 36 | 同上 |
| 0x0285BA9C | `NUMBER.%04X` | 15 | 0x0285B538（LENS CPU FW UPDATE） |
| 0x0285BAA8 | `VER.%01d.%02d.%02d.%02d` | 14 | 同上 |
| 0x02838830 | `C:KB%03ldCPU.ADJ` | 11 | 0x0283851C（Development Menu3） |
| 0x025C9E04 | ` TOTAL COUNT: %6ld` | 9 | 0x025C9C28（CAMERA LOG） |
| 0x02836AD4 | `COMPLETE...` | 9 | 0x0283664C（DSP 更新屏） |
| 0x02836B00 | `C:KB%03ld.ADJ` | 9 | 同上 |
| 0x0285C6D0 | `Strength` | 8 | 0x0285C464 |
| 0x0285D35C / 0x0285D360 | `o` / `%p` | 8 / 8 | 0x0285D044（DRAM TEST） |
| 0x0285D92C | `Board Version:%02X` | 8 | 0x0285D5D8（Development Menu5） |
| 0x025C9A10 | `DSP VER:%d.%02d.%02d.%02d` | 5 | 0x025C9948 / 0x025C9AA4（W0 的 CPU/DSP VER 屏） |

---

## ④ present 反汇编要点与 DPU 写证据

### 4.1 0x026FEB30（W0 收尾里的 `bl`）= **一次性单例 getter**，不是 present【实测】

```
0x026FEB30  ldr  r0, [pc, #0x13c]   ; [0x026FEC74]=0x4041E828   ← 守卫字
0x026FEB34  push {r4, lr}
0x026FEB38  ldr  r0, [r0]           ; r0 = [0x4041E828]
0x026FEB3C  tst  r0, #1
0x026FEB40  bne  #0x26feb70         ; bit0 已置 → 直接返回单例
0x026FEB44  ldr  r0, =0x4041E828
0x026FEB48  bl   #0x27126ac         ; 加锁/取引用
0x026FEB4C  cmp  r0, #0
0x026FEB50  beq  #0x26feb70         ; 抢不到锁 → 跳过
0x026FEB54  ldr  r0, =0x404A4550    ; ← 单例对象（在 RAM）
0x026FEB58  bl   #0x026feaec        ; 构造它
0x026FEB5C  ldr  r2, =0x02000000    ; 镜像基址
0x026FEB60  sub  r1, pc, #0x94      ; r1 = 0x026FEAD4
0x026FEB64  bl   #0x0271248c        ; 一次性注册（r0=0x404A4550, r1=0x026FEAD4, r2=镜像基址）
0x026FEB68  ldr  r0, =0x4041E828
0x026FEB6C  bl   #0x027126ec        ; 解锁
0x026FEB70  ldr  r0, =0x404A4550
0x026FEB74  pop  {r4, pc}           ; return &singleton;
```

判据（全部【实测】）：
1. **函数体 0 条 store**（脚本 `analyze_stores` 逐条扫，`store 条数 = 0`）⇒ 它自己**不可能**写任何 MMIO；
2. 返回 0x404A4550（一个 RAM 单例）；守卫字 `[0x4041E828] & 1`；
3. **全镜像 135 处 BL / 91 个函数**在调它 —— 典型"静态对象取用"工具，**不是**显示器专用；
4. 第一条指令就覆盖 r0 ⇒ **参数无意义**。动态抓到的 3 次调用参数毫无规律（`r0=0x5A` / `r0=0x8041C010` / `r0=0x20`），与之吻合；
5. 直调（真实参数）：**执行 8 条**就返回（守卫已置 → 走快路径），捕获的 2 条写是它自己的 `push {r4,lr}`（到 0x40A0DDA0/DA4 栈），**DPU 写 0 次**。

### 4.2 0x026FEBAC（W0 尾跳目标）= 4 字节跳板 → 0x0272C628 = **D-cache 清/无效化**【实测】

```
0x026FEBAC  b  #0x272c628            ← 全部内容就这一条

0x0272C628  push {r4-r8, sb, sl, fp, ip, lr}
0x0272C62C  mrs  ip, apsr
0x0272C630  cpsid i                  ; 关中断
0x0272C634  mrc  p15, 1, r0, c0, c0, 1   ; CCSIDR
0x0272C638  ands r3, r0, #0x7000000      ; 取 cache level 数
0x0272C63C  lsr  r3, r3, #0x17
0x0272C640  beq  #0x272c6b0
0x0272C648  add  r2, sl, sl, lsr #1
0x0272C64C  lsr  r1, r0, r2
0x0272C650  and  r1, r1, #7              ; line size
0x0272C654  cmp  r1, #2
0x0272C658  blt  #0x272c6a4
0x0272C65C  mcr  p15, 2, sl, c0, c0, 0   ; CSSELR = level
0x0272C660  isb  sy
0x0272C664  mrc  p15, 1, r1, c0, c0, 0   ; CCSIDR
0x0272C668  and  r2, r1, #7 ; add r2,r2,#4    ; 每行字节数 log2
0x0272C670  movw r4, #0x3ff ; ands r4, r4, r1, lsr #3   ; 相联度-1
0x0272C678  clz  r5, r4
0x0272C67C  movw r7, #0x7fff ; ands r7, r7, r1, lsr #13 ; 组数-1
0x0272C684  mov  sb, r4
0x0272C688  orr  fp, sl, sb, lsl r5      ; way 部分
0x0272C68C  orr  fp, fp, r7, lsl r2      ; set 部分
0x0272C690  mcr  p15, 0, fp, c7, c14, 2  ; ★ DCCISW：clean & invalidate D-cache line by set/way
0x0272C694  subs sb, sb, #1 ; bge 0x272c688
0x0272C69C  subs r7, r7, #1 ; bge 0x272c684
0x0272C6A4  add  sl, sl, #2 ; cmp r3, sl ; bgt 0x272c648   ; 下一个 cache level
0x0272C6B0  msr  cpsr_c, ip             ; 恢复中断
0x0272C6B4  dsb  sy
0x0272C6B8  pop  {r4-r8, sb, sl, fp, ip, pc}
```

判据（全部【实测】，除"它叫 cache flush"是【推断】）：
1. **函数体 0 条 store**；`c7,c14,2` = ARMv7 `DCCISW`（按 set/way 清+无效化 D-cache），配合 CCSIDR/CSSELR 的读法就是"**清整个 D-cache**"的标准循环 ⇒ 命名【推断】（未在真机验证），但指令字与循环结构是【实测】；
2. **跳板 0x026FEBAC 被 100 处 BL / 63 个函数**调用（真目标 0x0272C628 另有 2 处 BL）⇒ 这是**通用工具**，全固件到处在用；
3. 直调：**执行 2,975 条**（缓存循环按 unicorn 报的 CCSIDR 值跑），捕获 10 条写**全部是它自己的 `push` 栈帧**（0x40A0DD80..9C，pc=0x272C628），**DPU 写 0 次**；
4. 动态：3.5M 窗口里 0x0272C628 被命中 **1 次**（ins=3,270,740，LR=0x026E80AC，属于函数 0x026E8068）——**不是**从 W0 来的；同时 DPU 窗口**写 0 次**。

∴ W0 的收尾语义是 **`return cache_clean_invalidate(singleton());`**（先取一次单例，再清 D-cache）——这正好是"画完像素后让 DMA 看到"的必要动作，**但 MMIO 触发不在这里**。

### 4.3 DPU 写证据（与 `k3ii/devices/dpu.py` 逐项对照）【实测】

| 项目 | 结果 |
|---|---|
| 0x026FEB30 函数体 store | **0** 条 |
| 0x0272C628 函数体 store | **0** 条 |
| 0x026FEB30 的 2 层闭包（9 个函数） | 22 条 store：**18 条不可定 + 4 条 RAM**；**设备块写 0** |
| 0x0272C628 的 2 层闭包（1 个函数） | **0** 条 store |
| 写到的 DPU 偏移 | **一个都没有**（无法对照 `COMMIT_OFF 0x1C` / `WINDOWS +0x11000..+0x1E000` / `EXPAND 0x20000` / `IDENT 0x514`） |
| 直调时的 DPU 写 | 0x026FEB30：**0 次**；0x026FEBAC/0x272C628：**0 次** |
| 动态 P1（复位 3.5M）DPU 写 | **0 次**；dpu 计数器 `commits=0 uploads=0 expand=0 other=0 ident_reads=0` |
| 动态 P2（成熟启动态 1,001,820 条实际执行）DPU 写 | **0 次**；同上全 0 |
| 固件里唯一已知的 DPU 写入口 0x024F4D14 / 0x024F4D40 | 动态**命中 0 / 0**；静态 BL 调用 2 处（0x024F366C、0x024F4414，这两个自己又**0 个 BL 调用者** ⇒ 也走间接） |

**是否像"设帧基址 + 触发"？** —— **不像，也不是**。它们：0 条 store；不碰 DPU；一个是单例 getter、一个是 cache 维护。**DPU 的提交寄存器 0x2080001C 在这条链上从未被写。**

### 4.4 动态命中总表（380 个监视地址）【实测】

**P1：复位 0x02000200 起跑，max_ins = 3,500,000**（实际执行 3,499,965 条；stop=max-instructions；pc=0x02712D20；控制台 `'Root\r\n'`；SVC 3,641 次；WFI 0 次）

| 地址 | 含义 | **命中次数** | 首次 ins |
|---|---|---|---|
| 0x025C9744 | W0 封装起点 | **0** | — |
| 0x0269F430 | W1 封装起点 | **0** | — |
| 0x0283EDF4 | W2 封装起点 | **0** | — |
| 0x02862880 | W3 封装起点 | **0** | — |
| 0x025C97BC | W0→draw_string | **0** | — |
| 0x0269F4DC | W1→draw_string | **0** | — |
| 0x0283EE6C | W2→draw_string | **0** | — |
| 0x02862900 | W3→draw_string | **0** | — |
| 0x0282AC54 | **draw_string** | **0** | — |
| 0x0282A940 | glyph_blit | **0** | — |
| 0x026FEB30 | "present A"（= 单例 getter） | **3** | 657,638（**LR=0x02517AE0**，函数 0x02517ACC；另 2 次来自 0x02795280 / 0x02517BC4） |
| 0x026FEBAC | "present B"（= cache 跳板） | **0** | — |
| 0x0272C628 | cache 清/无效化（真目标） | **1** | 3,270,740（LR=0x026E80AC，函数 0x026E8068） |
| 0x0271248C | 单例注册助手 | **283** | 271,059（LR=0x0276C218） |
| 0x02752FA4 / 0x02752074 / 0x02795764 | 旧称 present shell/body/commit | **0 / 0 / 0** | — |
| 0x024F4D14 / 0x024F4D40 | 显示上传 / 上传循环体 | **0 / 0** | — |
| **调用者树 100 个函数 + 258 个调用点** | — | **全部 0** | — |
| 0x022EC204 | **正控** SVC 派发入口 | **3,641** | 100,312 ⇒ 钩子/窗口有效 |

**P2：从 `_checkpoints/boot.k3s` 续跑（ins 1,140,000,000 起、11,399 tick 起），按"实际执行"计 1,001,820 条**（跑到 ins=1,160,000,000、tick 11,599；stop=max-instructions；**注意：Cpu.ins 会因为 WFI 快进，不能当执行数**）

| 地址 | 命中次数 |
|---|---|
| 4 个封装起点 / 4 个 draw_string 调用点 / draw_string / glyph_blit / 0x026FEB30 / 0x026FEBAC / 0x0272C628 / 0x024F4D14 / 旧称 present ×3 | **全部 0** |
| 调用者树 100 函数 + 258 调用点 | **全部 0** |
| 正控 0x02151A30（idle 循环） | 100 |
| 正控 0x022EC204（SVC 派发） | 421 |

⇒ **两个窗口共 380 个地址、1,001,820+3,499,965 条执行指令里，绘制链一次都没进；DPU 一次都没被写。**
（前轮旁证：`_analysis/m14_b0_watch.py` 在 P-resume 稳态 60,000,000 条窗口里，14 个界面站点同样全 0。【实测-前轮，未复核】）

---

## ⑤ 下一步建议

**对"文案/排版"（结论不变，只是加固）**
1. 保持 `k3ii/host/fwtext.py` 的 **B2 标注**（固件字库渲染 · 宿主触发）。本轮再加一条硬证据：**用户菜单文本库的引用次数在 draw 链上是 0**（168 条常量串引用里 0 条落在文本块）。
2. 若要给"用什么界面"写进文档：本链上能证明身份的界面是**服务/开发/测试/错误**屏（Development Menu1–5、DISPLAY TEST、MEMORY TEST、LENS CPU F/W UPDATE、CAMERA LOG、Command Not Support）。**用户拍摄/回放菜单不在这条链上**（0 条引用）。

**对"触发"（T2a）**
3. 想要"固件自己触发"，卡点不在 draw 链，而在**虚表**：第 2/3 层已出现"0 个 BL 调用者、地址字面量在 0x02A5xxxx/0x02A6xxxx"的函数（0x0285A9C4@0x02A5FC60、0x0285E588@0x02A5BD6C、0x0285E85C@0x02A5BD70、0x0285BAFC@0x02A6B0CC）。下一步应该做的是 **`m26_vtable.py`**：以这些字面量的**所在地址**为种子，反查写这些表项的**构造/初始化函数**（`str <funcaddr>, [rt]` 的字面量前 4 字节即类指针），得到"屏幕类 → 实例 → 方法表"，再看谁 `blx` 这些槽位。
4. 更省的一条路：**动态 hook 表读**。在 P-resume 窗口里 hook 0x02A5FC60 一带（0x02A5B000–0x02A70000 的读），看有没有任何代码在取这些槽位；有 ⇒ 顺着 LR 找调用者；没有 ⇒ 说明对应屏幕对象**根本没被构造**（那样"固件自己触发"就不是排期问题而是**世界状态缺失**，需要在模拟器里补事件）。
5. 另一条备选：把 0x0285EC18 / 0x0283664C / 0x028375EC 这几个"屏幕绘制函数"当**探针**，在 P-resume 上直接 `bl` 它们（直调协议已在 `k3ii/host/fwtext.py::_call` 里验证过），就能证明"若被调度，它会把整屏画出来"——这是 G2(a) 的**可达性**证据（仍不是"自然调度"，要标注）。

**对"推帧"（T2b）**
6. 本轮已结案为**负结论**：收尾 = `cache_clean_invalidate(singleton())`，**不写 DPU**。所以"把 host 搬 buffer 换成固件搬"的目标**不能靠这条链**。
7. 真正要打的入口是 0x024F4D14（docs §29 已闭环）。它的两个上游 0x024F366C / 0x024F4414 **都是 0 个 BL 调用者、0 处地址字面量** ⇒ 也是间接入口（多半是显示器对象的成员函数，经对象指针 + 固定偏移调用，所以既无 BL 也无字面量）。建议下一步：**找显示器对象**——从 0x024F4D14 回溯它读的对象字段（如 `ldr rX,[rY,#off]` 的 rY 来源），定位对象全局，再看该全局的写者（构造/初始化），这条会比继续在 BL 图上爬有效。
8. 工程上可以直接复用本轮断言：**"draw 链 380 地址全 0 + DPU 写 0"** 作为 `--auto` 的回归项（脚本已参数化，`--p1only` 只要 10 s）。哪天固件自己画了会立刻报警。

**已知局限（不许当成"全查清"）**
- `func_start()` 是字级启发式（向上找 `push{...,lr}`）；6 个"0 个 BL 调用者"的节点里 **0x025C9BE4 既无 BL 也无字面量**，其起点可能仍偏或经计算地址调用【未知】。
- 静态"常量串"只覆盖 **pc 相对 `add`** 与 **字面量池** 两种形态；经结构体字段间接取的串会漏。但动态 0 命中使这个漏洞**不影响**"宿主触发"的结论（因为整条链一次都没执行）。
- 0x40A0DDA0 一带的写是**栈**（`push` 的落点），不要误读成"固件动了某块纹理内存"。
- `c7,c14,2` 命名成 DCCISW 依据是 ARMv7 ARM 的编码表，**未在真机验证**；unicorn 对该指令是 no-op，所以直调只是"跑完了循环"，不等于真清了 cache。【推断】
