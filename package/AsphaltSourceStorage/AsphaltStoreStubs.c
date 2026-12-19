/* SPDX-License-Identifier: BSD-2-Clause-Patent */
/*
 * The persistent store as seen without a UFS driver (slice 1). The framework's NativeRamBlock (Data
 * persistence, data-persist=2), kits/VerifiedRoot and this package's SourceRootBinding reach the device's
 * store through weak imports; a static kernel link still needs them. Every entry reports "no store /
 * not authenticated", so the paths stay off and nothing is trusted. Not linked when package/AsphaltUfs
 * is (NativeUfs defines them). Signatures: drivers/RamBlock/NativeRamBlock.cpp (store API),
 * SourceRootBinding.cpp (block_authenticates).
 */
#include <stdint.h>

unsigned native_ufs_store_mode(void) { return 0; }

int native_ufs_store_open(uint64_t blocks, uint64_t *first, const char **why)
{
    (void)blocks;
    if (first) *first = 0;
    if (why) *why = "asphalt: no persistent store in this slice";
    return 0;
}

int native_ufs_store_read(uint64_t block, uint32_t count, void *data) { (void)block; (void)count; (void)data; return 0; }
int native_ufs_store_write(uint64_t block, uint32_t count, const void *data) { (void)block; (void)count; (void)data; return 0; }
int native_ufs_store_write_cached(uint64_t block, uint32_t count, const void *data) { (void)block; (void)count; (void)data; return 0; }
int native_ufs_store_sync(void) { return 0; }
unsigned native_ufs_store_gpt_check(void) { return 0; }

int native_ufs_block_authenticates(void *provider, const char *uuid, uint8_t *digest)
{
    (void)provider; (void)uuid; (void)digest;
    return 0;
}
