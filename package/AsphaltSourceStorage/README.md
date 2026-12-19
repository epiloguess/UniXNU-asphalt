# AsphaltSourceStorage

The device's source-storage archive for the UniXNU macOS 27.3 line (slice 1: the storage stack wired,
failing closed until real root policies exist; no UFS driver yet).

Taken from tb322fc-unixnu-macos `package/Tb322fcSourceStorage/` (the Y700 Gen 4 port, itself adapted from
UniXNU-sheng's `package/SourceStorage.cpp`): `SourceRootPolicies.cpp`, `SourceRootBinding.cpp`,
`BootWatchdogPolicy.c`, `RootPolicyBundle.h` verbatim under the `asphalt` namespace, and `SourceStorage.cpp`
with the UFS steps compiled out unless `XNU_ASPHALT_UFS=1` (`NativeUfs` is an SM8750P driver tb322fc owns).

Built by `scripts/build-asphalt-source-storage.py` from the framework's `IOBlockStorageDevice.cpp`
(refer/IOStorageFamily), `kits/VerifiedRoot` and `drivers/RamBlock`; `RootAnchor.c` is the Stage-1 inert
key until policies exist (as tb322fc's CI build does).
