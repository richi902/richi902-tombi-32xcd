#include "integration.h"
mc_status tombi_ram_start(mc_device *d, const mc_config *c, const mc_backend *b,
                         uint32_t rom, uint16_t candidates,
                         mc_boot_sample sample, void *ctx, mc_boot_report *report) {
    uint16_t reserved, mask; unsigned count=0;
    if (!d || !c || !report) return MC_INVALID;
    /* Project policy is stricter than the public library: bank 4 is blocked
       even when supplied as a candidate. No hardware writes before validation. */
    if ((candidates | c->bank_mask) & (1u << 4)) return MC_RANGE;
    if (c->count && !c->regions) return MC_INVALID;
    if (c->count > MC_MAX_REGIONS) return MC_RANGE;
    { unsigned i;
      for (i=0;i<c->count;++i) {
        uint32_t p=c->regions[i].physical, n=c->regions[i].bytes;
        if (n && p < 5u*MC_BANK_BYTES &&
            (p >= 4u*MC_BANK_BYTES || n > 4u*MC_BANK_BYTES-p)) return MC_RANGE;
      }
    }
    if (mc_program_bank_mask(rom, &reserved)!=MC_OK) return MC_RANGE;
    mask=candidates | reserved | c->reserved_mask | 1u;
    while(mask) { count+=mask&1u; mask>>=1; }
    /* Conservative VBlank settling: <=16 samples rather than 32. This is a
       bound on work, NOT a measured 2-3 second hardware guarantee. */
    if (count>8) return MC_RANGE;
    return mc_boot_init(d,c,b,MC_ED_V1,MC_PHYSICAL_MAX,rom,candidates,sample,ctx,report);
}
mc_status tombi_ram_crc(void *ctx, const mc_span *span, uint32_t *crc) {
    mc_arena *a=ctx; uint16_t stage[128]; uint32_t off=0,state=UINT32_MAX;
    if (!a || !span || !crc) return MC_INVALID;
    while(off<span->bytes) {
        uint32_t n=span->bytes-off; mc_status s;
        if(n>sizeof(stage)) n=sizeof(stage);
        s=mc_span_read(a,span,off,stage,n); if(s!=MC_OK)return s;
        state=mc_crc32_update(state,stage,n);off+=n;
    }
    *crc=~state;return MC_OK;
}
