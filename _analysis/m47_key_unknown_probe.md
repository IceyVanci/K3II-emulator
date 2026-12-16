# m47：KEY91 (0x21) 名字 与 DISP(0x1F)/INFO(0x05) 未定项的只读探针（2026-12-16 20:07–20:20）

> 只读调查：未改 `k3ii/`、tests、文档；未跑 pytest / check_all；镜像未改（sha256 `1B87BF35B290E4B4E8910BEB4055C34F97504B65E249AD65E5CCC0402BD14CFC`，16,838,656 B，与 `gpio_map.md` 一致）。
> 临时脚本全部在 `_analysis/m47_*.py`（只读镜像）。本报告为唯一新建文档。
> 已有结论不重复论证：读 `_analysis/m44_keys_real_display.md`、`d_keysemantics.md` §1.6/§2.3/§3/§5、`gpio_map.md`。

## 0. 一句话

**没有找到 0x21 的新名字，也没有能把 DISP↔INFO 钉死的动作级证据。** 新增的是：0x91 的 mode-2 快路径全图只有一个调用点、它的完整门槛/后续序列；A9 的 id→状态位 访问器 40 个调用点没有读 0x05/0x1F/0x21；手册全文没有 “DISP” 这个词。以下区分【新实测】/【继承】/【仍未定】。

---

## 1. 0x91 / 0x21（开关 ID 0x21）

### 1.1【新实测】整个镜像里 `0x0209C720(...,2)` 只有一个 BL 调用点：0x0207A170

用 `m47_callers.py 0x0209C720` 做 4 字节对齐 ARM `BL` 字扫描，共 11 个直接调用点。逐点看调用前最后一条写 r1 的指令（`m47_m92.py`）：

| 调用点 | mode (r1) |
|---|---|
| 0x02024338 | 1 |
| 0x02024F80 | 3 |
| **0x0207A170** | **2（唯一）** |
| 0x02024354, 0x02025444, 0x02026304, 0x02077614, 0x02077694, 0x02078A90, 0x02078F14, 0x0207A284 | 0 |

（只覆盖 BL 直接调用；未包括间接/函数指针调用。mode 的判法 = 调用前 24 字节里最后一条写 r1 的 mov。）

### 1.2【新实测】mode 2 调用点的上下文：0x0207A08C–0x0207A220（函数起点 0x0207A08C）

该函数入口先看 `ldrb r0,[r0,#0xb7]; cmp r0,#0; popeq`（0x0207A094–0x0207A09C）⇒ [r4+0xb7] 非 0 才继续。到 0x0207A154 起的相关序列（ARM 模式反汇编）：

```
0207A154  bl       0x20B7A38
0207A158  ldr      r0, [r4, #0xac]
0207A15C  bl       0x20B8698      ; 该桩= ldrb r0,[r0,#0x159]; bx lr
0207A160  cmp      r0, #0
0207A164  beq      0x207A1A4      ; 标志为 0 就跳过整段
0207A168  ldr      r0, [r4, #0x74]   ; CSwitchService 对象
0207A16C  mov      r1, #2
0207A170  bl       0x209C720      ; 只折算 0x91 → byte5.bit7
0207A174  ldr      r0, [r4, #0x6c]
0207A178  ldr      r1, [pc, #0x2d8] ; @0x0207A458 = 0x40080020
0207A17C  bl       0x2074FC0      ; 4 槽 listener 分发（vtable+0x24），r1=0x40080020
0207A180  ldr      r0, [r4, #0x74]
0207A184  bl       0x209CCCC      ; 由快照重算 13 字节边沿：+0x4c 当前 / +0x59 按下 / +0x66 松开 / +0x73 变化
0207A188  mov      r2, #0
0207A18C  mov      r1, #2
0207A190  mov      r0, r4
0207A194  bl       0x207758C      ; (r4, 2, 0) 状态机调用，语义未定
0207A198  ldr      r0, [r4, #0xac]
0207A19C  mov      r1, #0
0207A1A0  bl       0x20B86B0      ; 该桩= strb r1,[r0,#0x159]; bx lr → 清标志
```

