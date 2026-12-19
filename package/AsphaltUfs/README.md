# AsphaltUfs

Qualcomm UFS host transport for the asphalt (SM8475) macOS 27.3 line: tb322fc-unixnu-macos'
`package/Tb322fcUfs` (the sheng SM8550 "ShengUfs" driver as adapted for SM8750P), with the SM8475
differences made explicit under `NATIVE_UFS_SM8475`:

- the UFS clock/GDSC block sits in GCC page `0x87000` (SM8550/SM8750: `0x77000`) - register offsets from
  Linux `drivers/clk/qcom/gcc-sm8450.c`, the layout `qcom,sm8475-gcc` uses; the driver's page base is now
  `GCC_UFS_PAGE` instead of a literal;
- no `ufs_mem_phy_gdsc` (SM8550+); the SM8475 path does not map it;
- apps SMMU: ARM MMU-500 at `0x15000000`, 1 MiB, as on SM8750P (`kUfsSmmuMapBytes = 0x100000`);
- Auto-Hibern8 power policy stays SM8750P-only.

The design is inherited DMA (`ELDEN_INHERITED_UFS_DMA=1`): the stock bootloader brings UFS up, the
firmware keeps it, the kernel takes the live controller over. Runtime gate: `native-source-storage=1
native-ufs-root=1`. Not yet validated on hardware.

## Bring-up probe

`native-source-storage=1 native-ufs-probe=13` runs `native_ufs_inspect_pre_policy()` from the
SourceStorage start, before the root-policy handoff: it reads the GCC UFS clock/GDSC page, and if the
controller is powered and clocked the UFSHCI registers (CAP, VER, IS, HCS, HCE, UTRLBA, MEMCFG, RSR, AHIT),
then panics so the values stay on the verbose text console. No hardware is written. This is how the SM8475
GCC page constants (`0x87000`, from `gcc-sm8450.c`) get checked on the device before any root policy exists.
