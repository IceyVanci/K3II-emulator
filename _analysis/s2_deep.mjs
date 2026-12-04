// s2_deep.mjs — 区块画像 + 类名表 + 寄存器转储名 + 大小写不敏感关键词
import fs from "node:fs";
const IMG = process.argv[2] || "_research/k3ii_decoded.bin";
const BASE = parseInt(process.argv[3] || "0x02000000", 16);
const b = fs.readFileSync(IMG); const N = b.length;
const HEX = (v) => "0x" + (v >>> 0).toString(16).padStart(8, "0");
const P = (s) => console.log(s);
const pr = (s, e) => { let r = ""; for (let i = Math.max(0, s); i < Math.min(N, e); i++) { const c = b[i]; r += (c >= 0x20 && c < 0x7f) ? String.fromCharCode(c) : "."; } return r; };

// ---- 64KiB 区块画像 ----
const BLK = 0x10000, nb = Math.ceil(N / BLK);
const isMMIO = (v) => (v >= 0x20000000 && v <= 0x3FFFFFFF) || (v >= 0xC0000000 && v <= 0xD0FFFFFF) || (v >= 0xF0000000 && v <= 0xFFFFEFFF);
const looksASCII = (v) => { for (let i = 0; i < 32; i += 8) { const c = (v >>> i) & 0xff; if (c < 0x20 || c > 0x7e) return false; } return true; };
const looksRepeat = (v) => v === 0 || v === 0xFFFFFFFF || ((v & 0xFF) === ((v >>> 8) & 0xFF) && ((v >>> 8) & 0xFF) === ((v >>> 16) & 0xFF) && ((v >>> 16) & 0xFF) === (v >>> 24));
const blocks = [];
let totMM = 0, totZero = 0;
for (let i = 0; i < nb; i++) {
  const s = i * BLK, e = Math.min(N, s + BLK);
  const cnt = new Array(256).fill(0); let zero = 0, printable = 0, mm = 0;
  for (let o = s; o < e; o++) { const c = b[o]; cnt[c]++; if (c === 0) zero++; if (c >= 0x20 && c < 0x7f) printable++; }
  let H = 0; for (const c of cnt) if (c) { const p = c / (e - s); H -= p * Math.log2(p); }
  for (let o = s; o + 4 <= e; o += 4) {
    const v = b.readUInt32LE(o);
    if (v >= BASE && v < BASE + N) continue;
    if (!isMMIO(v)) continue;
    if (looksASCII(v) || looksRepeat(v) || (v & 3)) continue;
    mm++;
  }
  totMM += mm; totZero += zero;
  blocks.push({ i, off: s, H: +H.toFixed(3), zero: +(zero / (e - s)).toFixed(3), pr: +(printable / (e - s)).toFixed(3), mm });
}
P("### A. 区块画像（" + nb + " x 64KiB）");
P("  MMIO 候选命中总计=" + totMM + "  零字节总计=" + totZero + " (" + (100 * totZero / N).toFixed(1) + "%)");
const byMM = [...blocks].sort((x, y) => y.mm - x.mm).slice(0, 18);
P("  -- 命中最密集的 18 个 64KiB 区块（文件偏移 / 虚拟地址 / 命中 / 熵 / 零比 / 可打印比）");
for (const k of byMM) P("   0x" + k.off.toString(16).padStart(6, "0") + " va=" + HEX(BASE + k.off) + "  mm=" + String(k.mm).padStart(5) + "  H=" + k.H.toFixed(2) + "  z=" + k.zero + "  pr=" + k.pr);
let hiH = blocks.filter(k => k.H >= 6.0).length, loH = blocks.filter(k => k.H < 3.0).length, midH = nb - hiH - loH;
P("  熵分布: >=6.0 的块 " + hiH + " (疑压缩/富数据)  <3.0 的块 " + loH + " (疑零填充/稀疏表)  其余 " + midH);
const mmInHi = blocks.filter(k => k.H >= 6.0).reduce((a, k) => a + k.mm, 0);
const mmInLo = blocks.filter(k => k.H < 3.0).reduce((a, k) => a + k.mm, 0);
P("  MMIO 命中分布: 高熵块内 " + mmInHi + " (" + (100 * mmInHi / totMM).toFixed(1) + "%)  低熵块内 " + mmInLo + " (" + (100 * mmInLo / totMM).toFixed(1) + "%)");

