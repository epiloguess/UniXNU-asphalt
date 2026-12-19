#!/usr/bin/env python3
"""Let the UniXNU Linux kernel step build the macOS 27.3 (arm64e) profile.

Two edits to scripts/unixnu/kernel.py of the framework checkout (never the repository), both checked
against the pinned text of UniXNU f383c9fa and applied idempotently.

1. linux_env() hardcodes the Darwin target of "UniXNU's plain arm64 iOS 17 kernel" (the clang wrapper it
   installs, CommandLineTools/usr/bin/clang, says so itself): DARWIN_TRIPLE=arm64-apple-ios17.0 is
   prepended to every compile, UNIXNU_SDK_VERSION='17.0' is what the xcrun shim answers to
   -show-sdk-version, and CROSS_EXTRA_FLAGS lacks -fptrauth-function-pointer-type-discrimination, which
   Apple clang enables for -mkernel and the wrapper's arm64e default includes. With an arm64e / iOS 27
   OS profile every compile record comes out ios17.0 while kernel_target.py expects the profile's
   ios_version and rejects each component object:
       ArmDTPlatform: deployment (2, 1114112), expected (2, 1769472)
   The three values now follow the selected arch and os profiles (arm64e-apple-ios27.0 for macOS 27.3).

2. linux_env() turns off, through CCC_OVERRIDE_OPTIONS, two warnings that upstream clang has and Apple
   clang does not (the archive builders replay XNU's compile records with -Werror). Add a third,
   -Woverriding-option, raised when a replayed record's --target meets the builder's -mios-version-min.

    python3 scripts/patch-unixnu-linux-env.py --unixnu ../UniXNU
"""
import argparse
from pathlib import Path

ANCHOR_1 = ("            'UNIXNU_SDKROOT': str(fakeroot), 'UNIXNU_SDK_VERSION': '17.0',\n"
            "            'UNIXNU_PLATFORM_PATH': str(fakeroot / 'Platforms/iPhoneOS.platform'),\n"
            "            'CROSS_CLANG': str(toolchain / 'llvm/bin/clang'), 'DARWIN_TRIPLE': 'arm64-apple-ios17.0',\n"
            "            'CROSS_EXTRA_FLAGS': '-mllvm -disable-atexit-based-global-dtor-lowering',\n")
INSERT_1 = ("            'UNIXNU_SDKROOT': str(fakeroot), 'UNIXNU_SDK_VERSION': ios_version,\n"
            "            'UNIXNU_PLATFORM_PATH': str(fakeroot / 'Platforms/iPhoneOS.platform'),\n"
            "            'CROSS_CLANG': str(toolchain / 'llvm/bin/clang'),\n"
            "            # asphalt: the Darwin target follows the selected arch/os profiles (see\n"
            "            # scripts/patch-unixnu-linux-env.py); plain arm64 iOS 17 stays as before.\n"
            "            'DARWIN_TRIPLE': f'{arch_name}-apple-ios{ios_version}',\n"
            "            'CROSS_EXTRA_FLAGS': extra_flags,\n")

ANCHOR_2 = "    fakeroot = ctx.tree / '.cache/fakeroot'\n    return {"
INSERT_2 = ("    fakeroot = ctx.tree / '.cache/fakeroot'\n"
            "    arch_name = ctx.board.get('arch', {}).get('name', 'arm64')\n"
            "    ios_version = ctx.board.get('os', {}).get('ios_version', '17.0')\n"
            "    extra_flags = '-mllvm -disable-atexit-based-global-dtor-lowering'\n"
            "    if arch_name == 'arm64e':\n"
            "        extra_flags = '-fptrauth-function-pointer-type-discrimination ' + extra_flags\n"
            "    return {")

ANCHOR_3 = "'CCC_OVERRIDE_OPTIONS': '# +-Wno-missing-designated-field-initializers +-Wno-unused-but-set-global'}"
INSERT_3 = "'CCC_OVERRIDE_OPTIONS': '# +-Wno-missing-designated-field-initializers +-Wno-unused-but-set-global +-Wno-overriding-option'}"

EDITS = ((ANCHOR_1, INSERT_1, 'linux_env() target dict'), (ANCHOR_2, INSERT_2, 'linux_env() return'),
         (ANCHOR_3, INSERT_3, 'linux_env() CCC_OVERRIDE_OPTIONS'))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--unixnu', required=True, type=Path)
    path = parser.parse_args().unixnu / 'scripts/unixnu/kernel.py'
    with open(path, encoding='utf-8', newline='') as stream:
        text = stream.read()
    pending = [(anchor, insert, where) for anchor, insert, where in EDITS if insert not in text]
    if not pending:
        print(f'{path}: already patched')
        return
    for anchor, insert, where in pending:
        # Each edit stands on its own, so an earlier run that carried some of them completes cleanly.
        if text.count(anchor) != 1:
            raise SystemExit(f'{path}: the {where} text differs from the pinned UniXNU; review the patch')
        text = text.replace(anchor, insert)
    with open(path, 'w', encoding='utf-8', newline='') as stream:
        stream.write(text)
    print(f'{path}: Darwin target follows the arch/os profiles; -Woverriding-option off')


if __name__ == '__main__':
    main()
