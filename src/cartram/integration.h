#ifndef TOMBI_CARTRAM_H
#define TOMBI_CARTRAM_H
#include "md_cartram_boot.h"
#include "md_cartram_loader.h"
/* Main68k owner only, normal 32-bit int ABI (not -mshort). Zero initialize.
 * Platform supplies park/ownership callbacks and independently qualified extents.
 * No extent is enabled by default. Fast path scans at most eight total banks. */
mc_status tombi_ram_start(mc_device *, const mc_config *, const mc_backend *,
                         uint32_t padded_rom_bytes, uint16_t candidates,
                         mc_boot_sample, void *, mc_boot_report *);
/* CRC verifier for mc_resource_load. Aligned bounded Work RAM staging. */
mc_status tombi_ram_crc(void *arena, const mc_span *, uint32_t *crc);
#endif
