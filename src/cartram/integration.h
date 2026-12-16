#ifndef TOMBI_CARTRAM_H
#define TOMBI_CARTRAM_H
#include "md_cartram_boot.h"
#include "md_cartram_loader.h"
/* Main68k owner, normal-int ABI. ROM includes padding; exclude defaults to 0.
 * Call after native dual-SH2 park, V1 initialize and reclaim. */
mc_status tombi_ram_start(mc_device *, const mc_backend *, uint32_t padded_rom_bytes,
                         uint16_t exclude_mask, mc_boot_sample, void *, mc_boot_report *);
mc_status tombi_ram_crc(void *arena, const mc_span *, uint32_t *crc);
mc_status tombi_ram_crc_pumped(mc_arena *, const mc_span *, uint32_t *, void (*pump)(void));
#endif