- 【新实测】0x020B8698（读 +0x159）的 BL 调用者只有 0x0207A15C；0x020B86B0（写 +0x159）的 BL 调用者只有 0x0207A1A0（`m47_callers.py` 结果）。即这对 getter/setter 就是为这一段服务的。
- 【新实测】0x0209CCCC 的反汇编（0x0209CCCC–0x0209CD58）里 `+0x4c/+0x59/+0x66/+0x73` 四个 13 字节区在 0xd 循环中写入，语义=由新快照重算按下/松开/变化边沿。
- 【新实测】0x0207A08C 没找到任何 `BL` 调用者，也没有找到 4 字节对齐的字面指针（`m47_callers.py` / `m47_refs.py`）⇒ 这条函数是谁在什么时机调到的 = **未定**（可能是跳转表/虚表相对偏移，未继续挖）。
- 这段上下文只能说明「条件满足时，先单独刷新 0x91、发一次 0x40080020 通知、重算边沿、调 (r4,2,0)、清标志」；**没有任何名字/字符串线索**，不能据此给 0x91 定名。

### 1.3【新实测】+0x159 不是 0x91 专属指纹

全镜像 ARM 线性扫描（`m47_sweep.py '#0x159'`）75 条命中。除上节 getter/setter 外，还有别的类在读写同一偏移，例如：

- 0x0202542C–0x02025444：另一个类（r4 不同）同样「读 +0x159 非 0 → 清 0 → `0x209C720([r4+0xf4], mode 0)`」；
- 0x020245CC 条件成立时 `strbne sb,[r4,#0x159]`（置 1），0x020245D0 再读、0x020245DC 清；
- 0x0202218C / 0x020228E4 / 0x02023594 / 0x02024838 / 0x02024900 / 0x0208FC30 等也写它。

⇒ 只凭「+0x159 标志」不能认定它就是 0x91 的语义。是哪个类把 [r4+0xac]+0x159 置 1 的：**未找到**（对 setter 0x020B86B0 只有 0x0207A1A0 的清零调用；置位可能是别的类的直接 strb 或间接调用）。

### 1.4【新实测/继承】名字线索：能查的都否掉了

1. **CSwitchTestMode 代码区扫描**（0x0285EBC0–0x0285FF80，`m47_scan_region21.py`）：立即数 `0x21` **0 条**；该区只有 `#0x20`（MENU，0x0285F0E4）。没有「漏抽的 0x21 名字」。——与 `d_keysemantics.md` §3（表里无 0x21）一致。
2. **名字池里的多余串不是 0x21 的名字**：`0285F86C GRIP`、`0285F878 AC:OFF`、`0285F880 AC:ON` 在池里，但 GRIP 的唯一 PC 相对引用是 0x0285F604 `add r3,pc,#0x260`，属于另一段打印块（不走 `mov r1,#<id>; ISwitch::changed(id)` 的结构，随后还有 AC:OFF/AC:ON），是状态/附件说明文字；**没有证据把它当 0x21 的名字**。
3. **A9 侧名字串**：`eUiSwitchId_*` 全镜像只有 16 条（0x247D49B 起），只覆盖 `4wUp/Down/Left/Right/UpRight/DownRight/DownLeft/UpLeft` 的 down/up 日志；`eSwitchId_*` 只有 0x251B100 起 `SwR On/4wOk/4wUp/4wDown/4wLeft/4wRight` 和 0x267540A `eSwitchId_Raw`。**没有 0x21 候选名。**
4. **0x020BE3F0 的 id 0x21 表项（0x020BE4F8）** 没有被任何 4 字节字面指针直接指向（同样查了 0x1F/0x05 的表项 0x020BE4E8/0x020BE4D0：也 0 命中）⇒ 消费方是按 id 算索引，不是按表项地址引用。
5. **A9 的 id→状态位 API `0x02786418` 的 40 个 BL 调用点，全部是静态 id**（`m47_r1setters.py`，对调用前 0x40 字节回溯最后一条写 r1 指令）。去重后的 id 集合：`08 09 0A 0B 0C 0D 0F 15 16 19 1A 1B 1C 1E 2C 2D 31` —— **没有 0x05、0x1F、0x21**。`0x02786450` 的 5 个调用点（0x02525300/14/28/3C/50）分别是 id 1/2/4/3/0（四向）。⇒ 这一族具体 API 不是这三个 id 的消费路径（不排除经由别的函数/直接位测试消费）。

**仍未定**：0x91 = 哪个物理键。只能引用 m44 的未定状态（“可能是 Playback 等”仅是猜测，本轮**没有**证据，不要写进键名表）。

