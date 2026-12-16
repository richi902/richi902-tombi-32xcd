#include "scene.h"
#include "protocol.h"
static uint32_t be32(const uint8_t *p) {return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];}
static uint16_t be16(const uint8_t *p) {return ((uint16_t)p[0]<<8)|p[1];}
int tombi_scene_decode(Scene *scene,Texture *textures,const uint8_t *p,uint32_t prefix) {
    if(!scene || !textures || !p || prefix<64 || prefix>T_PREFIX_MAX ||
       be32(p)!=T_MAGIC || be32(p+4)!=3 || be32(p+16)>T_TEXTURE_MAX ||
       be32(p+20)!=prefix || be32(p+24)!=32 || be32(p+28) ||
       64+be32(p+16)*32>prefix || be32(p+8)<prefix ||
       be32(p+12)>(be32(p+8)-prefix)/32 || be32(p+12)*32!=be32(p+8)-prefix)return 0;
    *scene=(Scene){0};scene->texture_count=be32(p+16);scene->textures=textures;
    scene->radius=be16(p+38);if(!scene->radius)return 0;
    for(unsigned k=0;k<3;k++)scene->center[k]=(int16_t)be16(p+32+2*k);
    for(unsigned i=0;i<scene->texture_count;i++) {
        const uint8_t *d=p+64+i*32;uint32_t off=be32(d),bytes=be32(d+4);
        Texture *t=&textures[i];
        if(off<64+scene->texture_count*32u || off>prefix || bytes>prefix-off ||
           (d[12]!=4 && d[12]!=8))return 0;
        t->width=be16(d+8);t->height=be16(d+10);t->bpp=d[12];
        uint32_t expected=(uint32_t)t->width*t->height;
        if(!expected || bytes!=(t->bpp==4?(expected+1)/2:expected))return 0;
        for(unsigned j=0;j<16;j++)t->palette[j]=d[16+j];
        t->pixels=(Resource){RES_SDRAM,p+off,bytes,0,1,0};
    }
    return 1;
}
