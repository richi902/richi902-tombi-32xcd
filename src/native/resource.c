#include "resource.h"
static int aligned(uintptr_t p, uint32_t a) { return a && !(a & (a-1)) && !(p & (a-1)); }
ResStatus res_map(const Resource *r, uint32_t off, uint32_t n, const void **out) {
    *out = 0;
    if (r->kind != RES_ROM && r->kind != RES_SDRAM && r->kind != RES_CART_RAM && r->kind != RES_MEGACD) return RES_UNAVAILABLE;
    if ((r->kind==RES_CART_RAM || r->kind==RES_MEGACD) && !(r->latency_class&RES_VIEW_ACTIVE)) return RES_UNAVAILABLE;
    if (!r->base || off > r->size || n > r->size-off) return RES_BOUNDS;
    if (!aligned((uintptr_t)r->base+off, r->alignment)) return RES_ALIGNMENT;
    if (r->bank_bytes && n && (off/r->bank_bytes != (off+n-1)/r->bank_bytes)) return RES_BOUNDS;
    *out = r->base+off;
    return RES_OK;
}
ResStatus res_read(const Resource *r, uint32_t off, void *dst, uint32_t n) {
    uint8_t *d = dst;
    if (r->kind != RES_ROM && r->kind != RES_SDRAM && r->kind != RES_CART_RAM && r->kind != RES_MEGACD) return RES_UNAVAILABLE;
    if ((r->kind==RES_CART_RAM || r->kind==RES_MEGACD) && !(r->latency_class&RES_VIEW_ACTIVE)) return RES_UNAVAILABLE;
    if (!r->base || off > r->size || n > r->size-off || (!dst && n)) return RES_BOUNDS;
    /* CART/CD base is a temporary SH2 view published by Main after verification.
       Its size is bounded by the lease; no pointer survives command ACK. */
    while (n--) *d++ = r->base[off++];
    return RES_OK;
}
ResStatus res_cache_load(ResCache *c, const Resource *r, Resource *out) {
    uint32_t at;
    ResStatus e;
    if(!c->base || c->used>c->size || c->used>UINT32_MAX-15u)return RES_FULL;
    at = (c->used+15u)&~15u;
    if (at > c->size || r->size > c->size-at) return RES_FULL;
    e = res_read(r, 0, c->base+at, r->size);
    if (e) return e;
    *out = *r; out->kind = RES_SDRAM; out->base = c->base+at;
    out->bank_bytes = 0; out->latency_class = 0;
    c->used = at+r->size;
    if (c->used > c->high_water) c->high_water = c->used;
    return RES_OK;
}
void res_cache_reset(ResCache *c) { c->used = 0; ++c->generation; }
