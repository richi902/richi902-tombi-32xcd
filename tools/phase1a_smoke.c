/* Optional libretro boot/input smoke test. Never a real-hardware benchmark.
   Build against a separately obtained libretro.h and PicoDrive core. */
#include "libretro.h"
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <stdarg.h>
static unsigned frame,format=RETRO_PIXEL_FORMAT_0RGB1555;
static uint8_t rgb[640*480*3];static unsigned width,height;
static const char *output;
static struct retro_memory_map maps;
static struct retro_memory_descriptor descriptors[32];
static void logger(enum retro_log_level level,const char *fmt,...) {
    (void)level;va_list ap;va_start(ap,fmt);vfprintf(stderr,fmt,ap);va_end(ap);
}
static bool environment(unsigned cmd,void *data) {
    switch(cmd) {
    case RETRO_ENVIRONMENT_GET_LOG_INTERFACE:((struct retro_log_callback*)data)->log=logger;return true;
    case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:*(const char**)data="/tmp";return true;
    case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:format=*(unsigned*)data;return true;
    case RETRO_ENVIRONMENT_GET_VARIABLE: {
        struct retro_variable *v=data;
        if(!strcmp(v->key,"picodrive_region"))v->value="Europe";
        else if(!strcmp(v->key,"picodrive_input1"))v->value="6 button pad";
        else v->value=0;
        return v->value!=0;
    }
    case RETRO_ENVIRONMENT_SET_MEMORY_MAPS:
        maps=*(struct retro_memory_map*)data;
        if(maps.num_descriptors>32)return false;
        memcpy(descriptors,maps.descriptors,maps.num_descriptors*sizeof(descriptors[0]));maps.descriptors=descriptors;
        return true;
    case RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE:*(bool*)data=false;return true;
    case RETRO_ENVIRONMENT_GET_CAN_DUPE:*(bool*)data=true;return true;
    case RETRO_ENVIRONMENT_SET_VARIABLES:case RETRO_ENVIRONMENT_SET_CORE_OPTIONS:case RETRO_ENVIRONMENT_SET_CORE_OPTIONS_INTL:
    case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS:case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:return true;
    default:return false;
    }
}
static void video(const void *data,unsigned w,unsigned h,size_t pitch) {
    if(!data || w>640 || h>480)return;
    width=w;height=h;
    for(unsigned y=0;y<h;y++)for(unsigned x=0;x<w;x++) {
        unsigned r,g,b;
        if(format==RETRO_PIXEL_FORMAT_XRGB8888) {
            uint32_t q=((const uint32_t*)((const uint8_t*)data+y*pitch))[x];r=(q>>16)&255;g=(q>>8)&255;b=q&255;
        }else {
            uint16_t q=((const uint16_t*)((const uint8_t*)data+y*pitch))[x];
            b=(q&31)*255/31;
            if(format==RETRO_PIXEL_FORMAT_RGB565){r=(q>>11)*255/31;g=((q>>5)&63)*255/63;}
            else {r=((q>>10)&31)*255/31;g=((q>>5)&31)*255/31;}
        }
        unsigned off=(y*w+x)*3;rgb[off]=r;rgb[off+1]=g;rgb[off+2]=b;
    }
}
static size_t audio(const int16_t *d,size_t n) {(void)d;return n;}
static void audio_one(int16_t l,int16_t r) {(void)l;(void)r;}
static void poll(void) {}
static int16_t input(unsigned port,unsigned device,unsigned index,unsigned id) {
    (void)device;(void)index;
    if(port)return 0;
    /* A caller can inject one libretro button for six video frames. */
    const char *button=getenv("SMOKE_BUTTON"),*at=getenv("SMOKE_BUTTON_FRAME");
    const char *hold_env=getenv("SMOKE_HOLD");unsigned hold=hold_env?(unsigned)atoi(hold_env):60;
    const char *script=getenv("SMOKE_INPUT");
    while(script && *script) {
        unsigned when,key;
        if(sscanf(script,"%u:%u",&when,&key)==2 && frame>=when && frame<when+hold && id==key)return 1;
        script=strchr(script,',');if(script)script++;
    }
    unsigned begin=at?(unsigned)atoi(at):500;
    return button && id==(unsigned)atoi(button) && frame>=begin && frame<begin+hold;
}
int main(int argc,char **argv) {
    if(argc!=4){fprintf(stderr,"usage: smoke rom.32x video_frames output_prefix\n");return 2;}
    output=argv[3];retro_set_environment(environment);retro_set_video_refresh(video);
    retro_set_audio_sample(audio_one);retro_set_audio_sample_batch(audio);
    retro_set_input_poll(poll);retro_set_input_state(input);retro_init();
    struct retro_game_info game={argv[1],0,0,0};
    if(!retro_load_game(&game))return 3;
    retro_set_controller_port_device(0,RETRO_DEVICE_SUBCLASS(RETRO_DEVICE_JOYPAD,1));
    unsigned frames=atoi(argv[2]);
    const char *reset=getenv("SMOKE_RESET_FRAME");
    for(frame=0;frame<frames;frame++) {
        if(reset && frame==(unsigned)atoi(reset))retro_reset();
        retro_run();
    }
    char name[1024];snprintf(name,sizeof(name),"%s.ppm",output);
    FILE *f=fopen(name,"wb");if(!f)return 4;
    fprintf(f,"P6\n%u %u\n255\n",width,height);fwrite(rgb,3,width*height,f);fclose(f);
    for(unsigned i=0;i<maps.num_descriptors;i++) {
        const struct retro_memory_descriptor *d=&maps.descriptors[i];
        fprintf(stderr,"MEMORY %s start=%zx length=%zx\n",d->addrspace?d->addrspace:"",d->start,d->len);
        if(d->start==0xff0000) {
            snprintf(name,sizeof(name),"%s.mdram",output);f=fopen(name,"wb");
            if(f){fwrite((uint8_t*)d->ptr+d->offset,1,d->len,f);fclose(f);}
        }
        if(d->start==0x06000000) {
            snprintf(name,sizeof(name),"%s.sdram",output);f=fopen(name,"wb");
            if(f){fwrite((uint8_t*)d->ptr+d->offset,1,d->len,f);fclose(f);}
        }
    }
    printf("EMULATOR ONLY video_frames=%u image=%ux%u\n",frames,width,height);
    retro_unload_game();retro_deinit();return width&&height?0:5;
}
