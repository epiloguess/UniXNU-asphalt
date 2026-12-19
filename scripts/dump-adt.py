#!/usr/bin/env python3
# Dump the ADT the framework generates for the kernel (scripts/unixnu/devicetree.py node()): little-endian,
# node = <nProps nChildren>, each property <32s name><I len><data padded to 4>, then children. Extract the file with
#   mcopy -i payload.img "::/EFI/UniXNU/Payloads/kernel.macho.adt" out.adt

import struct, sys
d = open(sys.argv[1], 'rb').read()
def u32(b, o): return struct.unpack_from('<I', b, o)[0]
def parse(o, depth, out):
    np, nc = u32(d, o), u32(d, o + 4); o += 8
    props = []
    for _ in range(np):
        name = d[o:o+32].split(b'\0')[0].decode(); o += 32
        ln = u32(d, o); o += 4; val = d[o:o+ln]; o += ln + (-ln % 4)
        props.append((name, val))
    out.append((depth, props))
    for _ in range(nc):
        o = parse(o, depth + 1, out)
    return o
out = []; end = parse(0, 0, out)
assert end == len(d), (end, len(d))
def fmt(v):
    if len(v) in (1,2,4,8) and len(v) % 4 == 0 or len(v) == 1:
        try: return ' '.join(f'{x:#x}' for x in struct.unpack('<' + {1:'B',2:'H',4:'I',8:'Q'}[len(v)], v))
        except Exception: pass
    if len(v) % 4 == 0 and len(v) <= 64:
        try: return ' '.join(f'{x:#x}' for x in struct.unpack(f'<{len(v)//4}I', v))
        except Exception: pass
    s = v.rstrip(b'\0')
    return repr(s[:40]) if all(32 <= c < 127 or c == 0 for c in v[:40]) else v[:24].hex() + ('…' if len(v) > 24 else '')
for depth, props in out:
    for name, val in props:
        print('  ' * depth + f'{name} = {fmt(val)}')
    if depth == 0 or True: pass
print(f'\n[nodes: {len(out)}, bytes: {len(d)}]')
