# -*- coding: utf-8 -*-
'''Pure-Python MINIDUMP reader -- no cdb / WinDbg / DbgHelp required.

Scope (deliberately small, but enough to name a suspect):
  * MINIDUMP_HEADER + stream directory
  * SystemInfoStream (7)  architecture + OS version
  * ThreadListStream (3)  thread ids, TEBs, stack ranges, context RVAs
  * ModuleListStream (4)  base/size/name -> fault address mapped to a module
  * ExceptionStream  (6)  code, flags, fault address, ExceptionInformation
  * --stack: heuristic return-address scan of the faulting thread raw stack
             (MiniDumpNormal does include stacks; this is NOT a real unwind)

Struct layouts follow DbgHelp.h:
  MINIDUMP_HEADER 32, MINIDUMP_DIRECTORY 12, MINIDUMP_MODULE 108,
  MINIDUMP_EXCEPTION_STREAM 168, MINIDUMP_THREAD 48.

Usage:
  python minidump_parse.py <file.dmp> [--stack] [--json out.json]
'''
import argparse
import json
import struct
import sys

HEADER = struct.Struct('<IIIIIIQ')
DIRECTORY = struct.Struct('<III')
MODULE = struct.Struct('<QIIII52xIIIIQQ')
EXC_STREAM = struct.Struct('<IIIIQQII15Q')
THREAD = struct.Struct('<IIIIQQIIII')

STREAM_NAMES = {
    3: 'ThreadListStream', 4: 'ModuleListStream', 5: 'MemoryListStream',
    6: 'ExceptionStream', 7: 'SystemInfoStream', 9: 'Memory64ListStream',
    12: 'HandleDataStream', 14: 'UnloadedModuleListStream',
    15: 'MiscInfoStream', 16: 'MemoryInfoListStream', 17: 'ThreadInfoListStream',
}

EXCEPTION_NAMES = {
    0xC0000005: 'EXCEPTION_ACCESS_VIOLATION',
    0xC0000008: 'EXCEPTION_INVALID_HANDLE',
    0xC000001D: 'EXCEPTION_ILLEGAL_INSTRUCTION',
    0xC0000094: 'EXCEPTION_INT_DIVIDE_BY_ZERO',
    0xC00000FD: 'EXCEPTION_STACK_OVERFLOW',
    0xC0000374: 'EXCEPTION_HEAP_CORRUPTION',
    0xC0000409: 'STATUS_STACK_BUFFER_OVERRUN',
    0xC000041D: 'STATUS_FATAL_USER_CALLBACK_EXCEPTION',
    0xC00003FA: 'STATUS_ABORTED',
    0x80000003: 'EXCEPTION_BREAKPOINT',
    0xC06D007E: 'STATUS_DLL_NOT_FOUND',
    0xC06D007F: 'STATUS_PROCEDURE_NOT_FOUND',
    0xE06D7363: 'C++ EH exception',
    0xC0000135: 'STATUS_DLL_NOT_FOUND (loader)',
    0xC0000139: 'STATUS_ENTRYPOINT_NOT_FOUND',
}


def reads(blob, off, fmt):
    try:
        return fmt.unpack_from(blob, off)
    except struct.error:
        return None


def utf16_at(blob, rva):
    if not rva or rva + 4 > len(blob):
        return None
    (nbytes,) = struct.unpack_from('<I', blob, rva)
    if nbytes > 0x2000 or rva + 4 + nbytes > len(blob):
        return None
    return blob[rva + 4: rva + 4 + nbytes].decode('utf-16-le', 'replace')


def module_of(modules, addr):
    for m in modules:
        if m['base'] <= addr < m['base'] + m['size']:
            return m, addr - m['base']
    return None, None


def nearest_module(modules, addr):
    best = None
    for m in modules:
        d = min(abs(addr - m['base']), abs(addr - (m['base'] + m['size'])))
        if best is None or d < best[1]:
            best = (m, d)
        return best
    return best


