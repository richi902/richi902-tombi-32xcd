/* Tombi owner service, entirely linked into Main Work RAM. */
#include "boot.h"
#include "vdp.h"
#include "joypad.h"
#include "protocol.h"
#include "integration.h"
#include "md_cartram_v1_resources.h"
#include "md_cartram_view.h"
#include "md_cartram_megacd.h"
#include "images.h"
#define COMM(n) M16(0xA15120u+2u*(n))
static mc_device device;
static mc_arena arena;
static mc_v1_resources v1;
static mc_backend underlying;
static uint32_t bank_switches,load_bank_switches;
static mc_comm comm;
static mc_bus bus;
static mc_sh2_view view;
static mc_cd cd;
static mc_boot_report boot_report;
static uint16_t stage[2048],index_sector[1024],backup[MC_TEST_CHUNK_BYTES/2];
static mc_span permanent,area;
static uint32_t permanent_crc,restored_bytes,restored_mask;
static uint32_t transfer_id,transfer_passed,transfer_skipped;
static unsigned hold,phase,failed,rom_lba,rom_sectors,selected_area,selected_mode;
static uint32_t bank_leases,load_ticks,frame_ticks,cache_bytes,submitted,pixel_count;
static uint32_t framebuffer_crc[5],cache_hits,cache_misses,render_ticks,arena_peak;
struct tombi_p1b3_case {
    uint32_t frames,total,min,max,load,leases,copied,hits,misses,submitted,pixels,crc,render,switches,load_switches;
};
static struct tombi_p1b3_case tombi_p1b3_cases[T_SCENE_COUNT][5];
static void show(unsigned,mc_status);
static mc_load_report load_report;
static mc_test_report test_report;
/* Stable debugger-visible terminal report; never represents host results. */
struct tombi_p1b3_result {
    uint32_t terminal,status,hold,phase,area,mode,initialized,failed_banks;
    uint32_t leases,load_ticks,frame_ticks,cache_bytes,submitted,pixels,crc[5];
};
volatile struct tombi_p1b3_result tombi_p1b3_result;
static void pump(void) {if(cd.touched)mc_cd_pump(&cd);}
static uint32_t ticks(void *ctx) {(void)ctx;return cd.touched?mc_cd_pump(&cd):0;}
static int parked(void *ctx) {(void)ctx;return mc_comm_parked(&comm);}
static mc_status request(unsigned mask,unsigned command,unsigned flags,uint32_t arg,unsigned go) {
    mc_status s=mc_comm_send(&comm,mask,command,flags,arg,go);
    if(s==MC_OK)s=mc_comm_wait(&comm);
    if(s!=MC_OK)hold=1;
    return s;
}
/* Count actual selected-bank changes via the public backend callbacks. */
static mc_status select_bank(void *ctx,unsigned bank) {
    unsigned previous=((mc_v1_resources *)ctx)->mapper.bank;
    mc_status s=underlying.map(ctx,bank);
    if(s==MC_OK && previous!=((mc_v1_resources *)ctx)->mapper.bank)++bank_switches;
    return s;
}
static mc_status identity(void) {
    unsigned previous=v1.mapper.bank;
    mc_status s=mc_v1_resources_finish(&v1);
    if(s==MC_OK && previous!=v1.mapper.bank)++bank_switches;
    return s;
}
static mc_status grant(void *ctx) {return mc_v1_grant_sh2(ctx);}
static mc_status reclaim(void *ctx) {return mc_v1_reclaim(ctx);}
static mc_status invalidate(void *ctx,unsigned cpu) {(void)ctx;return request(1u<<cpu,T_PURGE,0,0,0);}
static mc_status close_view(void) {
    mc_status s=request(MC_COMM_BOTH,T_PARK,0,0,0);
    if(s==MC_OK)s=mc_view_close(&view);
    if(s!=MC_OK)hold=1;
    return s;
}
static mc_status open_view(const mc_span *span,uint32_t off) {
    mc_status s=mc_view_open(&view,&arena,&bus,span,off);
    if(s==MC_OK)++bank_leases;
    else if(view.device)hold=1;
    return s;
}
static mc_status rom_begin(void *ctx,uint32_t lba,unsigned sectors) {
    (void)ctx;
    if(lba>=T_ROM_SECTORS || !sectors || sectors>T_ROM_SECTORS-lba)return MC_RANGE;
    rom_lba=lba;rom_sectors=sectors;return MC_OK;
}
static mc_status rom_take(void *ctx,uint16_t *dst,uint32_t *media,uint32_t *word) {
    (void)ctx;
    /* Restore identity using the public API before reading even bank 1 ROM. */
    mc_status s=identity();if(s!=MC_OK)return s;
    const volatile uint16_t *src=(const volatile uint16_t *)(uintptr_t)(T_ROM_MCR+rom_lba*MC_SECTOR_BYTES);
    for(unsigned i=0;i<rom_sectors*MC_SECTOR_BYTES/2;i++)dst[i]=src[i];
    rom_sectors=0;*media=*word=0;return MC_OK;
}
static mc_status rom_finish(void *ctx) {(void)ctx;rom_sectors=0;return MC_OK;}
static mc_status verify(void *ctx,const mc_span *span,uint32_t *crc) {
    return tombi_ram_crc_pumped(ctx,span,crc,pump);
}
static mc_status load(const mc_source *source,const mc_resource *entry,mc_span *out) {
    mc_span candidate={0};
    mc_status s=request(MC_COMM_MASTER,T_CLOCK,0,0,0);if(s!=MC_OK)return s;
    uint32_t begin=mc_comm_result(&comm,0),banks=bank_switches;
    s=mc_resource_load(&arena,source,entry,stage,2,ticks,0,verify,&arena,&candidate,&load_report);
    if(s==MC_OK) {
        s=request(MC_COMM_MASTER,T_CLOCK,0,0,0);
        if(s==MC_OK) {load_ticks=mc_comm_result(&comm,0)-begin;load_bank_switches=bank_switches-banks;}
    }
    if(s==MC_OK && arena.head>arena_peak)arena_peak=arena.head;
    if(s==MC_OK)*out=candidate; /* Publish only after stored CRC and cleanup. */
    else if(load_report.cleanup!=MC_OK)hold=1;
    return s;
}
static mc_status upload_prefix(const mc_span *span,unsigned prefix) {
    mc_status s=request(MC_COMM_MASTER,T_RESET,0,0,0);
    for(uint32_t off=0;s==MC_OK && off<prefix;) {
        s=open_view(span,off);if(s!=MC_OK)return s;
        unsigned n=view.bytes;if(n>prefix-off)n=prefix-off;if(n>T_BYTES)n=T_BYTES&~1u;
        s=request(MC_COMM_MASTER,T_UPLOAD,n,view.uncached,0);
        if(s!=MC_OK)return s;
        s=close_view();off+=n;
    }
    if(s==MC_OK)s=request(MC_COMM_MASTER,T_SETUP,0,0,0);
    return s;
}
static uint32_t be32(const uint8_t *p) {return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];}
static mc_status render(const mc_span *span,const mc_resource *entry,unsigned mode) {
    mc_status s=mc_span_read(&arena,span,0,stage,64);if(s!=MC_OK)return s;
    const uint8_t *h=(const uint8_t *)stage;
    uint32_t count=be32(h+12),off=be32(h+20),nbytes=be32(h+8);
    if(be32(h)!=T_MAGIC || be32(h+4)!=3 || nbytes!=entry->bytes || off>T_PREFIX_MAX ||
       off<64 || off>nbytes || (off&31) || count>(nbytes-off)/32 || count*32!=nbytes-off)return MC_RANGE;
    s=upload_prefix(span,off);if(s!=MC_OK)return s;
    unsigned copy=mode==1 || mode==3;
    struct tombi_p1b3_case *record=&tombi_p1b3_cases[selected_area-2][mode];
    *record=(struct tombi_p1b3_case){0};record->load=load_ticks;record->load_switches=load_bank_switches;
    bank_leases=0;bank_switches=0;cache_bytes=0;
    for(unsigned frame=0;frame<3 && s==MC_OK;frame++) {
        s=request(MC_COMM_BOTH,T_BEGIN,1|(mode<<2)|(frame==0?0x100:0),0,0);if(s!=MC_OK)return s;
        uint32_t at=off;
        if(mode<2) {
            s=identity();if(s!=MC_OK)return s;
            s=grant(&v1.mapper);if(s!=MC_OK){hold=1;return s;}
        }
        while(at<nbytes && s==MC_OK) {
            uint32_t address,available;
            if(mode<2) {
                address=0x02000000u+T_ROM_MCR+(entry->lba-T_INDEX_LBA)*MC_SECTOR_BYTES+at;
                available=MC_BANK_BYTES-(address&(MC_BANK_BYTES-1));
            }else {
                s=open_view(span,at);if(s!=MC_OK)return s;
                address=view.cached;available=view.bytes;
            }
            if(available>nbytes-at)available=nbytes-at;
            if(available&31)return MC_RANGE;
            s=request(MC_COMM_BOTH,T_CACHE_KEY,0,at-(address&0x7ffffu),0);
            for(uint32_t used=0;used<available && s==MC_OK;) {
                unsigned n=available-used;if(n>T_BATCH*32)n=T_BATCH*32;
                s=request(MC_COMM_BOTH,T_DRAW,n|(copy?T_COPY:0),address+used,T_GO);
                used+=n;
            }
            if(s!=MC_OK)return s;
            if(mode>=2)s=close_view();
            at+=available;
        }
        if(mode<2 && s==MC_OK) {
            s=request(MC_COMM_BOTH,T_PARK,0,0,0);
            if(s==MC_OK)s=reclaim(&v1.mapper);
            if(s!=MC_OK){hold=1;return s;}
        }
        if(s==MC_OK)s=request(MC_COMM_MASTER,T_PRESENT,0,0,0);
        if(s==MC_OK)framebuffer_crc[mode]=mc_comm_result(&comm,0);
        if(s==MC_OK)s=request(MC_COMM_MASTER,T_METRIC,0,0,0);
        if(s==MC_OK)frame_ticks=mc_comm_result(&comm,0);
        if(s==MC_OK)s=request(MC_COMM_BOTH,T_METRIC,1,0,0);
        if(s==MC_OK)cache_bytes=mc_comm_result(&comm,0)+mc_comm_result(&comm,1);
        if(s==MC_OK)s=request(MC_COMM_BOTH,T_METRIC,2,0,0);
        if(s==MC_OK) {submitted=mc_comm_result(&comm,0);if(mc_comm_result(&comm,1)!=count)return MC_IO;}
        if(s==MC_OK)s=request(MC_COMM_BOTH,T_METRIC,3,0,0);
        if(s==MC_OK)pixel_count=mc_comm_result(&comm,0)+mc_comm_result(&comm,1);
        if(s==MC_OK)s=request(MC_COMM_BOTH,T_METRIC,4,0,0);
        if(s==MC_OK)cache_hits=mc_comm_result(&comm,0)+mc_comm_result(&comm,1);
        if(s==MC_OK)s=request(MC_COMM_BOTH,T_METRIC,5,0,0);
        if(s==MC_OK)cache_misses=mc_comm_result(&comm,0)+mc_comm_result(&comm,1);
        if(s==MC_OK)s=request(MC_COMM_BOTH,T_METRIC,6,0,0);
        if(s==MC_OK)render_ticks=mc_comm_result(&comm,0)+mc_comm_result(&comm,1);
        if(s!=MC_OK)return s;
        if(submitted!=count || !pixel_count)return MC_IO;
        if(!record->frames || frame_ticks<record->min)record->min=frame_ticks;
        if(frame_ticks>record->max)record->max=frame_ticks;
        ++record->frames;record->total+=frame_ticks;record->leases=bank_leases;
        record->switches=bank_switches;record->copied=cache_bytes;record->hits=cache_hits;record->misses=cache_misses;
        record->submitted=submitted;record->pixels=pixel_count;record->crc=framebuffer_crc[mode];record->render=render_ticks;
        if(mode && framebuffer_crc[mode]!=framebuffer_crc[0])return MC_IO;
    }
    return s;
}
#ifdef TOMBI_CD
static mc_status read_cd_index(mc_source *source,mc_index *index) {
    uint32_t media,word;
    mc_status s=source->begin(source->ctx,T_INDEX_LBA,1);
    if(s==MC_OK)s=source->take(source->ctx,index_sector,&media,&word);
    mc_status end=source->finish(source->ctx);if(end!=MC_OK){hold=1;return end;}
    return s==MC_OK?mc_index_open(index,index_sector,T_INDEX_LBA,T_FILE_SECTORS):s;
}
static mc_status verify_workers(const mc_span *span,uint32_t expected) {
    for(unsigned mode=0;mode<3;mode++) {
        uint32_t crc[2]={0};
        mc_status s=request(MC_COMM_BOTH,T_CRC_RESET,0,0,0);if(s!=MC_OK)return s;
        for(uint32_t off=0;off<span->bytes;) {
            s=open_view(span,off);if(s!=MC_OK)return s;
            uint32_t count=view.bytes,address=mode?view.cached:view.uncached;
            for(uint32_t at=0;at<count;) {
                unsigned n=count-at,limit=mode==2?T_BATCH*32:(T_BYTES&~1u);
                if(n>limit)n=limit;
                s=request(MC_COMM_BOTH,T_CRC,n|(mode==2?T_COPY:0),address+at,T_GO);
                if(s!=MC_OK)return s;
                for(unsigned cpu=0;cpu<2;cpu++)crc[cpu]=mc_comm_result(&comm,cpu);
                at+=n;
            }
            s=close_view();if(s!=MC_OK)return s;off+=count;
        }
        if(crc[0]!=expected || crc[1]!=expected)return MC_IO;
    }
    return MC_OK;
}
static mc_status transfer_fixtures(mc_source *source,mc_index *index) {
    mc_status s=read_cd_index(source,index);if(s!=MC_OK)return s;
    phase=10;
    for(unsigned i=0;i<7;i++) {
        transfer_id=200+i;selected_mode=4;show(0,MC_OK);mc_resource entry;mc_span span={0};
        s=mc_index_find(index,transfer_id,&entry);if(s!=MC_OK)return s;
        if(entry.bytes>boot_report.capacity.initialized_bytes-arena.head) {transfer_skipped|=1u<<i;continue;}
        s=mc_cd_plan(&cd,entry.lba,(entry.bytes+2047)/2048);
        if(s==MC_OK)s=load(source,&entry,&span);
        if(s==MC_OK)s=verify_workers(&span,entry.crc);
        if(s!=MC_OK)return s;
        s=mc_span_free(&arena,&span);if(s!=MC_OK)return s;
        transfer_passed|=1u<<i;show(0,MC_OK);
    }
    return MC_OK;
}
static mc_status load_sprites(mc_source *source,const mc_index *index,unsigned id) {
    mc_resource entry;mc_span sprites={0};
    mc_status s=mc_index_find(index,100+id-3,&entry);
    if(s==MC_OK)s=mc_cd_plan(&cd,entry.lba,(entry.bytes+2047)/2048);
    if(s==MC_OK)s=load(source,&entry,&sprites);
    if(s!=MC_OK)return s;
    s=mc_span_read(&arena,&sprites,0,stage,32);if(s!=MC_OK)return s;
    const uint8_t *h=(const uint8_t *)stage;
    uint32_t tiles=be32(h+16),off=be32(h+20);
    if(be32(h)!=0x54535033u || be32(h+4)!=3 || be32(h+8)!=entry.bytes ||
       off>entry.bytes || tiles>(entry.bytes-off)/1024 || (off&2047))return MC_RANGE;
    for(unsigned i=0;i<tiles && i<8;i++) {
        s=open_view(&sprites,off+i*1024);if(s!=MC_OK)return s;
        if(view.bytes<1024)return MC_RANGE;
        s=request(MC_COMM_MASTER,T_SPRITE,i,view.cached,0);if(s!=MC_OK)return s;
        s=close_view();if(s!=MC_OK)return s;
    }
    if(tiles)s=request(MC_COMM_MASTER,T_PRESENT,0,0,0);
    if(s==MC_OK)s=mc_span_free(&arena,&sprites);
    return s;
}
#endif
static void value(unsigned row,const char *label,uint32_t value) {vdp_puts(1,row,label);vdp_hex32(25,row,value);}
static const char *const modes[]={"ROM","SDRAM STREAM","CART DIRECT","CART SDRAM CACHE","MEGA-CD CART"};
static void show(unsigned terminal,mc_status status) {
    const struct tombi_p1b3_case *r=&tombi_p1b3_cases[selected_area>=2?selected_area-2:0][selected_mode];
    if(terminal && status==MC_OK) {
        frame_ticks=r->frames?r->total/r->frames:0;load_ticks=r->load;bank_leases=r->leases;
        bank_switches=r->switches;load_bank_switches=r->load_switches;cache_bytes=r->copied;
        cache_hits=r->hits;cache_misses=r->misses;submitted=r->submitted;pixel_count=r->pixels;render_ticks=r->render;
    }
    vdp_clear();vdp_puts(1,1,"TOMBI P1B3 NATIVE INTEGRATION");
    vdp_puts(1,3,hold?"HOLD / RESET REQUIRED":status?"FAIL / TERMINAL":terminal?"PASS / AUTO COMPLETE":"AUTO / RUNNING");
    vdp_puts(1,4,phase==10?"CD TRANSFER FIXTURE":modes[selected_mode]);
    value(5,"PHASE / STATUS",(phase<<16)|status);value(6,"RESOURCE ID",phase==10?transfer_id:selected_area);
    value(7,"INITIALIZED BYTES",boot_report.capacity.initialized_bytes);value(8,"FAILED BANK MASK",boot_report.scan.failed_mask);
    value(9,"ARENA PEAK BYTES",arena_peak);value(10,"BANK CHANGES / LEASES",(bank_switches<<16)|bank_leases);
    value(11,"LOAD FRT TICKS",load_ticks);value(12,"FRAME FRT TICKS",frame_ticks);
    value(13,"STREAM CACHE BYTES",cache_bytes);value(14,"SUBMITTED TRIANGLES",submitted);value(15,"PIXEL WRITES",pixel_count);
    value(16,"FRAMEBUFFER CRC",r->crc);
    uint32_t clock=(M8(0xA10001u)&0x40)?22801467u:23011360u;
    value(17,"FPS X100 NOMINAL",frame_ticks?(uint32_t)((uint64_t)clock*100/(128ull*frame_ticks)):0);
    value(18,"FRAME US NOMINAL",(uint32_t)((uint64_t)frame_ticks*128000000u/clock));
    value(19,"CACHE HITS / MISSES",(cache_hits<<16)|cache_misses);if(status)value(20,"CD ERROR / CLEANUP",(cd.error<<16)|load_report.cleanup);
    else value(20,"LOAD BANK CHANGES",load_bank_switches);
    if(status && cd.error) {value(21,"CD EXPECTED",cd.expected);value(22,"CD DETAIL",cd.detail);}
    else if(hold) {value(21,"COMM MASTER",COMM(0));value(22,"COMM SLAVE",COMM(4));}
    else {value(21,"MIN FRAME TICKS",r->min);value(22,"MAX FRAME TICKS",r->max);}
    value(23,"CPU DRAW SUM FRT",render_ticks);
    value(24,"RESTORED BYTES",restored_bytes);value(25,"RESTORE SLICES MASK",restored_mask);
    value(27,"CD FIXTURE PASS / SKIP",(transfer_passed<<16)|transfer_skipped);
    if(terminal) {
        tombi_p1b3_result=(struct tombi_p1b3_result){1,status,hold,phase,selected_area,selected_mode,
            boot_report.capacity.initialized_bytes,boot_report.scan.failed_mask,bank_leases,load_ticks,
            frame_ticks,cache_bytes,submitted,pixel_count,{0}};
        for(unsigned i=0;i<5;i++)tombi_p1b3_result.crc[i]=selected_area>=2?tombi_p1b3_cases[selected_area-2][i].crc:0;
    }
}
static mc_status run(void) {
    comm=(mc_comm){(volatile uint16_t *)(uintptr_t)0xA15120u,0x4000000u,pump,0,0};
    if(!ct1b_verified || !parked(0))return MC_BUSY;
    mc_status s=request(MC_COMM_BOTH,T_PARK,0,0,0);if(s!=MC_OK)return s;
    mc_backend backend;
    phase=1;s=mc_v1_resources_bind(&v1,&device,&backend,parked,0);if(s!=MC_OK)return s;
    underlying=backend;backend.map=select_bank;
    if((s=mc_v1_initialize(&v1.mapper))!=MC_OK || (s=reclaim(&v1.mapper))!=MC_OK){hold=1;return s;}
    s=tombi_ram_start(&device,&backend,T_ROM_BYTES,0,mc_v1_boot_sample,&v1.mapper,&boot_report);
    if(s!=MC_OK){hold=1;return s;}
    s=mc_arena_bind(&arena,&device);if(s!=MC_OK)return s;
    bus=(mc_bus){.ctx=&v1.mapper,.grant_sh2=grant,.reclaim_m68k=reclaim,.invalidate=invalidate};
    /* Opt-in restoring test BEFORE assets; no full-memory write scan at boot. */
    if(joy_poll()&BTN_A) {
        mc_span test;
        s=mc_span_alloc(&arena,boot_report.capacity.initialized_bytes,32,&test);
        if(s!=MC_OK)return s;
        const uint32_t wanted[]={2u*MC_BANK_BYTES+0x7f000u,8u*MC_BANK_BYTES};
        for(unsigned target=0;target<2;target++) {
            for(uint32_t off=0;off<test.bytes;) {
                mc_region part;s=mc_span_part(&arena,&test,off,&part);if(s!=MC_OK)return s;
                if(wanted[target]>=part.physical && wanted[target]-part.physical<part.bytes &&
                   part.bytes-(wanted[target]-part.physical)>=4096) {
                    s=mc_span_test(&arena,&test,off+wanted[target]-part.physical,4096,backup,&test_report);
                    if(test_report.dirty_bytes || test_report.restore!=MC_OK){hold=1;return MC_IO;}
                    if(s!=MC_OK)return s;
                    restored_bytes+=test_report.tested_bytes;restored_mask|=1u<<target;
                    break;
                }
                off+=part.bytes;
            }
        }
        s=mc_span_free(&arena,&test);if(s!=MC_OK)return s;
    }
    const mc_source rom={0,rom_begin,rom_take,rom_finish};
    uint32_t media,word;
    s=rom.begin(0,0,1);if(s==MC_OK)s=rom.take(0,index_sector,&media,&word);
    mc_index index;
    if(s==MC_OK)s=mc_index_open(&index,index_sector,T_INDEX_LBA,T_ROM_SECTORS);
    mc_resource entry;
    phase=2;if(s==MC_OK)s=mc_index_find(&index,1,&entry);
    if(s==MC_OK){entry.lba-=T_INDEX_LBA;s=load(&rom,&entry,&permanent);}
    if(s!=MC_OK)return s;
    permanent_crc=entry.crc;
    s=open_view(&permanent,0);if(s!=MC_OK)return s;
    if(view.bytes<512)return MC_RANGE;
    s=request(MC_COMM_MASTER,T_PALETTE,0,view.cached,0);if(s!=MC_OK)return s;
    s=close_view();if(s!=MC_OK)return s;
#ifdef TOMBI_CD
    phase=3;s=mc_cd_init(&cd,tombi_sub_image,T_SUB_BYTES,T_SUB_CRC);if(s!=MC_OK)return s;
    mc_source fixture_source;mc_cd_bind(&cd,&fixture_source);
    s=transfer_fixtures(&fixture_source,&index);if(s!=MC_OK)return s;
#endif
    for(unsigned id=2;id<T_SCENE_COUNT+2;id++) {
        selected_area=id;phase=4;s=mc_index_find(&index,id,&entry);if(s!=MC_OK)return s;
        mc_resource rom_entry=entry;rom_entry.lba-=T_INDEX_LBA;
        s=load(&rom,&rom_entry,&area);if(s!=MC_OK)return s;
        for(unsigned mode=0;mode<4;mode++) {
            selected_mode=mode;phase=5;s=render(&area,&entry,mode);show(0,s);if(s!=MC_OK)return s;
        }
        s=mc_span_free(&arena,&area);if(s!=MC_OK)return s;
#ifdef TOMBI_CD
        phase=6;mc_source source;mc_cd_bind(&cd,&source);
        /* Read and validate the on-disc index, not just the ROM's expected CRC. */
        s=read_cd_index(&source,&index);
        if(s==MC_OK)s=mc_index_find(&index,id,&entry);
        if(s==MC_OK)s=mc_cd_plan(&cd,entry.lba,(entry.bytes+2047)/2048);
        if(s==MC_OK)s=load(&source,&entry,&area);
        if(s!=MC_OK)return s;
        selected_mode=4;phase=7;s=render(&area,&entry,4);show(0,s);if(s!=MC_OK)return s;
        if(id>=3) {phase=9;s=load_sprites(&source,&index,id);if(s!=MC_OK)return s;}
        s=mc_span_free(&arena,&area);if(s!=MC_OK)return s;
#endif
        uint32_t crc;s=verify(&arena,&permanent,&crc);if(s!=MC_OK)return s;
        if(crc!=permanent_crc)return MC_IO;
    }
    phase=8;s=mc_span_free(&arena,&permanent);
#ifdef TOMBI_CD
    if(s==MC_OK)s=mc_cd_shutdown(&cd);
    if(cd.pending)hold=1;
#endif
    if(s==MC_OK)s=identity();
    if(s==MC_OK)s=grant(&v1.mapper);
    if(s!=MC_OK)hold=1;
    phase=255;return s;
}
void ct1_application(void) {
    __asm__ volatile("move.b #0x80,0xA15100.l" ::: "memory","cc");
    mc_status status=run();failed=status;
    /* No further mapping, shutdown or allocation on unknown ownership. */
    if(comm.hold || cd.pending || cd.error==MC_CD_OWNER)hold=1;
    show(1,status);
    if(status!=MC_OK || hold)for(;;)__asm__ volatile("nop");
    vdp_puts(1,26,"LEFT RIGHT RESULTS / UP DOWN AREA");
    unsigned previous=0;
    for(;;) {
        unsigned buttons=joy_poll(),pressed=buttons&~previous;previous=buttons;
        unsigned modes_count=4;
#ifdef TOMBI_CD
        modes_count=5;
#endif
        if(pressed&BTN_RIGHT)selected_mode=(selected_mode+1)%modes_count;
        if(pressed&BTN_LEFT)selected_mode=(selected_mode+modes_count-1)%modes_count;
        if(pressed&BTN_UP)selected_area=2+(selected_area-2+1)%T_SCENE_COUNT;
        if(pressed&BTN_DOWN)selected_area=2+(selected_area-2+T_SCENE_COUNT-1)%T_SCENE_COUNT;
        if(pressed&(BTN_RIGHT|BTN_LEFT|BTN_UP|BTN_DOWN)) {
            const struct tombi_p1b3_case *r=&tombi_p1b3_cases[selected_area-2][selected_mode];
            frame_ticks=r->frames?r->total/r->frames:0;load_ticks=r->load;bank_leases=r->leases;bank_switches=r->switches;load_bank_switches=r->load_switches;
            cache_bytes=r->copied;cache_hits=r->hits;cache_misses=r->misses;submitted=r->submitted;pixel_count=r->pixels;render_ticks=r->render;
            show(1,status);vdp_puts(1,26,"LEFT RIGHT RESULTS / UP DOWN AREA");
        }
    }
}
