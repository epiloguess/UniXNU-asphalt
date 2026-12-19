#!/bin/bash
# Build the asphalt (TB320FC / SM8475) macOS 27.3 images on a Linux host with UniXNU's own toolchain
# (scripts/linux/setup-toolchain.py). Pinned framework: f383c9fa. Idempotent; run from anywhere.
#
#   scripts/build-linux.sh kernel     # .config + kernel.macho (XNU + archives + components + XnuPrelink)
#   scripts/build-linux.sh firmware   # the UEFI firmware volume with the framework's DarwinBoot
#   scripts/build-linux.sh package    # the boot image (host tools built with the system gcc)
#   scripts/build-linux.sh all
#
# Layout on the build host: this repo and the framework checkout side by side under $SRC, the Mu-Silicium
# checkout with the asphaltPkg overlay applied at $UEFI (uefi-asphalt-overlay/apply.sh).
set -euo pipefail
SRC=${SRC:-$HOME/y700-macos/src}
UEFI=${UEFI:-$HOME/y700-macos/reference/uefi-liuqin}
PROXY=${PROXY:-http://192.168.122.216:7890}
OUT=$SRC/UniXNU/out/asphalt/macos-27.3-26C5035r/asphalt_macos

cd "$SRC/UniXNU"
export http_proxy=$PROXY https_proxy=$PROXY
SYSTEM_PATH=$PATH
# The kernel step: the framework's Darwin cross toolchain, whose clang wrappers first in PATH prepend the
# target triple. The firmware and package steps build host tools (edk2 BaseTools) and the AARCH64 UEFI with
# the system toolchain, so they keep PATH clear of those wrappers (otherwise "cc"/"ld" resolve to the Mach-O
# tools) and name the GNU host tools explicitly; edk2's header.makefile only sets LD/AR/AS itself when CC is
# make's default, so an exported CC must come with them.
KERNEL_PATH=/opt/unixnu-linux/CommandLineTools/usr/bin:/opt/unixnu-linux/bin:$SYSTEM_PATH
# ... but the kernel step must not inherit a CC: XNU's makefiles take $(CC) from the environment, and the
# Darwin cross compiler is reached through the xcrun/clang wrappers the framework puts first in PATH.
GNU_HOST_TOOLS=(CC=/usr/bin/gcc CXX=/usr/bin/g++ LD=/usr/bin/ld AR=/usr/bin/ar AS=/usr/bin/as)

# Header patches (device patches touching headers) need installhdrs to run again: its stamp only follows
# board_config.h. And the Linux kernel step needs the profile-derived Darwin target (see the script).
rm -f "$OUT"/tree/.cache/fakeroot/.xnu-*-headers 2>/dev/null || true
( cd "$SRC/UniXNU-asphalt" && python3 scripts/patch-unixnu-linux-env.py --unixnu "$SRC/UniXNU" )

stage() {
  case $1 in
    kernel)
      # DEFCONFIG=asphalt_macos_ufs_defconfig ASPHALT_UFS=1 scripts/build-linux.sh kernel  -> slice 2 (UFS)
      export PATH=$KERNEL_PATH
      [ -n "${ASPHALT_UFS:-}" ] && export ASPHALT_UFS
      if [ -n "${DEFCONFIG:-}" ]; then
        # A non-default defconfig: select it by name (the work tree is out/<device>/<os>/<name>; without
        # --os the build takes the defconfig the state recorded last).
        python3 ./unixnu defconfig "$DEFCONFIG" -D "$SRC/UniXNU-asphalt" --os macos-27
        python3 ./unixnu build kernel -j "${JOBS:-64}"
      else
        [ -f "$OUT/.config" ] || python3 ./unixnu defconfig asphalt_macos_defconfig -D "$SRC/UniXNU-asphalt" --os macos-27
        python3 ./unixnu build kernel -j "${JOBS:-64}" --os macos-27
      fi ;;
    firmware)
      export PATH=$SYSTEM_PATH "${GNU_HOST_TOOLS[@]}"
      python3 ./unixnu build firmware --os macos-27 -D "$SRC/UniXNU-asphalt" --uefi "$UEFI" ;;
    package)
      export PATH=$SYSTEM_PATH "${GNU_HOST_TOOLS[@]}"
      python3 ./unixnu package --os macos-27 -D "$SRC/UniXNU-asphalt" ;;
  esac
}
[ $# -gt 0 ] || set -- kernel
for s in "$@"; do
  if [ "$s" = all ]; then stage kernel; stage firmware; stage package; else stage "$s"; fi
done
