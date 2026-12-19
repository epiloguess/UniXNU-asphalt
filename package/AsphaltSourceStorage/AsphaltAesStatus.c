/* SPDX-License-Identifier: BSD-2-Clause-Patent */
/*
 * The AES personality's status words. BootWatchdogPolicy.c reads them through weak imports (it prints
 * them in the process dump); tb322fc's Macos27Services archive defines them. This port has no native AES
 * personality (component:SoftwareAES only), so they stay zero: not registered, no KAT, nothing completed.
 */
#include <stdint.h>

volatile uint32_t native_aes_kat_status = 0;
volatile uint32_t native_aes_registered = 0;
volatile uint32_t native_aes_completed = 0;
volatile uint32_t native_aes_nonce_key_uses = 0;
