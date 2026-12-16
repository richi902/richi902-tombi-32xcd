#ifndef RESOURCE_H
#define RESOURCE_H
#include <stdint.h>
#include <stddef.h>
/* CART/CD pointers exist only inside an acknowledged Main-owned view. */
#define RES_VIEW_ACTIVE 0x8000u
typedef enum { RES_ROM, RES_SDRAM, RES_MEGACD, RES_CART_RAM } ResKind;
typedef enum { RES_OK, RES_BOUNDS, RES_ALIGNMENT, RES_UNAVAILABLE, RES_FULL } ResStatus;
/* Separate address spaces: an offset is never implicitly a CPU pointer. */
typedef struct {
    ResKind kind;
    const uint8_t *base;
    uint32_t size, bank_bytes;
    uint16_t alignment, latency_class;
} Resource;
typedef struct {
    uint8_t *base;
    uint32_t size, used, high_water, generation;
} ResCache;
typedef struct { uint32_t offset, length, sequence; ResKind source; } ResRequest;
typedef struct {
    ResStatus (*submit)(const ResRequest *request);
    ResStatus (*poll)(uint32_t sequence, void *destination, uint32_t capacity);
} ResTransport;
ResStatus res_map(const Resource *, uint32_t offset, uint32_t length, const void **);
ResStatus res_read(const Resource *, uint32_t offset, void *, uint32_t length);
ResStatus res_cache_load(ResCache *, const Resource *, Resource *);
void res_cache_reset(ResCache *);
#endif
