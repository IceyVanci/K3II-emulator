"""板级描述：地址映射是数据，不是代码。

为什么要把这件事从代码里拆出来（GFX 项目的直接教训）：
  地址一旦写死在构造函数里，每次「发现新区域」都要改执行器，改动会渗进
  已经通过的回归基线。拆成数据文件之后，新增一块区域只是加一行 JSON，
  而且每一行都必须带 evidence 字段——不允许出现「不知道为什么在这里」的条目。

本文件只做三件事：读 JSON、把 0x 前缀字符串转成 int、按 driver 名字装配设备。
"""

import json
import pathlib

from ..devices import clkctrl, codecbus, ddr, dpu, lvds, shadow, usio

_HERE = pathlib.Path(__file__).parent


_STATUS = ("MODELED", "PARTIAL", "SHADOW_ONLY")


def _int(v):
    if isinstance(v, str):
        return int(v, 0)
    return v


def _require_meta(e: dict) -> None:
    """0-B：每个设备都必须写清「建模到什么程度 / 还不知道什么 / 下一步验证什么」。

    为什么是硬校验而不是建议（来自 GFX 的 device.schema.json，见 docs/PENTAX-K3II-GFX借鉴分析）：
      本项目过去把未知全写在散文里，于是每一轮都要重新发现一次。
      一旦这三项成为加载前提，"未知"就会被累积而不是蒸发。
    长度检查不是为了形式，而是防止有人用「未知」两个字凑数（风险 R5）。
    """
    name = e.get("name") or e.get("driver")
    st = e.get("status")
    if st not in _STATUS:
        raise ValueError("设备 %s 的 status 缺失或非法: %r（应为 %s）"
                         % (name, st, "/".join(_STATUS)))
    unk = e.get("unknowns")
    if not isinstance(unk, list) or not unk:
        raise ValueError("设备 %s 缺少非空 unknowns" % name)
    for u in unk:
        if not isinstance(u, str) or len(u) < 8:
            raise ValueError("设备 %s 的 unknowns 条目过短，像占位符: %r" % (name, u))
    nv = e.get("nextValidation")
    if not isinstance(nv, str) or len(nv) < 8:
        raise ValueError("设备 %s 缺少可执行的 nextValidation: %r" % (name, nv))


def load(name: str = "k3ii") -> dict:
    path = _HERE / (name + ".json")
    raw = json.loads(path.read_text(encoding="utf-8"))

    out = {
        "name": raw["name"],
        "note": raw.get("note", ""),
        "image_base": _int(raw["image_base"]),
        "reset_entry": _int(raw["reset_entry"]),
        "boot_mirror": None,
        "ram": [],
        "sram": [],
        "devices": [],
    }
    for key in ("ram", "sram"):
        for e in raw.get(key, []):
            out[key].append({"name": e["name"], "base": _int(e["base"]),
                             "size": _int(e["size"]),
                             "evidence": e.get("evidence", "")})
    bm = raw.get("boot_mirror")
    if bm:
        out["boot_mirror"] = {"name": bm["name"], "base": _int(bm["base"]),
                              "size": _int(bm["size"]),
                              "evidence": bm.get("evidence", "")}
    for e in raw.get("devices", []):
        _require_meta(e)
        out["devices"].append({
            "driver": e["driver"],
            "name": e.get("name", e["driver"]),
            "base": _int(e["base"]),
            "size": _int(e["size"]),
            "status": e["status"],
            "unknowns": list(e["unknowns"]),
            "nextValidation": e["nextValidation"],
            "force": {_int(k): _int(v) for k, v in (e.get("force") or {}).items()},
            "self_clear": {_int(k): _int(v)
                           for k, v in (e.get("self_clear") or {}).items()},
            "const": {_int(k): _int(v) for k, v in (e.get("const") or {}).items()},
            "profiles": {name: {k: {_int(off): _int(val) for off, val in (v or {}).items()}
                                for k, v in body.items()}
                         for name, body in (e.get("profiles") or {}).items()},
            "profile": e.get("profile"),
            # 0-D：谁写过 / 谁读过（由 _analysis/f2_pcsites.py 回填）
            "producerPcs": list(e.get("producerPcs") or []),
            "consumerPcs": list(e.get("consumerPcs") or []),
            "producerPcCount": e.get("producerPcCount", 0),
            "consumerPcCount": e.get("consumerPcCount", 0),
            "evidence": e.get("evidence", ""),
        })
    return out


_SIMPLE = {
    "clk": lambda e: clkctrl.ClockBlock(),
    "clk-handshake": lambda e: clkctrl.ClockHandshake(),
    "ddr": lambda e: ddr.DdrController(),
    "ddr-phy": lambda e: ddr.DdrPhy(),
    "usio": lambda e: usio.Usio(),
    "codecbus": lambda e: codecbus.CodecBus(),
    # DPU（显示控制器）：读写与 shadow 一致，额外记录层数据上传 / 提交。
    # 见 k3ii/devices/dpu.py 与 _analysis/dpu_notes.md。
    "dpu": lambda e: dpu.DpuDevice(e["name"], e["base"], e["size"]),
    # IO_PRO / LVDS 显示接口：真影子读写 + 忙位瞬时完成。见 k3ii/devices/lvds.py。
    "lvds": lambda e: lvds.LvdsUnit(e["name"], e["base"], e["size"]),
    "shadow": lambda e: shadow.ShadowDevice(e["name"], e["base"], e["size"],
                                            e.get("force"), e.get("self_clear"),
                                            e.get("const"), e.get("profiles"),
                                            e.get("profile")),
}


def build_devices(board: dict) -> list:
    out = []
    for e in board["devices"]:
        factory = _SIMPLE.get(e["driver"])
        if factory is None:
            raise ValueError("unknown driver %r" % e["driver"])
        dev = factory(e)
        # 板级描述的 base/size 是唯一事实来源：对不上就直接报错，不静默迁就
        if dev.base != e["base"] and e["driver"] != "shadow":
            raise ValueError("driver %s base 0x%08X != board 0x%08X"
                             % (e["driver"], dev.base, e["base"]))
        if e["driver"] != "shadow" and dev.size != e["size"]:
            raise ValueError("driver %s size 0x%X != board 0x%X"
                             % (e["driver"], dev.size, e["size"]))
        out.append(dev)
    return out
