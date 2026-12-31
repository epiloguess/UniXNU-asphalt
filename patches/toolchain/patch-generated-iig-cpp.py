#!/usr/bin/env python3
"""Quick path: rewrite the already-generated *.iig.cpp files in place.

Replaces the union-pun fallback of SimpleMemberFunctionCast with the kernel's
OSMemberFunctionCast (which re-signs via OSMetaClassBase::_ptmf2ptf on arm64e).

Usage:
    python3 patch-generated-iig-cpp.py <ios-obj/DEVELOPMENT_ARM64_BCM2837/iokit dir>

This is only a shortcut to try a build without rebuilding the iig binary; a
clean build re-runs iig and regenerates the files, so the permanent fix is
fix-iig-toolchain.sh (rebuild iig with iig-port-ptrauth-member-cast.patch).
"""
import sys
from pathlib import Path

OLD = ("#define SimpleMemberFunctionCast(cfnty, self, func) "
       "({ union { typeof(func) memfun; cfnty cfun; } pair; pair.memfun = func; pair.cfun; })")
NEW = "#define SimpleMemberFunctionCast(cfnty, self, func) OSMemberFunctionCast(cfnty, &(self), func)"


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    root = Path(sys.argv[1])
    files = sorted(root.rglob('*.iig.cpp'))
    if not files:
        raise SystemExit(f'no *.iig.cpp under {root}')
    changed = 0
    for path in files:
        text = path.read_text(encoding='utf-8', errors='surrogateescape')
        if NEW in text:
            continue
        if OLD not in text:
            print(f'skip (macro text not found): {path}')
            continue
        # keep the timestamp newer than the .iig input so make does not regenerate it
        path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8', errors='surrogateescape')
        path.read_bytes()
        import os, time
        t = time.time() + 5
        os.utime(path, (t, t))
        changed += 1
    print(f'{changed} of {len(files)} *.iig.cpp rewritten')


if __name__ == '__main__':
    main()
