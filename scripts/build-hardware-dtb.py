#!/usr/bin/env python3
"""Build the boot image's device tree from the board DTS, inside the build tree.

A firmware preflight script: unixnu runs it with the build tree as the working directory and
UNIXNU_DEVICE in the environment, and board.toml [bootimg] dtb names its output. The device tree is
the one the firmware hands to the kernel, so it is compiled once, here, from dts/asphalt.dts with the
soc module's dtsi directory, and never copied from a workstation.

Same design as UniXNU-liuqin scripts/build-pong-hardware-dtb.py (the SM8475 sibling port); the defaults
are asphalt's: the include directory is the sibling soc repository UniXNU-sm8475-common.
"""
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path


def dtc():
    found = shutil.which('dtc')
    if not found:
        raise SystemExit('dtc is missing; install it (apt install device-tree-compiler / brew install dtc)')
    return found


def main():
    device = Path(os.environ.get('UNIXNU_DEVICE', Path(__file__).resolve().parents[1]))
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--source', default='dts/asphalt.dts',
                        help='board DTS, relative to the device repository')
    parser.add_argument('--include', action='append', default=[],
                        help='dtsi include directory, relative to the device repository (repeatable)')
    parser.add_argument('--output', default='build/asphalt/asphalt.dtb',
                        help='output, relative to the build tree')
    args = parser.parse_args()

    source = (device / args.source).resolve()
    if not source.is_file():
        raise SystemExit(f'{source} missing: the board DTS is part of the device repository')
    includes = [Path(item) for item in args.include] or [Path('../UniXNU-sm8475-common/dts')]
    directories = []
    for item in includes:
        directory = item if item.is_absolute() else (device / item).resolve()
        if not directory.is_dir():
            raise SystemExit(f'{directory} missing: the SoC DTSI include directory')
        directories.append(directory)

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    command = [dtc(), '-I', 'dts', '-O', 'dtb', '-o', str(output)]
    for directory in directories:
        command += ['-i', str(directory)]
    subprocess.run([*command, str(source)], check=True)

    data = output.read_bytes()
    if data[:4] != b'\xd0\x0d\xfe\xed':
        raise SystemExit(f'{output} is not a flattened device tree')
    record = {'source': str(source), 'includes': [str(item) for item in directories],
              'output': str(output), 'bytes': len(data)}
    output.with_suffix('.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
