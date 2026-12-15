#include <assert.h>
#include <string.h>
#include "integration.h"
static unsigned bank;
static uint16_t ram[2][MC_BANK_BYTES/2];
static mc_status map(void *ctx,unsigned b){(void)ctx;if(b!=2 && b!=4)return MC_RANGE;bank=b==4;return MC_OK;}
static mc_status unmap(void *ctx){(void)ctx;return MC_OK;}
static mc_status read_words(void *ctx,uint32_t off,uint16_t *d,uint32_t n){(void)ctx;memcpy(d,(char *)ram[bank]+off,n*2);return MC_OK;}
static mc_status write_words(void *ctx,uint32_t off,const uint16_t *s,uint32_t n){(void)ctx;memcpy((char *)ram[bank]+off,s,n*2);return MC_OK;}
int main(void){
    mc_device d={0};mc_arena a={0};mc_span span={0};uint32_t crc;
    mc_region regions[]={{2*MC_BANK_BYTES,MC_BANK_BYTES},{4*MC_BANK_BYTES,MC_BANK_BYTES}};
    mc_config cfg={0x14,3,0,regions,2};
    mc_backend backend={0,map,unmap,read_words,write_words,0};
    /* Project boot gate rejects bank 4 before touching device or backend. */
    { mc_device gate={0}; mc_boot_report report;
      assert(tombi_ram_start(&gate,&cfg,&backend,8192,0,0,0,&report)==MC_RANGE);
      assert(gate.capacity==0 && gate.count==0);
      cfg.bank_mask=4;
      assert(tombi_ram_start(&gate,&cfg,&backend,8192,0,0,0,&report)==MC_RANGE);
      cfg.bank_mask=0x14;
    }
    uint16_t words[256];unsigned i;
    assert(mc_init(&d,&cfg,&backend)==MC_OK);assert(mc_arena_bind(&a,&d)==MC_OK);
    for(i=0;i<100;i++){
        uint32_t off;assert(mc_span_alloc(&a,MC_BANK_BYTES+512,16,&span)==MC_OK);
        memset(words,0x5a,sizeof(words));
        for(off=0;off<span.bytes;off+=512)assert(mc_span_write(&a,&span,off,words,512)==MC_OK);
        assert(tombi_ram_crc(&a,&span,&crc)==MC_OK);
        {uint32_t state=UINT32_MAX;for(off=0;off<span.bytes;off+=512)state=mc_crc32_update(state,words,512);assert(crc==~state);}
        assert(mc_span_free(&a,&span)==MC_OK);
        assert(mc_span_read(&a,&span,0,words,2)==MC_INVALID);
    }
    return 0;
}
