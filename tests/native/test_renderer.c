#include "renderer.h"
#include "diagnostic.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static DrawTriangle workspace[R_MAX_TRIANGLES],other[R_MAX_TRIANGLES];
static uint8_t screen[320*224+32],reference[320*224+32],cache_data[R_CACHE_BYTES];
static void resource_tests(void) {
    uint8_t bytes[64]={0};const void *ptr;uint8_t dst[64];Resource copy;
    Resource r={RES_ROM,bytes,sizeof(bytes),16,1,2};ResCache cache={cache_data,sizeof(cache_data),0,0,0};
    assert(res_map(&r,0,16,&ptr)==RES_OK);
    assert(res_map(&r,15,2,&ptr)==RES_BOUNDS && !ptr);
    assert(res_read(&r,15,dst,2)==RES_OK);
    assert(res_map(&r,64,1,&ptr)==RES_BOUNDS);
    assert(res_read(&r,0xffffffff,dst,2)==RES_BOUNDS);
    r.alignment=4;assert(res_map(&r,1,4,&ptr)==RES_ALIGNMENT);
    r.alignment=1;
    assert(res_cache_load(&cache,&r,&copy)==RES_OK && copy.kind==RES_SDRAM);
    assert(copy.size==r.size && !memcmp(copy.base,r.base,r.size));
    r.kind=RES_MEGACD;assert(res_read(&r,0,dst,1)==RES_UNAVAILABLE);
    r.kind=RES_CART_RAM;assert(res_map(&r,0,1,&ptr)==RES_UNAVAILABLE);
    for(unsigned i=0;i<2000;i++) {
        res_cache_reset(&cache);r.kind=RES_ROM;
        assert(res_cache_load(&cache,&r,&copy)==RES_OK && cache.used==64);
    }
    cache.used=cache.size;assert(res_cache_load(&cache,&r,&copy)==RES_FULL);
    cache.used=UINT32_MAX;assert(res_cache_load(&cache,&r,&copy)==RES_FULL);
}
static ModelTriangle face(int16_t z) {
    ModelTriangle m={{{-20,-20,z,0,0},{-20,20,z,0,15},{20,-20,z,15,0}},0,252,255};return m;
}
static void clipping_tests(void) {
    ModelTriangle tri=face(64);Scene s={"test",{RES_SDRAM,(uint8_t*)&tri,sizeof(tri),0,1,0},1,0,0,{0,0,0},64};
    Camera c={0,0,0,{16384,0,0,0,16384,0,0,0,16384},16,1000};
    DrawList l={workspace,0,R_MAX_TRIANGLES,{0},0,0,0};
    r_prepare(&l,&s,&c,&r_profiles[0],0,1,1);assert(l.count==1 && !l.error);
    tri.v[0].z=4;r_prepare(&l,&s,&c,&r_profiles[0],0,1,1);assert(l.count>=1 && l.stats.clipped);
    for(unsigned plane=0;plane<6;plane++) {
        tri=face(64);
        for(unsigned j=0;j<3;j++) {
            if(plane==0)tri.v[j].z=1;
            if(plane==1)tri.v[j].z=2000;
            if(plane==2)tri.v[j].x=-2000;
            if(plane==3)tri.v[j].x=2000;
            if(plane==4)tri.v[j].y=-2000;
            if(plane==5)tri.v[j].y=2000;
        }
        r_prepare(&l,&s,&c,&r_profiles[0],0,1,1);assert(!l.count && l.stats.culled);
    }
    tri=face(64);ModelVertex tmp=tri.v[1];tri.v[1]=tri.v[2];tri.v[2]=tmp;
    r_prepare(&l,&s,&c,&r_profiles[0],0,1,1);assert(!l.count);
    tri=face(64);l.capacity=0;r_prepare(&l,&s,&c,&r_profiles[0],0,1,1);assert(l.error && !l.count);
}
static void texture_tests(void) {
    uint8_t packed[]={0x21,0x03};Texture t={{RES_ROM,packed,2,0,1,0},2,2,4,{0,252,31,224}};
    assert(r_sample(&t,0,0,&r_profiles[0])==252);
    assert(r_sample(&t,1,0,&r_profiles[0])==31);
    assert(r_sample(&t,0,1,&r_profiles[0])==224);
    assert(r_sample(&t,1,1,&r_profiles[0])==0);
    assert(r_sample(&t,0,0,&r_profiles[3])==252);
    memset(screen,0x55,sizeof(screen));RenderStats stats={0};
    RenderTarget target={screen,320,320,224,0,224,1,1,&t,1,&r_profiles[0],0,0};
    assert(r_sprite(&target,&t,0,0,2,2,&stats));assert(stats.pixels==3);
    assert(screen[321]==0x55 && screen[0]==252 && screen[1]==31);
    assert(r_sprite(&target,&t,-1,-1,2,2,&stats));
    assert(!r_sprite(&target,&t,0,0,2000,2,&stats));
    for(unsigned i=320*224;i<sizeof(screen);i++)assert(screen[i]==0x55);
}
static void ppm(const char *dir,unsigned scene,unsigned profile) {
    char name[1024];snprintf(name,sizeof(name),"%s/scene%u-profile%u.ppm",dir,scene,profile);
    FILE *f=fopen(name,"wb");assert(f);fprintf(f,"P6\n320 224\n255\n");
    for(unsigned i=0;i<320*224;i++) {
        unsigned q=screen[i];uint8_t rgb[3]={(q>>5)*255/7,((q>>2)&7)*255/7,(q&3)*255/3};
        fwrite(rgb,1,3,f);
    }fclose(f);
}
static void scene_tests(const char *preview) {
    for(unsigned si=0;si<scene_count;si++)for(unsigned profile=0;profile<4;profile++) {
        Scene s=scenes[si];Camera camera;DrawList l={workspace,0,R_MAX_TRIANGLES,{0},0,0,0};RenderStats stats;
        Texture cached[R_MAX_TEXTURES];ResCache cache={cache_data,sizeof(cache_data),0,0,0};
        const Profile *p=&r_profiles[profile];
        RenderTarget target={screen,320,p->width,p->height,0,p->height,1,1,s.textures,s.texture_count,p,0,0};
        r_camera(&camera,&s,0);r_prepare(&l,&s,&camera,p,0,1,s.count>1000?1000:s.count);
        assert(!l.error && l.count && l.stats.transformed);
        r_sort(&l);for(unsigned i=1;i<l.count;i++)assert(l.triangles[i-1].depth>=l.triangles[i].depth);
        memset(screen,0,sizeof(screen));r_raster(&l,&target,&stats);assert(stats.pixels>0);
        if(preview)ppm(preview,si,profile);
        memcpy(reference,screen,sizeof(screen));
        memset(screen,0,sizeof(screen));target.y_end=p->height/2;r_raster(&l,&target,&stats);
        target.y_first=p->height/2;target.y_end=p->height;r_raster(&l,&target,&stats);
        assert(!memcmp(reference,screen,sizeof(screen)));
        for(unsigned i=0;i<s.texture_count;i++){cached[i]=s.textures[i];assert(!res_cache_load(&cache,&s.textures[i].pixels,&cached[i].pixels));}
        target.y_first=0;target.texture=cached;memset(screen,0,sizeof(screen));r_raster(&l,&target,&stats);
        assert(!memcmp(reference,screen,sizeof(screen)));
        /* Simulate the transform split without introducing host timing claims. */
        DrawList b={other,0,R_MAX_TRIANGLES,{0},0,0,0};
        r_prepare(&l,&s,&camera,p,0,2,s.count>1000?1000:s.count);
        r_prepare(&b,&s,&camera,p,1,2,s.count>1000?1000:s.count);
        assert(!l.error && !b.error && l.count+b.count<=R_MAX_TRIANGLES);
        for(unsigned i=0;i<b.count;i++)l.triangles[l.count+i]=b.triangles[i];
        l.count+=b.count;r_sort(&l);memset(screen,0,sizeof(screen));r_raster(&l,&target,&stats);
        assert(!memcmp(reference,screen,sizeof(screen)));
        printf("scene=%u profile=%u triangles=%u pixel_writes=%u\n",si,profile,l.count,stats.pixels);
    }
}
int main(int argc,char **argv) {
    resource_tests();clipping_tests();texture_tests();scene_tests(argc>1?argv[1]:0);
    for(unsigned n=0;n<BENCH_CASES;n++) {
        BenchConfig c=bench_config(n);assert(c.profile<4 && c.load<6 && c.mode<3 && c.work<5 && c.source<2 && c.overdraw<2);
    }
    BenchResult r={0};assert(!bench_fps100(&r));r.frames=8;r.vblanks=16;assert(bench_fps100(&r)==2500);
    puts("native renderer tests PASS");return 0;
}