P("");
P("### B. 0xba0000 区域抽样（top-1 页 0x32340000 的命中密集区）");
for (const o of [0xba0000, 0xba00a0, 0xba3560]) {
  P("  @0x" + o.toString(16) + ":");
  for (let k = 0; k < 64; k += 16) {
    let h = ""; for (let j = 0; j < 16; j++) h += b[o + k + j].toString(16).padStart(2, "0") + " ";
    P("     " + h + " |" + pr(o + k, o + k + 16) + "|");
  }
}
P("  -- 0xba0000..0xbb0000 的 4 字节对齐字统计（前 8 个最常见）");
{ const m = new Map(); for (let o = 0xba0000; o < 0xbb0000; o += 4) { const v = b.readUInt32LE(o); m.set(v, (m.get(v) || 0) + 1); }
  P("     不同值=" + m.size + " / 16384 字");
  for (const [v, c] of [...m.entries()].sort((x, y) => y[1] - x[1]).slice(0, 8)) P("     " + HEX(v) + " x" + c); }

// ---- 类名表（GCC typeinfo: <len><Name>，N 前缀嵌套）----
P("");
P("### C. 类/类型名（GCC typeinfo 长度前缀校验）");
const names = new Map();
for (let o = 0; o < N; o++) {
  let c = b[o];
  if (c !== 0x4E && (c < 0x31 || c > 0x39)) continue; // 'N' 或 数字
  let p = o, nested = false;
  if (c === 0x4E) { nested = true; p++; c = b[p]; if (c < 0x31 || c > 0x39) continue; }
  let num = "";
  while (p < N && b[p] >= 0x30 && b[p] <= 0x39 && num.length < 2) { num += String.fromCharCode(b[p]); p++; }
  const len = parseInt(num, 10); if (!len || len > 60) continue;
  if (p + len > N) continue;
  let s = ""; let ok = true;
  for (let k = 0; k < len; k++) { const ch = b[p + k]; if (!((ch >= 0x41 && ch <= 0x5A) || (ch >= 0x61 && ch <= 0x7A) || (ch >= 0x30 && ch <= 0x39) || ch === 0x5F)) { ok = false; break; } s += String.fromCharCode(ch); }
  if (!ok || s.length < 5) continue;
  if (!/^[A-Z][A-Za-z0-9_]+$/.test(s)) continue;
  names.set(s, (names.get(s) || 0) + 1);
}
P("  不同名字 " + names.size + " 个");
const CAT = {
  "显示/LCD/面板": /(Lcd|LCD|Lvds|LVDS|Dst|DST|Display|Panel|BackLight|Backlight|Apex|Vg|VG|Dpu|Dpu|Hdmi|HDMI|Video|Vid|Picture|Gui|GUI|Win|Window)/,
  "按键/转盘/开关/触摸": /(Button|Dial|Switch|Key|Touch|Sw|Shutter|Release|Remocon|Remote|Lever)/,
  "存储/eMMC/Flash": /(Flash|Mmc|MMC|Sd|SD|Nand|NAND|File|Fis|Fs)/,
  "DMA": /(Dma|DMA|Xdma|Bdma)/,
  "中断/GIC/异常": /(Interrupt|Intc|Gic|GIC|Exception|Irq)/,
  "定时器/时钟": /(Timer|Clock|Pwm|PLL|Tick|Reload)/,
  "串口/USIO/通信": /(Uart|UART|Usio|USIO|Sio|SIO|Ipcu|IPCU|Exiu|EXIU|Serial|Com|MailBox|Pipe|Message)/,
  "图像处理(MIP)": /(ImageProcess|Blend|Affine|Csc|Lut|Gpc|Spf|FreeRect|CacheFlow|Store|ProFrame|PrePro|ColorProcess|RawCodec|Jpeg|JPEG|Color)/,
  "镜头/机械": /(Lens|Aperture|Mirror|Shutter|Af|AF|Sr|Hall|Gyro|Compass)/,
  "电源/温度": /(Power|Temp|Battery|Ad)/,
};
const catOf = (s) => { for (const [k, re] of Object.entries(CAT)) if (re.test(s)) return k; return "其它"; };
const byCat = new Map();
for (const s of names.keys()) { const k = catOf(s); if (!byCat.has(k)) byCat.set(k, []); byCat.get(k).push(s); }
for (const [k, arr] of [...byCat.entries()].sort((a, c) => c[1].length - a[1].length))
  P("  [" + k + "] " + arr.length + " 个: " + arr.sort().join(" "));

