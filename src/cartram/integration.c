#include "integration.h"
mc_status tombi_ram_start(mc_device *d, const mc_backend *b, uint32_t rom,
                         uint16_t exclude, mc_boot_sample sample, void *ctx,
                         mc_boot_report *report) {
    return mc_boot_init_v1(d,b,MC_PHYSICAL_MAX,rom,exclude,sample,ctx,report);
}
mc_status tombi_ram_crc_pumped(mc_arena *a, const mc_span *span, uint32_t *crc, void (*pump)(void)) {
     uint16_t stage[128]; uint32_t off=0,state=UINT32_MAX;
    if (!a || !span || !crc) return MC_INVALID;
    while(off<span->bytes) {
        uint32_t n=span->bytes-off; mc_status s;
        if(n>sizeof(stage)) n=sizeof(stage);
        s=mc_span_read(a,span,off,stage,n); if(s!=MC_OK)return s;
        state=mc_crc32_update(state,stage,n);off+=n;if(pump)pump();
    }
    *crc=~state;return MC_OK;
}
mc_status tombi_ram_crc(void *ctx, const mc_span *span, uint32_t *crc) {
    return tombi_ram_crc_pumped(ctx,span,crc,0);
}
