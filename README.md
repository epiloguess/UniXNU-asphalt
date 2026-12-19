# UniXNU-asphalt — Lenovo Legion Y700 Gen 2 (2023, TB320FC, SM8475)

Native macOS 27.3 (26C5035r) on the Y700 2023 ("asphalt", Snapdragon 8+ Gen 1 / Cape) with [UniXNU](https://github.com/UniXNU/UniXNU):
XNU at EL1 with 4 KiB pages under the stock Qualcomm hypervisor, booted RAM-only with `fastboot boot`.

**Status: slice 1, host-verified only.** Device tree compiles; nothing has run on the tablet.
See `porting.toml` for the record (host results and device results are kept apart).

## Layout (UniXNU format 2)

| Path | Content |
|---|---|
| `board.toml` | Board: SoC `sm8475`, OS profile `macos-27.3-26C5035r`, 4 KiB, slice-1 archive and component list, boot image header v4 |
| `configs/asphalt_macos_defconfig` | Kernel configuration (RamBlock root, GOP display, ArmCpu/DT platform; no UFS/GPU) |
| `dts/asphalt.dts` | The hardware the ADT is generated from: one contiguous DRAM window, 44 reserved regions, splash framebuffer |
| `feeds.toml` | The `sm8475` SoC module (local fork of UniXNU-soc-seed with the xnu-12377 series) |
| `patches/xnu/series` | Device patches (none yet) |

## Hardware facts this board file encodes

* 12 GB unit, five ABL DRAM banks; XNU gets `0x900000000 + 0x17ce00000` and the stock ramoops (`0xa7ce00000`) stays reserved.
* CPUs: 4× Cortex-A510 (E) + 3× A710 + 1× X2 (P); MPIDR numbers cores in Affinity1.
* Generic counter 19.2 MHz → `timebase-hz=19200000`.
* Splash framebuffer `0xb8000000 + 0x2b00000` (GOP and kernel console draw here).

## Build

Follow the UniXNU macOS profile: `./unixnu defconfig asphalt_macos_defconfig -D ../UniXNU-asphalt --os macos-27`, then
`fetch`, `ipsw`, `build kernel payload`, `bootimg`. The XNU build of the macOS profile needs Xcode (the community CI
runs on GitHub's `macos-26` runners).

Never commit Apple binaries, firmware, calibration, chip IDs or private logs.