// ---- 调试转储名：BLOCK.REG 形式 ----
P("");
P("### D. 固件自带【寄存器转储名】的顶层块清单（形如 BLOCK.REG 的格式串）");
const text = b.toString("latin1");
const dumpRe = /\[([A-Za-z0-9_]{2,14})\]\s*([A-Za-z0-9_]{2,14})\.([A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*)/g;
const dumps = new Map(); let dm;
while ((dm = dumpRe.exec(text)) !== null) {
  const key = dm[2]; if (!dumps.has(key)) dumps.set(key, new Map());
  dumps.get(key).set(dm[3], (dumps.get(key).get(dm[3]) || 0) + 1);
}
P("  顶层块 " + dumps.size + " 个");
const regTotal = [...dumps.values()].reduce((a, m) => a + m.size, 0);
P("  寄存器名合计 " + regTotal + " 个");
for (const [k, m] of [...dumps.entries()].sort((a, c) => c[1].size - a[1].size))
  P("   " + k.padEnd(14) + " regs=" + String(m.size).padStart(3) + "  " + [...m.keys()].slice(0, 10).join(","));

// ---- 大小写不敏感关键词 ----
P("");
P("### E. 关键词（大小写不敏感 / 独立词边界统计，含样本）");
const KWS = ["lcd","lvds","dst","vglite","vg_lite","openvg","panel","backlight","menu","button","electronicdial","switch","keycode","gui","win","frame","touch","display","dial","key"];
for (const k of KWS) {
  const re = new RegExp(k, "gi"); let m2, n = 0; const offs = [];
  while ((m2 = re.exec(text)) !== null) { n++; if (offs.length < 4000) offs.push(m2.index); if (m2.index === re.lastIndex) re.lastIndex++; }
  const variants = new Map();
  for (const o of offs) { const v = text.substr(o, Math.min(k.length + 6, N - o)).replace(/[^A-Za-z0-9_]/g, ""); const vv = v.slice(0, k.length); }
  // 词形分布：取命中处向后 24 字节的可读前缀
  const forms = new Map();
  for (const o of offs.slice(0, 4000)) {
    let s = ""; for (let i = o; i < Math.min(N, o + 28); i++) { const c = b[i]; if ((c >= 0x41 && c <= 0x5A) || (c >= 0x61 && c <= 0x7A) || (c >= 0x30 && c <= 0x39) || c === 0x5F) s += String.fromCharCode(c); else break; }
    forms.set(s, (forms.get(s) || 0) + 1);
  }
  P("  " + k.padEnd(15) + " hits=" + String(n).padStart(4) + "  词形 top6: " + [...forms.entries()].sort((a, c) => c[1] - a[1]).slice(0, 6).map(([s, c]) => s + "(" + c + ")").join(" "));
  const picks = offs.length <= 2 ? offs : [offs[0], offs[(offs.length / 2) | 0], offs[offs.length - 1]];
  for (const o of picks) P("       @0x" + o.toString(16) + " \"" + pr(o - 30, o + 50) + "\"");
}