---

## 2. DISP(0x1F) vs INFO(0x05)

### 2.1【新实测】手册文本里没有 “DISP”

对 `_analysis/refs/k-3-2.txt` 全文检索：`DISP` 0 命中；`INFO button (G)` 仅 1 条（line 446）：

> `g INFO button (G)` / `Changes the style of the display on the monitor. (p.10, p.14)`

p12（line 510–513）：按 G 显示 control panel，再按 G 切换「type of information displayed」；line 5914–5916（PDF p70）：回放时按 G 显示 display style selection screen。手册**没有**把任何键叫 DISP。

### 2.2【继承 + 本轮未推翻】固件名

0x1F → `DISP`（名串 0x0285F848，引用点 0x0285F494）；0x05 → `INFO`（名串 0x0285F460，引用点 0x0285F1B0）。两者都在本机开关表 0x020BE3F0（0x1F=(5,0x20) 直读 GPIO0x8F；0x05=(0,0x20) 矩阵 group0 bit5）。

### 2.3 结论：仍不能定

- 语义上 DISP 呼应手册 “style of the display”，但固件另有字面就叫 **INFO** 的开关 0x05；名字更贴的 `INFO` 与语义更贴的 `DISP` 各占一边，**都不是证据**。
- 本轮想在固件里找 0x1F/0x05 的动作消费者来分辨，没找到：A9 的 0x02786418 40 个静态 id 调用点既没有 0x1F 也没有 0x05（§1.4-5），也无法从「display style / control panel」侧定位到具体判 id 的代码。
- 维持 m44 的「推断是同一个键，未实机核实」；**不能说定**。

---

## 3. 明确否定 / 仍未定（速查）

| 项 | 判定 | 依据 |
|---|---|---|
| CSwitchTestMode 内有漏抽的 0x21 名字 | **否定**（本区立即数 0x21 为 0） | §1.4-1 |
| GRIP 是 0x21 的名字 | **否定**（是另一打印块的状态字） | §1.4-2 |
| 存在其它 eUiSwitchId/eSwitchId 全量名字表可查 0x21 | **否定**（只有 4w/SwR/Raw） | §1.4-3 |
| mode 2 还有别的调用点 | **否定**（BL 范围唯一 0x0207A170） | §1.1 |
| 0x02786418 访问器读 0x1F/0x05/0x21 | **否定**（40 个静态 id 里都没有） | §1.4-5 |
| 0x91 是哪个物理键 / 0x21 的名字 | **仍未定** | §1.2–1.4 |
| DISP=INFO button (G)? | **仍未定**（无新证据） | §2 |

---

## 4. 复现（全部只读，脚本在 `_analysis/m47_*.py`）

解释器：`C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe`；在 `F:\gfx100s-emulator\pentax` 下跑。

| 脚本 | 作用 |
|---|---|
| `m47_dis.py <start> <end> a` | ARM 模式线性反汇编一段（本镜像代码是 ARM 不是 Thumb） |
| `m47_callers.py 0x0209C720 ...` | 4 字节对齐 ARM BL 扫描，找直接调用者 |
| `m47_m92.py` | 11 个 collapse 调用点的 mode 判定（调用前 24 字节） |
| `m47_sweep.py '#0x159'` | 全镜像 ARM skipdata 扫描（约 7 s） |
| `m47_refs.py 0x020BE4F8 ...` | 字面指针（4 字节）扫描 |
| `m47_pcrefs.py 0x0285F86C ...` | PC 相对引用（add/ldr pc）扫描 |
| `m47_strings_region.py`, `m47_ctx.py`, `m47_litrefs.py`, `m47_scan_region21.py`, `m47_consumers.py`, `m47_r1setters.py` | 名字池/串上下文/字面量/CSwitchTestMode 区扫描/访问器 caller 的 id 分类 |

关键复现命令：

```
python _analysis\m47_callers.py 0x0209C720
python _analysis\m47_m92.py
python _analysis\m47_dis.py 0x0207A08C 0x0207A224 a
python _analysis\m47_sweep.py '#0x159'
```

未做/未决：0x0207A08C 的调用来源（跳转表/虚表）；0x159 由谁置 1；0x1F/0x05 的实际消费点（需另一条路径，如直接位测试/状态机 switch）。
