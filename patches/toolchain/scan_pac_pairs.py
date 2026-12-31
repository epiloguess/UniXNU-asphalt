#!/usr/bin/env python3
"""Scan a Mach-O kernel or __TEXT_EXEC ELF for pacia-x16/x17 + blraa-xN/x17 discriminator pairs.

Usage: python scan_pac_pairs.py <kernel.macho | text_exec.elf> [--list]

Prints counts of sites where both the pacia discriminator and the blraa modifier are
identifiable and whether they match. Under Apple clang builds a real sign->call pair has
matching discriminators; mismatches mean SimpleMemberFunctionCast (IIG) fell back to the
union-pun path without re-signing (upstream Linux clang lacks
__builtin_load_member_function_pointer).
"""
import struct, sys, collections

PACIA_X16_X17 = 0xdac10230
BLRAA_X8_X17 = 0xd73f0911
BLRAA_X9_X17 = 0xd73f0931

def load_words(path):
    d = open(path, 'rb').read()
    if d[:4] == b'\x7fELF':
        data = d
    elif d[:4] == b'\xcf\xfa\xed\xfe':
        magic, cpu, sub, ft, ncmds, sz, fl, res = struct.unpack_from('<IiiIIIII', d, 0)
        off = 32
        for _ in range(ncmds):
            cmd, cmdsize = struct.unpack_from('<II', d, off)
            if cmd == 0x19:
                name = d[off+8:off+24].split(b'\0')[0].decode('latin1')
                if name == '__TEXT_EXEC':
                    vmaddr, vmsize, fileoff, filesize = struct.unpack_from('<QQQQ', d, off+24)
                    data = d[fileoff:fileoff+filesize]
                    break
            off += cmdsize
        else:
            raise SystemExit('no __TEXT_EXEC in Mach-O')
    else:
        raise SystemExit('unknown file format')
    n = len(data) // 4
    return struct.unpack('<%dI' % n, data[:n*4])

def is_movz17(w): return (w & 0xffe0001f) == 0xd2800011
def movz_imm(w): return (w >> 5) & 0xffff
def is_blraa(w): return w in (BLRAA_X8_X17, BLRAA_X9_X17)

def scan(path, show_list=False):
    w = load_words(path)
    n = len(w)
    both_same = both_diff = 0
    pairs = collections.Counter()
    sites = []
    for i in range(6, n):
        if not is_blraa(w[i]):
            continue
        bimm = None
        for j in range(i-1, max(-1, i-6), -1):
            if is_movz17(w[j]): bimm = movz_imm(w[j]); break
        pimm = None
        for j in range(i-1, max(-1, i-14), -1):
            if w[j] == PACIA_X16_X17:
                for k in range(j-1, max(-1, j-4), -1):
                    if is_movz17(w[k]): pimm = movz_imm(w[k]); break
                break
        if pimm is not None and bimm is not None:
            pairs[(pimm, bimm)] += 1
            if pimm == bimm: both_same += 1
            else: both_diff += 1
            if show_list:
                sites.append((i*4, pimm, bimm))
    print('%s: pacia+blraa pair sites=%d same=%d diff=%d uniq=%d' % (
        path, both_same+both_diff, both_same, both_diff, len(pairs)))
    for k, v in pairs.most_common(12):
        print('  pacia=%04x blraa=%04x x%d%s' % (k[0], k[1], v, '' if k[0] == k[1] else '  MISMATCH'))
    return sites

if __name__ == '__main__':
    for p in sys.argv[1:]:
        if p == '--list': continue
        sites = scan(p, '--list' in sys.argv)
        if '--list' in sys.argv:
            for off, a, b in sites:
                print('  fileoff=%#x pacia=%04x blraa=%04x' % (off, a, b))
