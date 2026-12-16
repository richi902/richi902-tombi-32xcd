/* Native reference worker adapted for Tombi. One COMM protocol, no engine HUD
 * transport on these ports. Both CPUs drain DMA before every ACK. */
#include "boot.h"
#include "protocol.h"
#include "renderer.h"
#include "scene.h"
#include "md_cartram_view.h"
#include "md_cartram_v1.h"
#include "md_cartram_loader.h"
#define COMM(n) M16(0x20004020u+2u*(n))
#define UC(p) ((void *)((uintptr_t)(p)|0x20000000u))
typedef struct {
    uint8_t prefix[T_PREFIX_MAX];
    Texture textures[T_TEXTURE_MAX];
    uint16_t palette[256];
    uint32_t upload, count, profile, fb, mode;
    Scene scene;
    Camera camera;
} State;
static State state;
static DrawTriangle draw[2][512];
static uint16_t cache[2][8][T_BATCH*16];
static uint32_t cache_keys[2],cache_valid[2],cache_tags[2][8],cache_lengths[2][8],cache_hits[2],cache_misses[2];
static uint32_t crc_state[2], frame_ticks[2], cache_bytes[2], draws[2], pixels[2];
static uint32_t begin_ticks[2],render_ticks[2];
static uint16_t previous[2];
static uint32_t accumulated[2];
static uint32_t timer(unsigned cpu) {
    uint16_t q=(uint16_t)M8(0xfffffe12u)<<8; q|=M8(0xfffffe13u);
    accumulated[cpu]+=(uint16_t)(q-previous[cpu]); previous[cpu]=q;
    return accumulated[cpu];
}
static void heartbeat(void *ctx) { (void)timer((unsigned)(uintptr_t)ctx); }
static void done(unsigned lane,uint32_t result) {
    __asm__ volatile("" ::: "memory");
    if(mc_sh2_dma_drain(0x100000u)!=MC_OK) {COMM(lane)=MC_COMM_FAULT;for(;;){} }
    COMM(lane+2)=result>>16;COMM(lane+3)=result;COMM(lane)=MC_COMM_DONE;
}
static int video_wait(void) {
    unsigned n=12000000;
    while((M16(0x2000410au)&1u)!=((State *)UC(&state))->fb && --n) {}
    return n!=0;
}
static int setup(void) {
    State *g=UC(&state);uint8_t *p=g->prefix;
    if(!tombi_scene_decode(&g->scene,g->textures,p,g->upload))return 0;
    r_camera(&g->camera,&g->scene,0);
    return 1;
}
static void worker(unsigned cpu) __attribute__((noreturn));
static void worker(unsigned cpu) {
    const unsigned lane=cpu*4; State *g=UC(&state);unsigned started=0;
    mc_sh2_cache_invalidate();M8(0xfffffe10u)=1;M8(0xfffffe11u)=0;M8(0xfffffe16u)=2;
    M8(0xfffffe12u)=0;M8(0xfffffe13u)=0;
    if(mc_sh2_dma_drain(0x100000u)!=MC_OK) {COMM(lane)=MC_COMM_FAULT;for(;;){} }
    COMM(lane)=MC_COMM_IDLE;
    for(;;) {
        unsigned cmd=COMM(lane),flags=COMM(lane+1);
        uint32_t arg=((uint32_t)COMM(lane+2)<<16)|COMM(lane+3),result=0;
        __asm__ volatile("" ::: "memory");
        /* Slave touches no BSS before Main's first native boot command.
         * Main sends it only after master IDLE, after the shared BSS clear. */
        if(!started && (cmd==CT_IMAGE || cmd==CT_SDRAM)) {
            previous[cpu]=0;accumulated[cpu]=0;started=1;
            M8(0xfffffe12u)=0;M8(0xfffffe13u)=0;
        }
        if(cmd==CT_IMAGE || cmd==CT_SDRAM) result=ct1b_probe(cmd,cpu,arg);
        else if(cmd==T_CLOCK) result=timer(cpu);
        else if(cmd==T_PARK) {}
        else if(cmd==T_PURGE) mc_sh2_cache_invalidate();
        else if(cmd==T_CRC_RESET) crc_state[cpu]=UINT32_MAX;
        else if(cmd==T_PALETTE && !cpu) {
            if(arg<0x02080000u || arg>=0x02100000u || (arg&1) || (arg&0x7ffffu)>0x80000u-512)goto bad;
            for(unsigned i=0;i<256;i++)g->palette[i]=M16(arg+i*2);
        }
        else if(cmd==T_CACHE_KEY) cache_keys[cpu]=arg;
        else if(cmd==T_RESET && !cpu) g->upload=0;
        else if(cmd==T_UPLOAD && !cpu) {
            unsigned n=flags&T_BYTES;
            if(!n || n&1 || g->upload>T_PREFIX_MAX || n>T_PREFIX_MAX-g->upload ||
               arg<0x22080000u || arg>=0x22100000u || (arg&1) ||
               (arg&0x7ffffu)>0x80000u-n)goto bad;
            mc_sh2_copy_words((volatile uint16_t *)(g->prefix+g->upload),(const volatile uint16_t *)(uintptr_t)arg,n/2);
            g->upload+=n;
        }else if(cmd==T_SETUP && !cpu) {if(!setup())goto bad;}
        else if(cmd==T_BEGIN) {
            begin_ticks[cpu]=timer(cpu);
            if(!cpu) {
                g->profile=flags&3u;g->mode=(flags>>2)&7u;
                M16(0x20004100u)=1;
                for(unsigned i=0;i<256;i++)M16(0x20004200u+2*i)=g->palette[i];
                volatile uint16_t *fb=(volatile uint16_t *)0x24000000u;
                for(unsigned i=0;i<224;i++)fb[i]=256+i*160;
                for(unsigned i=256;i<256+320*224/2;i++) {fb[i]=0;if(!(i&255))timer(cpu);}
            }
            frame_ticks[cpu]=cache_bytes[cpu]=draws[cpu]=pixels[cpu]=0;
            render_ticks[cpu]=0;cache_hits[cpu]=cache_misses[cpu]=0;
            if(flags&0x100)cache_valid[cpu]=0;
        }else if((cmd==T_DRAW || cmd==T_CRC) && (COMM(1)&T_GO)) {
            unsigned n=flags&T_BYTES;
            uint32_t base=arg&0xfff80000u;
            if(!n || n&1 || (arg&1) ||
               !((arg>=0x02000000u && arg<0x02400000u) || base==0x22080000u) ||
               (arg&0x7ffffu)>0x80000u-n)goto bad;
            const uint8_t *data=(const uint8_t *)(uintptr_t)arg;
            if(cmd==T_CRC) {
                if(flags&T_COPY) {
                    if(n>T_BATCH*32)goto bad;
                    mc_sh2_copy_words(UC(cache[cpu][0]),(const volatile uint16_t *)data,n/2);
                    data=UC(cache[cpu][0]);
                }
                crc_state[cpu]=mc_crc32_update(crc_state[cpu],data,n);result=~crc_state[cpu];
            }
            else {
                if(n%32 || n>T_BATCH*32)goto bad;
                uint32_t begin=timer(cpu);
                if(flags&T_COPY) {
                    uint32_t key=cache_keys[cpu]+(arg&0x7ffffu);unsigned slot=(key>>11)&7u;
                    if((cache_valid[cpu]&(1u<<slot)) && cache_tags[cpu][slot]==key && cache_lengths[cpu][slot]==n) {
                        ++cache_hits[cpu];
                    }else {
                        mc_sh2_copy_words(UC(cache[cpu][slot]),(const volatile uint16_t *)data,n/2);
                        cache_bytes[cpu]+=n;++cache_misses[cpu];cache_tags[cpu][slot]=key;cache_lengths[cpu][slot]=n;
                        cache_valid[cpu]|=1u<<slot;
                    }
                    data=UC(cache[cpu][slot]);
                }
                Scene scene=g->scene;scene.count=n/32;
                ResKind kind=g->mode==0?RES_ROM:g->mode==4?RES_MEGACD:RES_CART_RAM;
                if(flags&T_COPY)kind=RES_SDRAM;
                scene.triangles=(Resource){kind,data,n,0,1,RES_VIEW_ACTIVE|2};
                DrawList list={UC(draw[cpu]),0,512,{0},0,heartbeat,(void *)(uintptr_t)cpu};
                const Profile *p=&r_profiles[g->profile];
                r_prepare_strided(&list,&scene,&g->camera,p,0,1,scene.count,32);
                if(list.error)goto bad;
                /* TSC3 is globally ordered for this fixed camera. Keep source
                 * order across bank and command boundaries in every mode. */
                RenderTarget target={(uint8_t *)0x24000200u+(224-p->height)/2*320+(320-p->width)/2,
                    320,p->width,p->height,cpu?p->height/2:0,cpu?p->height:p->height/2,1,1,
                    g->textures,scene.texture_count,p,heartbeat,(void *)(uintptr_t)cpu};
                RenderStats stats;r_raster(&list,&target,&stats);
                render_ticks[cpu]+=timer(cpu)-begin;draws[cpu]+=list.stats.submitted;pixels[cpu]+=stats.pixels;
                result=list.stats.submitted;
            }
        }else if(cmd==T_SPRITE && !cpu) {
            if(flags>=8 || arg<0x02080000u || arg>=0x02100000u || (arg&1) ||
               (arg&0x7ffffu)>0x80000u-1024)goto bad;
            mc_sh2_copy_words(UC(cache[0][0]),(const volatile uint16_t *)(uintptr_t)arg,512);
            Texture sprite={{RES_SDRAM,UC(cache[0][0]),1024,0,1,0},32,32,8,{0}};
            RenderTarget target={(uint8_t *)0x24000200u,320,320,224,0,224,1,1,
                &sprite,1,&r_profiles[0],heartbeat,0};
            RenderStats stats={0};result=r_sprite(&target,&sprite,flags*40,192,32,32,&stats);
        }else if(cmd==T_PRESENT && !cpu) {
            uint32_t crc=UINT32_MAX;
            for(unsigned off=512;off<512+320*224;off+=256) {
                crc=mc_crc32_update(crc,(const volatile void *)(uintptr_t)(0x24000000u+off),256);timer(cpu);
            }
            result=~crc;
            g->fb=(M16(0x2000410au)&1u)^1u;M16(0x2000410au)=g->fb;
            if(!video_wait())goto bad;
            frame_ticks[cpu]=timer(cpu)-begin_ticks[cpu];
        }else if(cmd==T_METRIC) {
            result=flags==0?frame_ticks[cpu]:flags==1?cache_bytes[cpu]:flags==2?draws[cpu]:flags==3?pixels[cpu]:flags==4?cache_hits[cpu]:flags==5?cache_misses[cpu]:render_ticks[cpu];
        }else {if(started)timer(cpu);continue;}
        done(lane,result);continue;
 bad: COMM(lane)=MC_COMM_BAD;
    }
}
extern uint8_t __bss_start[],__end[];
void sh2_main(void) {volatile uint8_t *p=UC(__bss_start);while(p<(volatile uint8_t *)UC(__end))*p++=0;worker(0);}
void sh2_slave(void) {worker(1);}
void ct_sh2_fault(unsigned cpu) {COMM(cpu*4)=MC_COMM_FAULT;for(;;){} }
/* Freestanding copies; no legacy platform COMM service linked. */
void *memcpy(void *d,const void *s,size_t n) {uint8_t *a=d;const uint8_t *b=s;while(n--)*a++=*b++;return d;}
void *memset(void *d,int c,size_t n) {uint8_t *a=d;while(n--)*a++=c;return d;}
