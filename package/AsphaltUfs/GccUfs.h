// SPDX-License-Identifier: BSD-2-Clause-Patent
// SM8550 GCC registers used by UFS, transcribed as facts from the public
// Linux gcc-sm8550.c clock driver. No write is performed by NativeUfs yet.
#ifndef NATIVE_UFS_GCC_UFS_H
#define NATIVE_UFS_GCC_UFS_H


/* The GCC page holding the UFS clock/GDSC block and the register offsets as absolute GCC offsets
 * (the driver reads them at offset - GCC_UFS_PAGE). SM8475 (qcom,sm8475-gcc, Linux gcc-sm8450.c):
 * ufs_phy_gdsc 0x87004, phy_axi 0x87018, phy_ahb 0x87020, tx_symbol0 0x87024, rx_symbol0 0x87028,
 * unipro_core 0x87064, ice_core 0x8706c, phy_aux 0x870a4, rx_symbol1 0x870c0, aggre_phy_axi 0x870d4;
 * no ufs_mem_phy_gdsc. SM8550/SM8750: the 0x77000 page. */

/* SoC-independent. */
#define GCC_BASE                      0x00100000ULL
#define UFS_HC_BASE                   0x01d84000ULL
#define UFS_HC_SIZE                   0x3000ULL
#define GCC_UFS_MEM_PHY_GDSCR         0x9e000   /* SM8550/SM8750 only (UFS_HAS_MEM_PHY_GDSC) */
#define GCC_UFS_BRANCH_ENABLE_BIT     0x1U

#if defined(NATIVE_UFS_SM8475) && NATIVE_UFS_SM8475
#define GCC_UFS_PAGE                    0x87000
#define GCC_UFS_PHY_GDSCR               0x87004
#define GCC_UFS_PHY_AXI_ENABLE          0x87018
#define GCC_UFS_PHY_AHB_ENABLE          0x87020
#define GCC_UFS_PHY_TX_SYMBOL0_ENABLE   0x87024
#define GCC_UFS_PHY_RX_SYMBOL0_ENABLE   0x87028
#define GCC_UFS_PHY_UNIPRO_CORE_ENABLE  0x87064
#define GCC_UFS_PHY_ICE_CORE_ENABLE     0x8706c
#define GCC_UFS_PHY_PHY_AUX_ENABLE      0x870a4
#define GCC_UFS_PHY_RX_SYMBOL1_ENABLE   0x870c0
#define GCC_AGGRE_UFS_PHY_AXI_ENABLE    0x870d4
#ifndef UFS_ROOT_PARTITION
#define UFS_ROOT_PARTITION              "userdata"
#endif
#define UFS_HAS_MEM_PHY_GDSC            0
#else
#define GCC_UFS_PAGE                    0x77000
#define UFS_HAS_MEM_PHY_GDSC            1

// Physical windows from the sheng board DT (clock-controller@100000, ufshc@1d84000).

#define GCC_UFS_PHY_GDSCR             0x77004

#define GCC_UFS_PHY_AXI_ENABLE        0x77018
#if defined(NATIVE_UFS_SM8750) && NATIVE_UFS_SM8750
// PKX110 live.dtb and OnePlus gcc-sun.c (745702d5); these are read-only probes.
#define GCC_UFS_PHY_AHB_ENABLE        0x77028
#define GCC_UFS_PHY_TX_SYMBOL0_ENABLE 0x7702c
#define GCC_UFS_PHY_RX_SYMBOL0_ENABLE 0x77030
#define GCC_UFS_PHY_UNIPRO_CORE_ENABLE 0x7706c
#define GCC_UFS_PHY_ICE_CORE_ENABLE   0x7707c
#define GCC_UFS_PHY_PHY_AUX_ENABLE    0x770bc
#define GCC_UFS_PHY_RX_SYMBOL1_ENABLE 0x770d8
#define GCC_AGGRE_UFS_PHY_AXI_ENABLE  0x770f0
#ifndef UFS_ROOT_PARTITION
#define UFS_ROOT_PARTITION            "unixnu"
#endif
#else
#define GCC_UFS_PHY_AHB_ENABLE        0x77024
#define GCC_UFS_PHY_TX_SYMBOL0_ENABLE 0x77028
#define GCC_UFS_PHY_RX_SYMBOL0_ENABLE 0x7702c
#define GCC_UFS_PHY_UNIPRO_CORE_ENABLE 0x77068
#define GCC_UFS_PHY_ICE_CORE_ENABLE   0x77074
#define GCC_UFS_PHY_PHY_AUX_ENABLE    0x770b0
#define GCC_UFS_PHY_RX_SYMBOL1_ENABLE 0x770cc
// bus_aggr_clk in the board DT: gcc_aggre_ufs_phy_axi_clk, halt/enable 0x770e4, HW clock gating bit1
#define GCC_AGGRE_UFS_PHY_AXI_ENABLE  0x770e4
#ifndef UFS_ROOT_PARTITION
#define UFS_ROOT_PARTITION            "userdata"
#endif
#endif
#endif /* NATIVE_UFS_SM8475 */

static inline bool ufsBusClocksOn(unsigned gdsc, unsigned axi, unsigned ahb, unsigned aggre)
{
  // HW-controlled branches can report CLK_OFF while idle and wake on access.
  auto on = [](unsigned value) { return (value & 3) && (!(value & 0x80000000U) || (value & 2)); };
  return (gdsc & 0x80000000U) && on(axi) && on(ahb) && on(aggre);
}


// gcc_ufs_phy_ahb_clk and gcc_aggre_ufs_phy_axi_clk set hwcg_bit=1 in gcc-sm8550.c, so CLK_OFF=1 on
// an idle branch is normal (hardware 2026-10-17 read ahb=80000003).
// The reset and RPMh/TCSR/QMP-PHY programming are not represented here: their
// semantics are not qualified and NativeUfs must not write them speculatively.

#endif
