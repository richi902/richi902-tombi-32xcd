#ifndef TOMBI_P1B3_PROTOCOL_H
#define TOMBI_P1B3_PROTOCOL_H
#include "md_cartram_comm.h"
#define T_PARK 0x56u
#define T_PURGE 0x55u
#define T_RESET 0x60u
#define T_UPLOAD 0x61u
#define T_SETUP 0x62u
#define T_BEGIN 0x63u
#define T_DRAW 0x64u
#define T_PRESENT 0x65u
#define T_METRIC 0x66u
#define T_SPRITE 0x67u
#define T_CACHE_KEY 0x68u
#define T_PALETTE 0x69u
#define T_CLOCK 0x6au
#define T_CRC_RESET 0x51u
#define T_CRC 0x52u
#define T_GO 0x8000u
#define T_COPY 0x4000u
#define T_BYTES 0x3fffu
#define T_IMAGE_BYTES 0x8000u
#define T_PREFIX_MAX 65536u
#define T_TEXTURE_MAX 128u
#define T_BATCH 64u
/* TSC3: BE header 64B, up to 128 texture descriptors (32B each), texels,
 * then 32B triangle records (28 native BE bytes plus four zero bytes).
 * All resource and geometry offsets are 32B aligned. */
#define T_MAGIC 0x54534333u
#endif