def parse(path, with_stack=False):
    with open(path, 'rb') as f:
        blob = f.read()
    out = {'file': path, 'bytes': len(blob)}
    if len(blob) < 32:
        raise SystemExit('not a minidump: too short')
    sig, ver, nstreams, dir_rva, checksum, tds, flags = HEADER.unpack_from(blob, 0)
    if sig != 0x504D444D:
        raise SystemExit('bad signature 0x%08X (expected MDMP)' % sig)
    out['version'] = ver & 0xFFFF
    out['number_of_streams'] = nstreams
    out['timestamp'] = tds
    out['flags'] = flags
    streams = []
    for i in range(nstreams):
        d = reads(blob, dir_rva + i * DIRECTORY.size, DIRECTORY)
        if d is None:
            break
        stype, dsize, srva = d
        streams.append({'type': stype, 'size': dsize, 'rva': srva,
                        'name': STREAM_NAMES.get(stype, 'stream_%d' % stype)})
    out['streams'] = streams
    bytype = {s['type']: s for s in streams}
    si = bytype.get(7)
    if si:
        proc_arch, = struct.unpack_from('<H', blob, si['rva'])
        out['architecture'] = {0: 'x86', 9: 'x64', 5: 'ARM', 12: 'ARM64'}.get(proc_arch, str(proc_arch))
        if si['rva'] + 44 <= len(blob):
            _a, major, minor, build = struct.unpack_from('<IIII', blob, si['rva'] + 28)
            out['os_version'] = '%d.%d.%d' % (major, minor, build)
    modules = []
    ml = bytype.get(4)
    if ml is None:
        out['module_list_note'] = 'no ModuleListStream in this dump'
    else:
        nmod, = struct.unpack_from('<I', blob, ml['rva'])
        if nmod > 20000:
            out['module_list_note'] = 'absurd module count %d, ignored' % nmod
            nmod = 0
        for i in range(nmod):
            rec = reads(blob, ml['rva'] + 4 + i * MODULE.size, MODULE)
            if rec is None:
                break
            name = utf16_at(blob, rec[4]) or '(unreadable)'
            modules.append({'base': rec[0], 'size': rec[1], 'timestamp': rec[3],
                            'name': name.split(chr(92))[-1], 'path': name})
    out['modules'] = modules
    threads = []
    tl = bytype.get(3)
    if tl:
        nthr, = struct.unpack_from('<I', blob, tl['rva'])
        for i in range(min(nthr, 4096)):
            rec = reads(blob, tl['rva'] + 4 + i * THREAD.size, THREAD)
            if rec is None:
                break
            threads.append({'tid': rec[0], 'teb': rec[4], 'stack_start': rec[5],
                            'stack_size': rec[6], 'stack_rva': rec[7],
                            'ctx_size': rec[8], 'ctx_rva': rec[9]})
        out['thread_count'] = nthr
        out['threads'] = threads
    ex = bytype.get(6)
    if ex is None:
        out['exception'] = None
        out['note'] = 'no ExceptionStream: dump not written for a fault (module list is still valid)'
        return out
    rec = reads(blob, ex['rva'], EXC_STREAM)
    tid, _al, code, eflags, _erec, eaddr, nparams = rec[0], rec[1], rec[2], rec[3], rec[4], rec[5], rec[6]
    info = list(rec[8:8 + min(nparams, 15)])
    mod, mo = module_of(modules, eaddr)
    e = {'thread_id': tid, 'code': code, 'code_hex': '0x%08X' % code,
         'code_name': EXCEPTION_NAMES.get(code & 0xFFFFFFFF, 'unknown'),
         'flags': '0x%08X' % eflags, 'address': eaddr,
         'address_hex': '0x%016X' % eaddr, 'num_params': nparams,
         'information': ['0x%X' % v for v in info]}
    if (code & 0xFFFFFFFF) == 0xC0000005 and len(info) >= 2:
        kind = {0: 'read', 1: 'write', 8: 'execute'}.get(info[0], 'access#%d' % info[0])
        tmod, toff = module_of(modules, info[1])
        e['access'] = {'kind': kind, 'target': info[1], 'target_hex': '0x%016X' % info[1],
                       'target_module': (tmod['name'] if tmod else None),
                       'target_offset': (('+0x%X' % toff) if tmod else None)}
        if tmod is None:
            near = nearest_module(modules, info[1])
            if near:
                e['access']['nearest'] = '%s %+d bytes from end' % (near[0]['name'], info[1] - (near[0]['base'] + near[0]['size']))
    if mod:
        e['module'] = mod['name']
        e['module_offset'] = '+0x%X' % mo
    else:
        near = nearest_module(modules, eaddr)
        e['module'] = None
        if near:
            e['nearest'] = '%s %+d bytes from end' % (near[0]['name'], eaddr - (near[0]['base'] + near[0]['size']))
    out['exception'] = e
    if with_stack:
        th = None
        for t in threads:
            if t['tid'] == tid:
                th = t
                break
        frames = []
        if th and th['stack_size'] and th['stack_rva']:
            raw = blob[th['stack_rva']: th['stack_rva'] + th['stack_size']]
            seen = set()
            for off in range(0, len(raw) - 7, 8):
                v, = struct.unpack_from('<Q', raw, off)
                m, o = module_of(modules, v)
                if m is None:
                    continue
                key = (m['name'], o)
                if key in seen:
                    continue
                seen.add(key)
                frames.append({'stack_off': off, 'value': v, 'module': m['name'],
                               'offset': '+0x%X' % o})
        out['stack_candidates'] = frames[:80]
        out['stack_note'] = 'heuristic scan of every 8-byte stack word landing in a module; not a real unwind'
    return out


