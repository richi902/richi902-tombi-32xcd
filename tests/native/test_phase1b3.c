/* ASan/UBSan host model: actual ISO -> loader -> disjoint bank arena -> renderer.
 * No claim about native MMIO, timing, CD BIOS or electrical RAM behavior. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "integration.h"
#include "scene.h"
#include "protocol.h"
static uint8_t ram[MC_PHYSICAL_MAX],*disc;
static unsigned bank,disc_bytes,lba,sectors,pumps;
static mc_status map(void *ctx,unsigned b) {(void)ctx;bank=b;return MC_OK;}
static mc_status unmap(void *ctx) {(void)ctx;return MC_OK;}
static mc_status read_words(void *ctx,uint32_t off,uint16_t *d,uint32_t n) {(void)ctx;memcpy(d,ram+bank*MC_BANK_BYTES+off,n*2);return MC_OK;}
static mc_status write_words(void *ctx,uint32_t off,const uint16_t *s,uint32_t n) {(void)ctx;memcpy(ram+bank*MC_BANK_BYTES+off,s,n*2);return MC_OK;}
static mc_status sample(void *ctx,unsigned b,unsigned candidate,uint16_t words[2]) {(void)ctx;(void)candidate;words[0]=0x100+b;words[1]=0x200+b;return MC_OK;}
static mc_status begin(void *ctx,uint32_t at,unsigned n) {(void)ctx;if(at>=disc_bytes/2048 || n>disc_bytes/2048-at)return MC_RANGE;lba=at;sectors=n;return MC_OK;}
static mc_status take(void *ctx,uint16_t *dst,uint32_t *media,uint32_t *word) {(void)ctx;memcpy(dst,disc+lba*2048,sectors*2048);sectors=0;*media=*word=0;return MC_OK;}
static mc_status finish(void *ctx) {(void)ctx;sectors=0;return MC_OK;}
static uint32_t ticks(void *ctx) {(void)ctx;return pumps++;}
static void pump(void) {pumps++;}
static uint32_t be32(const uint8_t *p) {return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];}
static mc_status verify(void *ctx,const mc_span *s,uint32_t *crc) {return tombi_ram_crc_pumped(ctx,s,crc,pump);}
static uint32_t draw_scene(uint8_t *data,unsigned kind) {
    Texture textures[128];Scene scene;Camera camera;
    unsigned prefix=be32(data+20),count=be32(data+12),written=0;
    uint8_t framebuffer[320*224]={0};DrawTriangle triangles[512];
    assert(tombi_scene_decode(&scene,textures,data,prefix));r_camera(&camera,&scene,0);
    RenderTarget target={framebuffer,320,256,224,0,224,1,1,textures,scene.texture_count,&r_profiles[1],0,0};
    for(unsigned at=0;at<count;) {
        unsigned n=count-at;if(n>T_BATCH)n=T_BATCH;
        scene.count=n;scene.triangles=(Resource){kind,data+prefix+at*32,n*32,0,1,RES_VIEW_ACTIVE};
        DrawList list={triangles,0,512,{0},0,0,0};RenderStats stats;
        r_prepare_strided(&list,&scene,&camera,&r_profiles[1],0,1,n,32);
        assert(!list.error);r_raster(&list,&target,&stats);written+=stats.pixels;at+=n;
    }
    assert(written);
    return ~mc_crc32_update(UINT32_MAX,framebuffer,sizeof framebuffer);
}
int main(int argc,char **argv) {
    assert(argc==2);FILE *f=fopen(argv[1],"rb");assert(f);assert(fseek(f,0,SEEK_END)==0);long size=ftell(f);assert(size>0 && size<32*1024*1024);
    disc_bytes=(unsigned)size;disc=malloc(disc_bytes);assert(disc);rewind(f);
    assert(fread(disc,1,disc_bytes,f)==disc_bytes);fclose(f);
    mc_backend backend={0,map,unmap,read_words,write_words,0};mc_device d={0};mc_boot_report report;mc_arena a={0};
    assert(tombi_ram_start(&d,&backend,0x100000,0,sample,0,&report)==MC_OK);
    assert(report.configured_mask==0xfffc && report.capacity.initialized_mask==0xfffc);
    assert(report.capacity.initialized_bytes==7*1024*1024 && (report.capacity.initialized_mask&(1u<<4)));
    assert(tombi_ram_start(&d,&backend,0x102000,0,sample,0,&report)==MC_OK);
    assert(report.capacity.initialized_bytes==0x6fe000);
    assert(tombi_ram_start(&d,&backend,0x100000,0x10,sample,0,&report)==MC_OK);
    assert(report.capacity.initialized_bytes==0x680000);
    assert(tombi_ram_start(&d,&backend,0x100000,0,sample,0,&report)==MC_OK);
    assert(mc_arena_bind(&a,&d)==MC_OK);
    mc_span all;uint16_t backup[128];mc_test_report tr;
    memset(ram,0xa5,sizeof ram);assert(mc_span_alloc(&a,report.capacity.initialized_bytes,32,&all)==MC_OK);
    assert(mc_span_test(&a,&all,0x7f000,4096,backup,&tr)==MC_OK && tr.tested_bytes==4096 && !tr.dirty_bytes);
    assert(mc_span_test(&a,&all,6*MC_BANK_BYTES,4096,backup,&tr)==MC_OK);
    for(unsigned at=0;at<sizeof ram;at++)assert(ram[at]==0xa5);
    assert(mc_span_free(&a,&all)==MC_OK);
    mc_index index;assert(mc_index_open(&index,disc+32*2048,32,(disc_bytes/2048)-32)==MC_OK);
    mc_resource entry;mc_span permanent,area;mc_load_report lr;uint16_t stage[2048];
    const mc_source source={0,begin,take,finish};
    assert(mc_index_find(&index,1,&entry)==MC_OK);
    assert(mc_resource_load(&a,&source,&entry,stage,2,ticks,0,verify,&a,&permanent,&lr)==MC_OK);
    uint32_t baseline=0;

    for(unsigned item=1;item<index.count;item++) {
        unsigned id=be32(index.entries+item*32);
        assert(mc_index_find(&index,id,&entry)==MC_OK);
        unsigned before=a.used;
        assert(mc_resource_load(&a,&source,&entry,stage,2,ticks,0,verify,&a,&area,&lr)==MC_OK);
        assert(lr.actual==entry.crc && lr.cleanup==MC_OK);
        assert(mc_span_free(&a,&permanent)!=MC_OK); /* Lifetime enforcement. */
        uint8_t *data=malloc(entry.bytes);assert(data);
        assert(mc_span_read(&a,&area,0,(uint16_t *)data,entry.bytes)==MC_OK);
        if(entry.type==1) {
            /* Target wire is big endian; normalize records for the host ABI. */
            unsigned start=be32(data+20),count=be32(data+12);
            for(unsigned i=0;i<count;i++) {
                uint8_t *record=data+start+32*i;ModelTriangle t;
                for(unsigned j=0;j<3;j++) {
                    const uint8_t *v=record+8*j;
                    t.v[j]=(ModelVertex){(int16_t)((v[0]<<8)|v[1]),(int16_t)((v[2]<<8)|v[3]),
                        (int16_t)((v[4]<<8)|v[5]),v[6],v[7]};
                }
                t.texture=(record[24]<<8)|record[25];t.color=record[26];t.light=record[27];
                memcpy(record,&t,sizeof t);
            }
            baseline=draw_scene(data,RES_ROM);
            for(unsigned k=RES_SDRAM;k<=RES_CART_RAM;k++)assert(draw_scene(data,k)==baseline);
            unsigned prefix=be32(data+20);Texture tex[128];Scene s;
            data[4]=1;assert(!tombi_scene_decode(&s,tex,data,prefix));data[4]=0;
            assert(!tombi_scene_decode(&s,tex,data,prefix-1));
        }
        free(data);assert(mc_span_free(&a,&area)==MC_OK && a.used==before);
        entry.crc^=1;mc_span candidate={0};
        assert(mc_resource_load(&a,&source,&entry,stage,2,ticks,0,verify,&a,&candidate,&lr)==MC_IO);
        assert(!candidate.owner && lr.cleanup==MC_OK && a.used==before);
    }
    assert(mc_span_free(&a,&permanent)==MC_OK && !a.used);
    printf("P1B3 HOST pipeline/CRC/render/lifetimes/restore PASS framebuffer=%08x pumps=%u\n",baseline,pumps);
    free(disc);return 0;
}
