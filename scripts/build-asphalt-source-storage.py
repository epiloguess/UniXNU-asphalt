#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause-Patent
"""Build ASPHALT SM8750P source-storage archive (libAsphaltSourceStorage.a).

Links deferred IOBlockStorageDevice + SM8750P NativeUfs (with runtime/build-time
partition selection) + NativeRamBlock + VerifiedRoot + BootWatchdogPolicy.
"""
from __future__ import annotations

import hashlib
import json
import os
import struct
import subprocess
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from asphalt_archive_util import (
    build_compile_cmd,
    defer_constructor,
    load_compile_record,
    load_helper,
    pack_archive_and_invalidate,
    resolve_context,
)

STORAGE_PIN = "7edb88fbae296fb7c8ce2f64e115e116e566d51c"


def prepare_root_anchor(device: Path, tree: Path, framework: Path, output: Path) -> Path:
    """Resolve owner RSA-3072 VROOTKEY anchor from policy dir or Stage-1 CI placeholder."""
    policy_dir = Path(os.environ.get("ASPHALT_POLICY_DIR", str(device / "scripts/policies/26C5035r")))
    key_file = policy_dir / "OS/trusted-key.bin"
    anchor = output / "RootAnchor.c"
    if key_file.is_file():
        key = key_file.read_bytes()
        if len(key) != 395 or key[:8] != b"VROOTKEY":
            raise SystemExit(f"Invalid VROOTKEY at {key_file}")
        manifests = []
        for name in ("OS", "SystemOS", "App"):
            hdr = policy_dir / name / "manifest.header.bin"
            if hdr.is_file():
                manifests.append(hdr.read_bytes())
        if manifests:
            cursor = 32 + 16 * len(manifests)
            table = bytearray()
            for data in manifests:
                table += struct.pack("<QQ", cursor, len(data))
                cursor += len(data)
            bundle = struct.pack("<8sQQQ", b"VROOTB01", 1, len(manifests), cursor) + table + b"".join(manifests)
            (output / "root-policies.bin").write_bytes(bundle)
        anchor.write_text(
            "#include <stdint.h>\nconst uint8_t verified_root_key[395] = {"
            + ",".join(str(b) for b in key)
            + "};\n"
        )
        print(f"root-anchor: loaded verified RSA-3072 VROOTKEY from {key_file}")
        return anchor

    if os.environ.get("ASPHALT_REQUIRE_VERIFIED_POLICY") == "1":
        raise SystemExit(f"Release build requires verified root policy at {policy_dir}")

    # Stage-1 native/prelink CI build (no IPSW root policies generated yet):
    # emit an inert zeroed key so SourceStorage compiles and links cleanly,
    # while runtime verification fails closed until real policies are supplied.
    placeholder = b"VROOTKEY" + bytes(395 - 8)
    anchor.write_text(
        "#include <stdint.h>\nconst uint8_t verified_root_key[395] = {"
        + ",".join(str(b) for b in placeholder)
        + "};\n"
    )
    print("root-anchor: Stage-1 compile-only inert VROOTKEY (fails closed at runtime)")
    return anchor