def render(d):
    L = []
    L.append('FILE        %s  (%d bytes)' % (d['file'], d['bytes']))
    if 'architecture' in d:
        L.append('ARCH        %s  OS %s' % (d['architecture'], d.get('os_version', '?')))
    L.append('STREAMS     %d: %s' % (d['number_of_streams'],
                                      ', '.join('%s(%d)' % (s['name'], s['size']) for s in d['streams'][:12])))
    mods = d.get('modules', [])
    L.append('MODULES     %d' % len(mods))
    for m in sorted(mods, key=lambda x: x['base']):
        L.append('    %016X +%08X  %s' % (m['base'], m['size'], m['name']))
    e = d.get('exception')
    if e is None:
        L.append('EXCEPTION   %s' % d.get('note', 'none'))
        return chr(10).join(L)
    L.append('')
    L.append('EXCEPTION   %s  %s' % (e['code_hex'], e['code_name']))
    L.append('  thread    tid=%d  flags=%s' % (e['thread_id'], e['flags']))
    L.append('  fault PC  %s  module=%s %s' % (
        e['address_hex'], e.get('module') or ('(none) ' + e.get('nearest', '')),
        e.get('module_offset', '')))
    if 'access' in e:
        a = e['access']
        L.append('  access    %s at %s  module=%s %s' % (
            a['kind'], a['target_hex'], a.get('target_module') or '(none)',
            a.get('target_offset') or (a.get('nearest') or '')))
    if e.get('information'):
        L.append('  info      %s' % ' '.join(e['information'][:6]))
    for c in d.get('stack_candidates', [])[:40]:
        L.append('  maybe-ret %-24s %s' % (c['module'], c['offset']))
    if d.get('stack_note'):
        L.append('  note      %s' % d['stack_note'])
    return chr(10).join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dump')
    ap.add_argument('--stack', action='store_true')
    ap.add_argument('--json', default=None)
    a = ap.parse_args()
    d = parse(a.dump, with_stack=a.stack)
    print(render(d))
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump(d, f, indent=1)
        print('json -> %s' % a.json)
    return 0


if __name__ == '__main__':
    sys.exit(main())