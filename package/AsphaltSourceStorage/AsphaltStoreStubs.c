/* SPDX-License-Identifier: BSD-2-Clause-Patent */
/*
 * asphalt slice 1 has no UFS driver. The framework's NativeRamBlock (Data persistence, data-persist=2),
 * kits/VerifiedRoot and this package's SourceRootBinding reach the device's persistent store and AES
 * personality through weak imports; a static kernel link still needs them. Every entry here reports
 * "no store / not authenticated / AES not registered", so the paths stay off and nothing is trusted:
 * the slice stops at the root-policy handoff, which fails closed on the inert anchor.
 * Signatures: drivers/RamBlock/NativeRamBlock.cpp (store API), SourceRootBinding.cpp (block_authenticates),
 * tb322fc's Macos27Services.cpp (the native_aes_* variables it defines for BootWatchdogPolicy.c).
 */
#include <stdint.h>

volatile uint32_t native_aes_kat_status = 0;
volatile uint32_t native_aes_registered = 0;
volatile uint32_t native_aes_completed = 0;
volatile uint32_t native_aes_nonce_key_uses = 0;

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
