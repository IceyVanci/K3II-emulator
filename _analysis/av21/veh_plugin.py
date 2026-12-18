"""pytest plugin: capture every first-chance AV via VEH, attribute it to test/line/phase.

Usage:
  set PYTHONPATH=F:\\gfx100s-emulator\\pentax\\_analysis\\av21
  python -X faulthandler -m pytest tests/test_X.py -q -p veh_plugin -o addopts= -p no:cacheprovider
Writes JSON detail records to AV21_OUT (default _analysis/av21/veh_pytest_last.json).
"""
import json
import os
import time

import pytest

import veh

_PROBE = None
_RECS = []
_ITEMS = []


def pytest_configure(config):
    global _PROBE
    _PROBE = veh.VehProbe()
    _PROBE.__enter__()
    _RECS.clear()
    _ITEMS.clear()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    before = len(veh.RECORDS)
    yield
    n = len(veh.RECORDS) - before
    if n:
        _ITEMS.append((item.nodeid, n))
        for d in veh.DETAILS[before:]:
            path, base, rva = veh.module_for(d["rip"])
            fa = d["params"][1] if len(d["params"]) > 1 else 0
            pyf = [x for x in d.get("pyframes", []) if not x.startswith("veh.py:")]
            _RECS.append({
                "nodeid": item.nodeid,
                "code": hex(d["code"]),
                "rip": "unicorn.dll+0x%x" % rva if rva is not None else hex(d["rip"]),
                "rip_full": hex(d["rip"]),
                "mod": path,
                "mod_base": hex(base) if base is not None else None,
                "rva": hex(rva) if rva is not None else None,
                "access": {0: "read", 1: "write", 8: "execute"}.get(d["params"][0], "?") if d["params"] else "?",
                "fault": "0x%x" % fa,
                "vq_at_fault": d.get("vq_at_fault", ""),
                "pyframes": pyf[:8],
                "regs": {k: "0x%x" % v for k, v in d["regs"].items()},
            })


def pytest_sessionfinish(session, exitstatus):
    out = os.environ.get("AV21_OUT") or os.path.join(os.path.dirname(__file__), "veh_pytest_last.json")
    data = {
        "when": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "exitstatus": int(exitstatus),
        "av_total": sum(n for _, n in _ITEMS),
        "per_item": _ITEMS,
        "records": _RECS,
    }
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    print("\n[veh_plugin] AV total=%d over %d items; detail -> %s" % (data["av_total"], len(_ITEMS), out))
    groups = {}
    for r in _RECS:
        top = r["pyframes"][1] if len(r["pyframes"]) > 1 else (r["pyframes"][0] if r["pyframes"] else "?")
        key = (r["rip"], r["access"], top)
        groups[key] = groups.get(key, 0) + 1
    for k, v in sorted(groups.items(), key=lambda kv: -kv[1]):
        print("  %4d  %s | %s | %s" % (v, k[0], k[1], k[2]))
    resv = sum(1 for r in _RECS if "state=RESERVE" in r["vq_at_fault"] and "prot=0x0" in r["vq_at_fault"])
    print("  at-fault VQ RESERVE+prot=0x0: %d/%d" % (resv, len(_RECS)))
