#include "platform.h"
#include "diagnostic.h"
#ifndef TOMBI_AUTO_BENCH
#define TOMBI_AUTO_BENCH 0
#endif
#if TOMBI_AUTO_BENCH
volatile uint32_t tombi_auto_complete;
#endif
typedef struct {
    volatile uint32_t sequence,done,command,ready;
    DrawTriangle triangles[R_MAX_TRIANGLES];
    uint32_t workspace_guard;
    DrawList lists[2]; RenderStats raster[2];
    RenderTarget target[2]; Camera camera; Scene scene;
    Texture textures[R_MAX_TEXTURES];
    uint8_t cache_data[R_CACHE_BYTES]; uint32_t cache_guard; ResCache cache;
    BenchResult results[BENCH_CASES];
    uint32_t worker_ticks,worker_transform;
    uint16_t profile,limit;
} Shared;
static Shared storage __attribute__((aligned(16)));
static volatile uint32_t *guard(unsigned address) {return (volatile uint32_t *)(uintptr_t)address;}
static void check_guards(Shared *g) {
    unsigned i;
    if(g->cache_guard!=0x13572468 || g->workspace_guard!=0x24681357)fatal(20);
    for(i=0;i<16;i++)if(guard(0x26038000)[i]!=0x5354414b || guard(0x2603c000)[i]!=0x5354414b)fatal(21);
}
static void wait_slave(Shared *g,Timer *tm) {
    uint32_t begin=vblanks(),spins=100000000;
    while(g->done!=g->sequence) {timer_read(tm);if(vblanks()-begin>500 || !--spins)fatal(22);}
    __asm__ volatile("" ::: "memory");
}
static void dispatch(Shared *g,unsigned command) {
    g->command=command;__asm__ volatile("" ::: "memory");++g->sequence;
}
void s_main(void) {
    Shared *g=UNCACHED(&storage);uint32_t previous=0;Timer tm;
    stack_mark(1);timer_init(&tm);g->ready=0x534c4156;
    for(;;) {
        uint32_t seq=g->sequence;
        if(seq==previous) {unsigned j;for(j=0;j<128;j++)__asm__ volatile("nop");continue;}
        __asm__ volatile("" ::: "memory");
        if(g->command==1) {
            uint32_t begin=timer_read(&tm);
            RenderTarget target=g->target[1];
            target.heartbeat=timer_heartbeat;target.heartbeat_context=&tm;
            r_raster(&g->lists[0],&target,&g->raster[1]);
            g->worker_ticks=timer_read(&tm)-begin;
        }else if(g->command==2) {
            uint32_t begin=timer_read(&tm);
            g->lists[1].heartbeat=timer_heartbeat;g->lists[1].heartbeat_context=&tm;
            r_prepare(&g->lists[1],&g->scene,&g->camera,&r_profiles[g->profile],1,2,g->limit);
            g->worker_transform=timer_read(&tm)-begin;
        }
        previous=seq;__asm__ volatile("" ::: "memory");g->done=seq;
    }
}
static void load_scene(Shared *g,unsigned scene,unsigned source) {
    unsigned i;
    /* Only called while worker is idle; handles are frame-scoped, never retained. */
    res_cache_reset(&g->cache);g->scene=scenes[scene];
    if(g->scene.texture_count>R_MAX_TEXTURES)fatal(23);
    for(i=0;i<g->scene.texture_count;i++) {
        g->textures[i]=g->scene.textures[i];
        if(source && res_cache_load(&g->cache,&g->scene.textures[i].pixels,&g->textures[i].pixels))fatal(24);
    }
    g->scene.textures=g->textures;
}
static void add_stats(RenderStats *a,const RenderStats *b) {
    a->transformed+=b->transformed;a->submitted+=b->submitted;a->culled+=b->culled;
    a->clipped+=b->clipped;a->drawn+=b->drawn;a->pixels+=b->pixels;a->texture_switches+=b->texture_switches;
}
static void render_frame(Shared *g,BenchConfig c,Camera *camera,Timer *tm,BenchResult *r) {
    const Profile *p=&r_profiles[c.profile];uint32_t begin,vb,t0,prep,rast,wait=0;unsigned i;
    RenderStats stats={0};DrawList *l=&g->lists[0];
    begin=timer_read(tm);vb=vblanks();video_clear();timer_read(tm);
    g->profile=c.profile;g->limit=polygon_loads[c.load];g->camera=*camera;
    g->target[0]=(RenderTarget){(uint8_t*)0x24000200+(224-p->height)/2*320+(320-p->width)/2,
        320,p->width,p->height,0,p->height,1,c.work!=0 && c.work!=5,g->textures,g->scene.texture_count,p,timer_heartbeat,tm};
    /* Worker timer must refer to its own stack, supplied inside the worker. */
    g->target[1]=g->target[0];g->target[1].heartbeat=0;g->target[1].heartbeat_context=0;
    l->triangles=g->triangles;l->capacity=R_MAX_TRIANGLES;l->count=0;l->stats=(RenderStats){0};
    l->heartbeat=timer_heartbeat;l->heartbeat_context=tm;
    t0=timer_read(tm);
    if(c.work!=3) {
        if(c.mode==2) {
            l->capacity=R_MAX_TRIANGLES/2;
            g->lists[1].triangles=g->triangles+R_MAX_TRIANGLES/2;g->lists[1].capacity=R_MAX_TRIANGLES/2;
            dispatch(g,2);
            r_prepare(l,&g->scene,camera,p,0,2,g->limit);
            {uint32_t w=timer_read(tm);wait_slave(g,tm);wait+=timer_read(tm)-w;}
            if(g->lists[1].error)fatal(25);
            for(i=0;i<g->lists[1].count;i++)g->triangles[l->count+i]=g->lists[1].triangles[i];
            l->count+=g->lists[1].count;add_stats(&l->stats,&g->lists[1].stats);
        }else r_prepare(l,&g->scene,camera,p,0,1,g->limit);
        if(l->error)fatal(26);
        if(c.work==1)for(i=0;i<l->count;i++)g->triangles[i].texture=0;
        r_sort(l);
    }
    prep=timer_read(tm)-t0;
    t0=timer_read(tm);
    if(c.mode==1) {
        g->target[0].y_end=p->height/2;g->target[1].y_first=p->height/2;
        dispatch(g,1);
    }
    r_raster(l,&g->target[0],&stats);
    if(c.mode==1) {
        uint32_t w=timer_read(tm);wait_slave(g,tm);wait+=timer_read(tm)-w;
        add_stats(&stats,&g->raster[1]);
    }
    if(c.work==3 || c.work==4 || c.work==5) {
        RenderTarget full=g->target[0];full.y_first=0;full.y_end=p->height;
        for(i=0;i<g->limit;i++) {
            unsigned x=(i%20)*12,y=(i/20%12)*12;
            if(c.overdraw) {x=p->width/2;y=p->height/2;}
            r_sprite(&full,&g->textures[g->scene.texture_count-1],x,y,16,16,&stats);
            timer_read(tm);
        }
    }
    rast=timer_read(tm)-t0;video_flip();check_guards(g);
    {uint32_t interval=vblanks()-vb;
    r->vblanks+=interval;
    if(!r->frames || interval<r->min_vblanks)r->min_vblanks=interval;
    if(interval>r->max_vblanks)r->max_vblanks=interval;}
    r->frame_ticks+=timer_read(tm)-begin;
    r->transform_ticks+=prep;r->raster_ticks+=rast;r->sync_ticks+=wait;
    r->vertices+=l->stats.transformed;r->polygons+=l->count;r->pixels+=stats.pixels;
    r->texture_switches+=stats.texture_switches;++r->frames;r->cache_peak=g->cache.high_water;
}
static void display(BenchConfig c,unsigned scene,const BenchResult *r,unsigned auto_case,unsigned results_page,unsigned detailed) {
    text(0,TOMBI_AUTO_BENCH?"TOMBI P1B3 BASE DIAGNOSTIC":"TOMBI PHASE 1B DIAGNOSTIC");text(1,scenes[scene].name);
    text(2,r_profiles[c.profile].name);text_number(3,"POLYGON LOAD ",polygon_loads[c.load]);
    text(4,c.mode==0?"SINGLE SH2":c.mode==1?"DUAL TOP BOTTOM RASTER":"DUAL TRANSFORM SINGLE RASTER");
    text(5,c.source?"TEXTURES SDRAM":"TEXTURES ROM");
    text(6,c.work==0?"FLAT":c.work==1?"TEXTURED ONE MATERIAL":c.work==2?"TEXTURED MANY MATERIALS":c.work==3?"SPRITES ONLY":c.work==4?"POLYGONS AND SPRITES":"FLAT AND SPRITES");
    text_number(7,"FPS X100 ",bench_fps100(r));
    if(!detailed) {
        text(26,"MODE MENU B DETAILS Y PAUSE");text(27,"START COMPACT BENCH DPAD CAMERA");return;
    }
    text_number(8,"VBLANKS ",r->vblanks);
    text_number(9,"FRAMES ",r->frames);text_number(10,"FRAME FRT TICKS ",r->frame_ticks);
    text_number(11,"TRANSFORM SORT TICKS ",r->transform_ticks);text_number(12,"RASTER TICKS ",r->raster_ticks);
    text_number(13,"SYNC WAIT TICKS ",r->sync_ticks);text_number(14,"VERTEX CORNERS ",r->vertices);
    text_number(15,"DRAW CALLS ACROSS CPUS ",r->polygons);text_number(16,"PIXEL WRITES ",r->pixels);
    text_number(17,"TEXTURE SWITCHES ",r->texture_switches);text_number(18,"CACHE HIGH WATER BYTES ",r->cache_peak);
    text_number(19,"OVERDRAW MULTIPLIER ",c.overdraw?4:1);
    if(results_page) {
        text(20,"AUTO COMPLETE RESULTS FROZEN");text_number(21,"CASE ",auto_case);
        text(22,"LEFT RIGHT PAGE   START EXIT");
    }else {
        text_number(20,"AUTO CASE ",auto_case);
        text(21,"MODE MENU   DPAD CAMERA");text(22,"START COMPACT BENCH   Y PAUSE");
    }
    text(23,"RAW FRT CPU DIV128  BUS WAIT UNKNOWN");
    text_number(24,"MASTER STACK PEAK ",stack_highwater(0));
    text_number(25,"SLAVE STACK PEAK ",stack_highwater(1));
    text_number(26,"MIN FRAME VBLANKS ",r->min_vblanks);
    text_number(27,"MAX FRAME VBLANKS ",r->max_vblanks);
}
void m_main(void) {
    Shared *g=UNCACHED(&storage);Timer tm;Camera camera;BenchConfig c={0,0,0,0,2,0};
    BenchResult latest={0};unsigned scene=0,source_old=9,scene_old=999,menu=0,item=0;
    unsigned automatic=TOMBI_AUTO_BENCH,case_id=0,step=0,result=0,paused=0,oldpad=0,detailed=TOMBI_AUTO_BENCH;int16_t yaw=0;
    uint32_t first;unsigned i;
    stack_mark(0);bench_vblank_hz=platform_vblank_hz();timer_init(&tm);
    for(i=0;i<16;i++){guard(0x26038000)[i]=0x5354414b;guard(0x2603c000)[i]=0x5354414b;}
    /* stacks: master 0x06038040..0x0603c000, slave 0x0603c040..0x06040000 */
    g->cache_guard=0x13572468;g->workspace_guard=0x24681357;
    g->cache=(ResCache){g->cache_data,sizeof(g->cache_data),0,0,0};
    video_init();first=vblanks();
    while(g->ready!=0x534c4156)if(vblanks()-first>100)fatal(27);
    /* 200 scene/cache reloads at boot, no worker task outstanding. */
    for(i=0;i<200;i++){load_scene(g,i%scene_count,i&1);check_guards(g);timer_read(&tm);}
    for(;;) {
        unsigned pad=pad_read(),pressed=pad&~oldpad;oldpad=pad;
        if(result) {
            if(pressed&PAD_RIGHT)case_id=(case_id+1)%BENCH_CASES;
            if(pressed&PAD_LEFT)case_id=(case_id+BENCH_CASES-1)%BENCH_CASES;
            if(pressed&PAD_START){result=0;automatic=0;source_old=9;scene_old=999;pressed&=~PAD_START;for(i=8;i<28;i++)text(i,"");}
            else {display(bench_compact_config(case_id),scene,&g->results[case_id],case_id,1,1);continue;}
        }
        if(pressed&PAD_START){automatic=1;case_id=0;step=0;menu=0;paused=0;}
        if(!automatic && (pressed&PAD_MODE)) {menu^=1;if(!menu){text(21,"");text(22,"");}}
        if(!automatic && (pressed&PAD_Y))paused^=1;
        if(!automatic && (pressed&PAD_B)) {detailed^=1;for(i=8;i<28;i++)text(i,"");}
        if(menu && !automatic) {
            if(pressed&PAD_DOWN)item=(item+1)%8;
            if(pressed&PAD_UP)item=(item+7)%8;
            if(pressed&(PAD_A|PAD_RIGHT|PAD_C|PAD_LEFT)) {
                switch(item) {
                case 0:c.profile=(c.profile+1)%4;break;
                case 1:scene=(scene+1)%scene_count;break;
                case 2:c.load=(c.load+1)%6;break;
                case 3:c.work=(c.work+1)%6;break;
                case 4:c.mode=(c.mode+1)%3;break;
                case 5:c.source^=1;break;
                case 6:c.overdraw^=1;break;
                case 7:yaw=0;scene_old=999;break;
                }
            }
        }
        if(automatic)c=bench_compact_config(case_id);
        if(scene!=scene_old || c.source!=source_old || (automatic && !step)) {
            load_scene(g,scene,c.source);scene_old=scene;source_old=c.source;
            r_camera(&camera,&g->scene,0);latest=(BenchResult){0};
        }
        /* Concentrated source subset makes repeated overdraw explicit. */
        g->scene.count=scenes[scene].count/(c.overdraw?4:1);
        if(!g->scene.count)g->scene.count=1;
        if(!menu && !automatic) {
            if(pad&PAD_LEFT)camera.x-=2048;
            if(pad&PAD_RIGHT)camera.x+=2048;
            if(pad&PAD_UP)camera.z+=2048;
            if(pad&PAD_DOWN)camera.z-=2048;
            if(pad&(PAD_X|PAD_Z)) {
                int32_t x=camera.x,y=camera.y,z=camera.z;
                yaw+=(pad&PAD_X)?-256:256;r_camera(&camera,&g->scene,yaw);
                camera.x=x;camera.y=y;camera.z=z;
            }
        }
        if(automatic) {
            BenchResult frame={0};render_frame(g,c,&camera,&tm,&frame);
            if(step==2)g->results[case_id]=(BenchResult){0};
            if(step>=2) {
                BenchResult *dst=&g->results[case_id];
                dst->vblanks+=frame.vblanks;dst->frame_ticks+=frame.frame_ticks;
                dst->transform_ticks+=frame.transform_ticks;dst->raster_ticks+=frame.raster_ticks;
                dst->sync_ticks+=frame.sync_ticks;dst->vertices+=frame.vertices;
                dst->polygons+=frame.polygons;dst->pixels+=frame.pixels;dst->texture_switches+=frame.texture_switches;
                if(!dst->frames || frame.min_vblanks<dst->min_vblanks)dst->min_vblanks=frame.min_vblanks;
                if(frame.max_vblanks>dst->max_vblanks)dst->max_vblanks=frame.max_vblanks;
                ++dst->frames;dst->cache_peak=frame.cache_peak;
            }
            if(++step==10) {
                display(c,scene,&g->results[case_id],case_id,0,1);step=0;
                if(++case_id==BENCH_CASES){
                    case_id=0;result=1;automatic=0;video_clear();video_flip();
#if TOMBI_AUTO_BENCH
                    *(volatile uint32_t *)UNCACHED(&tombi_auto_complete)=1;
#endif
                }
            }
        }else {
            if(!paused){latest=(BenchResult){0};render_frame(g,c,&camera,&tm,&latest);}
            display(c,scene,&latest,0,0,detailed);
            if(menu){text(21,"MENU DPAD SELECT A CHANGE MODE CLOSE");text_number(22,"SETTING ",item);}
        }
    }
}
