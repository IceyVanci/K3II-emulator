# -*- coding: utf-8 -*-
# make_baseline: regenerate _analysis/baseline.json from the P-cold profile.
# The authoritative pin lives in tests/test_run_profiles.py; this file is the
# human/tool-readable copy of the same numbers.
import sys, os, json, importlib.util
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('k3ii_run_profiles', os.path.join(here, 'profiles.py'))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
r = mod.run('P-cold')
keys = ('stop_reason', 'instructions', 'ticks', 'console_chars', 'console',
        'device_writes', 'tcb_states', 'devices', 'unmapped')
out = {}
for k in keys:
    if k in r:
        out[k] = r[k]
out['_source'] = 'python _analysis/make_baseline.py'
out['_pinned_by'] = 'tests/test_run_profiles.py::test_p_cold_reproduces_the_frozen_baseline'
path = os.path.join(here, 'baseline.json')
with open(path, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=2, sort_keys=True)
    f.write('\n')
print('wrote %s' % path)
for k in sorted(out):
    print('   %-14s %s' % (k, out[k]))
