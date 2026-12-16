#include "renderer.h"
const Profile r_profiles[4] = {
    {320,224,256,1,"HIGH"}, {256,224,256,2,"MEDIUM"},
    {256,192,128,4,"LOW"}, {256,160,64,8,"MINIMUM"}
};
typedef struct { int32_t x,y,z,u,v; } CV;
static int min_i(int a,int b) { return a<b?a:b; }
static int max_i(int a,int b) { return a>b?a:b; }
static int32_t mul14(int32_t a,int32_t b) { return (int32_t)(((int64_t)a*b)/16384); }
void r_camera(Camera *c, const Scene *s, int16_t yaw) {
    /* Bounded piecewise rotation: exact identity at zero, no float runtime. */
    int32_t t=yaw, co;
    if(t>8192)t=8192;
    if(t< -8192)t= -8192;
    co=16384-(t*t)/32768;
    c->matrix[0]=co; c->matrix[1]=0; c->matrix[2]=t;
    c->matrix[3]=0; c->matrix[4]=16384; c->matrix[5]=0;
    c->matrix[6]=-t; c->matrix[7]=0; c->matrix[8]=co;
    c->x=(int32_t)s->center[0]*256; c->y=(int32_t)s->center[1]*256;
    c->z=((int32_t)s->center[2]-(int32_t)s->radius*3/2-64)*256;
    c->near_z=16; c->far_z=30000;
}
/* View-space six-plane clipping; side planes depend on profile aspect ratio. */
static int32_t distance_to(CV v,unsigned plane,const Camera *c,const Profile *p) {
    switch(plane) {
    case 0: return v.z-(int32_t)c->near_z*256;
    case 1: return (int32_t)c->far_z*256-v.z;
    case 2: return v.z+v.x;
    case 3: return v.z-v.x;
    case 4: return (int32_t)(((int64_t)v.z*p->height)/p->width)+v.y;
    default:return (int32_t)(((int64_t)v.z*p->height)/p->width)-v.y;
    }
}
static CV intersection(CV a,CV b,int32_t da,int32_t db) {
    CV o;
    int64_t den=(int64_t)da-db;
#define INTERP(f) o.f=a.f+(int32_t)(((int64_t)b.f-a.f)*da/den)
    INTERP(x); INTERP(y); INTERP(z); INTERP(u); INTERP(v);
#undef INTERP
    return o;
}
static void emit(DrawList *l,CV a,CV b,CV c,const ModelTriangle *m,const Profile *p,unsigned order) {
    CV in[3]; DrawTriangle d; unsigned i;
    int32_t area;
    in[0]=a;in[1]=b;in[2]=c;
    for(i=0;i<3;i++) {
        d.v[i].x=p->width/2+(int32_t)((int64_t)in[i].x*(p->width/2)/in[i].z);
        d.v[i].y=p->height/2-(int32_t)((int64_t)in[i].y*(p->width/2)/in[i].z);
        d.v[i].u=in[i].u; d.v[i].v=in[i].v;
    }
    area=(d.v[1].x-d.v[0].x)*(d.v[2].y-d.v[0].y)-(d.v[1].y-d.v[0].y)*(d.v[2].x-d.v[0].x);
    if(area<=0) { ++l->stats.culled; return; }
    if(l->count==l->capacity) {l->error=1;return;}
    d.depth=(a.z+b.z+c.z)/3;d.texture=m->texture;d.color=m->color;d.light=m->light;
    d.order=order;
    l->triangles[l->count++]=d;
}
void r_prepare_strided(DrawList *l,const Scene *s,const Camera *cam,const Profile *p,unsigned first,unsigned step,unsigned limit,unsigned stride) {
    unsigned idx,i,k; ModelTriangle m;
    l->count=0;l->error=0;l->stats=(RenderStats){0};
    if(!step || !s->count || limit>1000) {l->error=2;return;}
    for(idx=first;idx<limit;idx+=step) {
        CV a[12],b[12]; unsigned n=3; int clipped=0;
        if(l->heartbeat)l->heartbeat(l->heartbeat_context);
        if(res_read(&s->triangles,(idx%s->count)*stride,&m,sizeof(m))) {l->error=3;return;}
        ++l->stats.submitted;
        for(i=0;i<3;i++) {
            int32_t x=(int32_t)m.v[i].x*256-cam->x,y=(int32_t)m.v[i].y*256-cam->y,z=(int32_t)m.v[i].z*256-cam->z;
            /* Prevent malformed scenes/cameras from overflowing plane arithmetic. */
            if(x>33554432 || x< -33554432 || y>33554432 || y< -33554432 || z>33554432 || z< -33554432) {l->error=4;return;}
            a[i]=(CV){mul14(x,cam->matrix[0])+mul14(y,cam->matrix[1])+mul14(z,cam->matrix[2]),
                mul14(x,cam->matrix[3])+mul14(y,cam->matrix[4])+mul14(z,cam->matrix[5]),
                mul14(x,cam->matrix[6])+mul14(y,cam->matrix[7])+mul14(z,cam->matrix[8]),(int)m.v[i].u*256,(int)m.v[i].v*256};
            ++l->stats.transformed;
        }
        for(k=0;k<6 && n;k++) {
            unsigned out=0;
            for(i=0;i<n;i++) {
                CV v=a[i],w=a[(i+1)%n];int32_t dv=distance_to(v,k,cam,p),dw=distance_to(w,k,cam,p);
                if(dv>=0)b[out++]=v;else clipped=1;
                if((dv<0)!=(dw<0))b[out++]=intersection(v,w,dv,dw);
                if(out>10) {l->error=5;return;}
            }
            n=out;for(i=0;i<n;i++)a[i]=b[i];
        }
        if(!n)++l->stats.culled;
        if(clipped)++l->stats.clipped;
        for(i=1;i+1<n;i++)emit(l,a[0],a[i],a[i+1],&m,p,idx*16+i);
        if(l->error)return;
    }
}
void r_prepare(DrawList *l,const Scene *s,const Camera *c,const Profile *p,unsigned first,unsigned step,unsigned limit) {
    r_prepare_strided(l,s,c,p,first,step,limit,sizeof(ModelTriangle));
}
/* In-place heapsort: bounded stack and O(n log n), far to near. */
static int less(const DrawTriangle *a,const DrawTriangle *b) {
    return a->depth<b->depth || (a->depth==b->depth && a->order>b->order);
}
static void sift(DrawTriangle *a,unsigned n,unsigned root) {
    for(;;) {unsigned c=root*2+1;DrawTriangle tmp;
        if(c>=n)return;
        if(c+1<n && less(&a[c+1],&a[c]))++c;
        if(!less(&a[c],&a[root]))return;
        tmp=a[root];a[root]=a[c];a[c]=tmp;root=c;
    }
}
void r_sort(DrawList *l) {
    unsigned i=l->count/2,n=l->count;DrawTriangle tmp;
    while(i)sift(l->triangles,n,--i);
    while(n>1) {tmp=l->triangles[0];l->triangles[0]=l->triangles[--n];l->triangles[n]=tmp;sift(l->triangles,n,0);}
}
static uint8_t sample(const Texture *t,const uint8_t *ptr,int u,int v,const Profile *p) {
    uint32_t at;uint8_t q;
    u=(t->width&(t->width-1))?(unsigned)u%t->width:(unsigned)u&(t->width-1);
    v=(t->height&(t->height-1))?(unsigned)v%t->height:(unsigned)v&(t->height-1);
    u&=~(p->texture_div-1);v&=~(p->texture_div-1);
    at=(uint32_t)v*t->width+u;q=ptr[t->bpp==4?at/2:at];
    return t->bpp==4?t->palette[(at&1)?q>>4:q&15]:q;
}
static const uint8_t *texture_map(const Texture *t) {
    const void *ptr;
    uint32_t bytes=(uint32_t)t->width*t->height;
    if(!t->width || !t->height || (t->bpp!=4 && t->bpp!=8))return 0;
    if(res_map(&t->pixels,0,t->bpp==4?(bytes+1)/2:bytes,&ptr))return 0;
    return ptr;
}
uint8_t r_sample(const Texture *t,int u,int v,const Profile *p) {
    const uint8_t *ptr=texture_map(t);
    return ptr?sample(t,ptr,u,v,p):0;
}
static uint8_t shade(uint8_t q,uint8_t light,const Profile *p) {
    unsigned r,g,b;
    if(!q)return 0;
    /* RGB332 palette, static per-face light in [0,255]. No per-pixel normals. */
    r=((q>>5)*light+127)/255;g=(((q>>2)&7)*light+127)/255;b=((q&3)*light+127)/255;
    q=(r<<5)|(g<<2)|b;
    if(p->colors==128)q&=0xfe;
    if(p->colors==64)q&=0xdb;
    return q?q:((p->colors==64)?2:4);
}
void r_raster(const DrawList *l,const RenderTarget *t,RenderStats *st) {
    unsigned i;uint16_t last=65535;
    *st=(RenderStats){0};
    for(i=0;i<l->count;i++) {
        const DrawTriangle *d=&l->triangles[i]; const ScreenVertex *a=&d->v[0],*b=&d->v[1],*c=&d->v[2];
        int y,x,x0,x1,y0,y1;int32_t area=(b->x-a->x)*(c->y-a->y)-(b->y-a->y)*(c->x-a->x);
        int textured=t->textures && d->texture<t->texture_count;
        const Texture *tex=textured?&t->texture[d->texture]:0;
        const uint8_t *texels=tex?texture_map(tex):0;
        int64_t ux=0,uy=0,vx=0,vy=0;
        uint8_t light[256];unsigned qindex;
        if(area<=0)continue;
        if(textured && !texels)continue;
        for(qindex=0;qindex<256;qindex++)light[qindex]=shade(qindex,d->light,t->profile);
        if(textured) {
            ux=((int64_t)(b->u-a->u)*(c->y-a->y)-(int64_t)(c->u-a->u)*(b->y-a->y))*256/area;
            uy=((int64_t)(c->u-a->u)*(b->x-a->x)-(int64_t)(b->u-a->u)*(c->x-a->x))*256/area;
            vx=((int64_t)(b->v-a->v)*(c->y-a->y)-(int64_t)(c->v-a->v)*(b->y-a->y))*256/area;
            vy=((int64_t)(c->v-a->v)*(b->x-a->x)-(int64_t)(b->v-a->v)*(c->x-a->x))*256/area;
        }
        x0=max_i(0,min_i(a->x,min_i(b->x,c->x)));x1=min_i(t->width-1,max_i(a->x,max_i(b->x,c->x)));
        y0=max_i(t->y_first,max_i(0,min_i(a->y,min_i(b->y,c->y))));y1=min_i(t->y_end-1,min_i(t->height-1,max_i(a->y,max_i(b->y,c->y))));
        while(y0<=(int)y1 && (y0-t->y_first)%t->y_step)y0++;
        if(x0>x1 || y0>y1)continue;
        ++st->drawn;
        if(textured && d->texture!=last) {++st->texture_switches;last=d->texture;}
        for(y=y0;y<=y1;y+=t->y_step) {
            int32_t w0=(b->x-x0)*(c->y-y)-(b->y-y)*(c->x-x0);
            int32_t w1=(c->x-x0)*(a->y-y)-(c->y-y)*(a->x-x0);
            int64_t u=(int64_t)a->u*256+ux*(x0-a->x)+uy*(y-a->y);
            int64_t v=(int64_t)a->v*256+vx*(x0-a->x)+vy*(y-a->y);
            /* Affine Q16 increments: divisions occur only at triangle setup. */
            for(x=x0;x<=x1;x++) {
                int32_t w2=area-w0-w1;
                uint8_t q;
                if(w0>=0 && w1>=0 && w2>=0) {
                    q=textured?sample(tex,texels,u/65536,v/65536,t->profile):d->color;
                    if(q) {t->pixels[y*t->stride+x]=light[q];++st->pixels;}
                }
                w0+=b->y-c->y;w1+=c->y-a->y;u+=ux;v+=vx;
            }
            if(t->heartbeat)t->heartbeat(t->heartbeat_context);
        }
    }
}
int r_sprite(const RenderTarget *t,const Texture *tex,int x,int y,int w,int h,RenderStats *st) {
    int xx,yy;
    const uint8_t *texels=texture_map(tex);
    if(w<=0 || h<=0 || w>1024 || h>1024 || !texels)return 0;
    for(yy=max_i(0,y);yy<min_i(t->height,y+h);yy++) {
        if(yy<t->y_first || yy>=t->y_end || (yy-t->y_first)%t->y_step)continue;
        for(xx=max_i(0,x);xx<min_i(t->width,x+w);xx++) {
            uint8_t q=sample(tex,texels,(xx-x)*tex->width/w,(yy-y)*tex->height/h,t->profile);
            if(q) {t->pixels[yy*t->stride+xx]=shade(q,255,t->profile);++st->pixels;}
        }
    }
    return 1;
}
