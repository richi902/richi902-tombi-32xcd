#include <assert.h>
#include "handshake.h"
static int transfers,success=1;
static int transfer(void *p){(void)p;++transfers;return success;}
int main(void) {
    tombi_mailbox m={0};tombi_handshake h={&m,0,10,0,transfer};
    assert(tombi_park_begin(&h,0)==0);
    m.park[0]=m.epoch;
    assert(tombi_purge_begin(&h,1)==0 && transfers==0);
    m.park[1]=m.epoch;
    assert(tombi_purge_begin(&h,2)==1 && transfers==1);
    assert(tombi_purge_begin(&h,3)==-1 && transfers==1);
    m.purge[0]=m.epoch;
    assert(tombi_resume(&h,3)==0 && m.request==TOMBI_PURGE);
    m.purge[1]=m.epoch;
    assert(tombi_resume(&h,4)==1 && m.request==TOMBI_RUN);
    assert(tombi_park_begin(&h,UINT32_MAX-4)==0);
    assert(m.park[0]==0 && m.purge[1]==0);
    assert(tombi_park_poll(&h,4)==0);
    assert(tombi_park_poll(&h,5)==-1 && m.state==TOMBI_HOLD);
    m.park[0]=m.park[1]=m.epoch;
    assert(tombi_purge_begin(&h,6)==-1 && transfers==1);
    assert(tombi_park_begin(&h,7)==-1);
    m.state=TOMBI_IDLE;m.epoch=UINT16_MAX;
    assert(tombi_park_begin(&h,10)==0 && m.epoch==1);
    m.park[0]=m.park[1]=m.epoch;success=0;
    assert(tombi_purge_begin(&h,11)==-1 && m.error==2);
    m.state=TOMBI_IDLE;success=1;
    assert(tombi_park_begin(&h,20)==0);
    m.park[0]=m.park[1]=m.epoch;
    assert(tombi_purge_begin(&h,21)==1);
    m.purge[0]=m.epoch;
    assert(tombi_resume(&h,31)==-1 && m.state==TOMBI_HOLD);
    h.timeout=0;assert(tombi_park_begin(&h,32)==-1);
    return 0;
}