def main() -> None:
    device, tree, framework, _ = resolve_context()
    headers = load_helper("prepare_storage_headers", framework / "scripts/prepare-storage-headers.py")
    target = load_helper("kernel_target", framework / "scripts/kernel_target.py")

    output = tree / "build/asphalt-source-storage"
    output.mkdir(parents=True, exist_ok=True)

    storage = tree / "refer/IOStorageFamily"
    headers.prepare(storage, STORAGE_PIN, output / "headers")
    anchor = prepare_root_anchor(device, tree, framework, output)

    verified_root = framework / "kits/VerifiedRoot"
    virtio_block = framework / "drivers/VirtioMmioBlock"  # headers only (NATIVE_VERIFIED_BLOCK multi-policy ABI)
    ram_block = framework / "drivers/RamBlock"
    for d in (verified_root / "include", virtio_block, ram_block):
        if not d.is_dir():
            raise SystemExit(f"Initialize framework submodule before build: {d}")

    original = (storage / "IOBlockStorageDevice.cpp").read_text()
    macro = "OSDefineMetaClassAndAbstractStructors(IOBlockStorageDevice,IOService)"
    if original.count(macro) != 1:
        raise SystemExit("IOBlockStorageDevice.cpp macro changed")
    base_cpp = output / "IOBlockStorageDevice.cpp"
    base_cpp.write_text(
        original.replace(
            macro,
            """
extern "C" const OSMetaClass *native_source_storage_parent(void);
OSDefineMetaClassWithInit(IOBlockStorageDevice, IOService, )
IOBlockStorageDevice::MetaClass::MetaClass()
    : OSMetaClass("UniXNUBlockStorageDevice", native_source_storage_parent(), sizeof(IOBlockStorageDevice)) {}
OSDefineAbstractStructors(IOBlockStorageDevice, IOService)
OSDefineOperatorMethods(IOBlockStorageDevice)
""",
        )
    )

    recipes = {
        "cpp": load_compile_record(tree, "iokit/DEVELOPMENT/IOPlatformExpert.cpo.json"),
        "c": load_compile_record(tree, "osfmk/DEVELOPMENT/startup.o.json"),
        "bsd": load_compile_record(tree, "bsd/DEVELOPMENT/kern_exec.o.json"),
    }

    osx = output / "macos-target.h"
    osx.write_text("#include <TargetConditionals.h>\n#undef TARGET_OS_OSX\n#define TARGET_OS_OSX 1\n")

    ss_dir = device / "package/AsphaltSourceStorage"
    # ASPHALT_UFS=1: the SM8475 UFS transport (package/AsphaltUfs, tb322fc's ShengUfs with the SM8475 GCC
    # page and no ufs_mem_phy_gdsc), inherited DMA from the firmware. Runtime gate native-ufs-root=1.
    ufs_dir = device / "package/AsphaltUfs"
    # ASPHALT_UFS=1 selects it; otherwise follow the kernel configuration (the defconfig's
    # XNU_EXTRA_CFLAGS carries -DXNU_ASPHALT_UFS=1 for the UFS slice), so "unixnu release" needs no extra env.
    with_ufs = os.environ.get("ASPHALT_UFS", "0") == "1"
    if not with_ufs:
        config = tree.parent / ".config"
        with_ufs = config.is_file() and "-DXNU_ASPHALT_UFS=1" in config.read_text()
    root_part = os.environ.get("ASPHALT_ROOT_PARTITION", "unixnu")

    includes = [
        output,
        output / "headers/include",
        ss_dir,
        *([ufs_dir] if with_ufs else []),
        verified_root / "include",
        virtio_block,
        tree / ".cache/xnu-work/osfmk",
    ]
    flags = [
        *(["-DNATIVE_UFS_SM8475=1", "-DELDEN_INHERITED_UFS_DMA=1", "-DNATIVE_UFS_SOURCE_API=1",
           f'-DXNU_ASPHALT_ROOT_PARTITION="{root_part}"'] if with_ufs else []),
        f'-DASPHALT_ROOT_PARTITION="{root_part}"',
        f'-DXNU_ASPHALT_UFS_ROOT_PARTITION="{root_part}"',
                "-DNATIVE_VERIFIED_BLOCK=1",
        "-DNATIVE_VERIFIED_BLOCK_MULTI_POLICY=1",
        "-DNATIVE_VERIFIED_POLICY_HANDOFF=1",
        "-include",
        str(osx),
    ]

    sources = [
        base_cpp,
        *([ufs_dir / "NativeUfs.cpp"] if with_ufs else []),
        ram_block / "NativeRamBlock.cpp",
        ss_dir / "SourceStorage.cpp",
        ss_dir / "SourceRootPolicies.cpp",
        ss_dir / "SourceRootBinding.cpp",
        ss_dir / "BootWatchdogPolicy.c",
        *([] if with_ufs else [ss_dir / "AsphaltStoreStubs.c"]),
        ss_dir / "AsphaltAesStatus.c",
        verified_root / "src/verified_root.c",
        verified_root / "adapters/xnu_crypto.c",
        anchor,
    ]
    deferred_set = {base_cpp, ram_block / "NativeRamBlock.cpp", *([ufs_dir / "NativeUfs.cpp"] if with_ufs else [])}
    if with_ufs:
        flags.append("-DXNU_ASPHALT_UFS=1")
    objects: list[Path] = []

    for path in sources:
        kind = "bsd" if path.name == "BootWatchdogPolicy.c" else ("c" if path.suffix == ".c" else "cpp")
        rec = recipes[kind]
        obj = output / (path.stem + ".o")
        extra = list(flags)
        cmd = build_compile_cmd(rec, path, obj, includes, extra, c_only=(path.suffix == ".c"))
        if path.name == "NativeUfs.cpp":
            extra.append("-Oz")
        if path.name == "BootWatchdogPolicy.c":
            filtered: list[str] = []
            skip = False
            for idx, tok in enumerate(cmd):
                if skip:
                    skip = False
                    continue
                if tok == "-include" and idx + 1 < len(cmd) and cmd[idx + 1].endswith("owner-data-volume.h"):
                    skip = True
                    continue
                filtered.append(tok)
            cmd = filtered
        if path == base_cpp:
            cmd.append("-Wno-error")
        (output / f"{path.stem}.command.json").write_text(json.dumps(cmd, indent=2) + "\n")
        res = subprocess.run(cmd, cwd=rec["directory"], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (output / f"{path.stem}.log").write_text(res.stdout)
        if res.returncode:
            raise SystemExit(f"{path.name} compile failed:\n{res.stdout[-6000:]}")
        target.check_object(obj.read_bytes(), path.name)
        if path in deferred_set:
            late = obj.with_suffix(".late.o")
            defer_constructor(obj, late, "__GLOBAL__sub_I_" + path.name)
            target.check_object(late.read_bytes(), path.name + " deferred")
            obj = late
        objects.append(obj)

    pack_archive_and_invalidate(tree, output / "libAsphaltSourceStorage.a", objects, "source-storage")


if __name__ == "__main__":
    main()
