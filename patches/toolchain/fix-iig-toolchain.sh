#!/usr/bin/env bash
# Rebuild the portable iig (Nyktis/iig-port @ ea6d147) with the
# SimpleMemberFunctionCast fallback fixed for arm64e function-pointer type
# discrimination, and install it over UniXNU's toolchain iig.
#
# Run inside WSL (Ubuntu-24.04) as root, e.g.:
#   bash /root/y700-macos/v34/fix-iig-toolchain.sh
# (copy this file + iig-port-ptrauth-member-cast.patch to the same directory first)
#
# Why: upstream clang has no __builtin_load_member_function_pointer, so the
# generated `#else` branch used a union pun that does not re-sign the member
# function pointer. `OSMemberFunctionCast` (libkern/c++/OSMetaClass.h) is the
# kernel's own fallback: OSMetaClassBase::_ptmf2ptf() authenticates the PMF with
# its type discriminator and re-signs it as the target function-pointer type.
set -euo pipefail

PREFIX=${UNIXNU_TOOLCHAIN:-/opt/unixnu-linux}
UNIXNU_DIR=${UNIXNU_DIR:-/root/y700-macos/src/UniXNU}
PATCH_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
OUR_PATCH="$PATCH_DIR/iig-port-ptrauth-member-cast.patch"
DARWIN_PATCH="$UNIXNU_DIR/scripts/linux/iig-port-darwin-target.patch"

[ -f "$OUR_PATCH" ] || { echo "missing $OUR_PATCH" >&2; exit 1; }
[ -f "$DARWIN_PATCH" ] || { echo "missing $DARWIN_PATCH" >&2; exit 1; }

LLVM_CONFIG=${LLVM_CONFIG:-$(command -v llvm-config || true)}
[ -n "$LLVM_CONFIG" ] || { echo "llvm-config not found (install llvm-21-dev or set LLVM_CONFIG)" >&2; exit 1; }
BINDIR=$("$LLVM_CONFIG" --bindir)
LIBDIR=$("$LLVM_CONFIG" --libdir)
CXX="$BINDIR/clang++"
RESDIR=$("$CXX" -print-resource-dir)
[ -f "$RESDIR/include/stdint.h" ] || { echo "clang resource headers missing: $RESDIR" >&2; exit 1; }

WORK=$(mktemp -d /var/tmp/iig-fix.XXXXXX)
trap 'rm -rf "$WORK"' EXIT

git clone --quiet https://github.com/Nyktis/iig-port "$WORK/iig-port"
git -C "$WORK/iig-port" checkout --quiet ea6d147d668ca15d490da638012243fcd705f30d
patch -d "$WORK/iig-port" -p1 --batch --forward -i "$DARWIN_PATCH"
patch -d "$WORK/iig-port" -p1 --batch --forward -i "$OUR_PATCH"

# Same invocation as scripts/linux/setup-toolchain.py: iig()
# shellcheck disable=SC2046
"$CXX" $("$LLVM_CONFIG" --cxxflags --ldflags) -std=c++17 \
    -DUNIXNU_CLANG_RESOURCE_DIR="\"$RESDIR\"" \
    "$WORK/iig-port/iig.cpp" \
    -Wl,-rpath,"$LIBDIR" -lclang -ldl \
    -o "$WORK/iig.new"

DST="$PREFIX/XcodeDefault.xctoolchain/usr/bin/iig"
[ -x "$DST" ] || { echo "missing $DST" >&2; exit 1; }
BAK="$DST.orig-$(date +%Y%m%d%H%M%S)"
cp -a "$DST" "$BAK"
install -m 0755 "$WORK/iig.new" "$DST"

echo "old iig backed up to $BAK"
echo "installed $DST ($(stat -c %s "$DST") bytes)"
echo "next: rebuild kernel; iig must regenerate the 37 *.iig.cpp files"
echo "      (touch the .iig inputs or remove the old *.iig.cpp under tree/build/xnu/ios-obj/*/iokit/)"
