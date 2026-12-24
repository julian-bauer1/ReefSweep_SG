#include "calibration.h"
#include <cassert>
#include <cstdio>
static ReefBench b;
static const char *sim(Calibration &c,unsigned steps,unsigned floor=0,unsigned event=0){
    b.used=0;
    auto m=c.next();
    if(!floor)floor=m.pps==800?18:m.pps==1200?32:46;
    for(unsigned i=112;i+18<steps;i+=28)
        b.samples[b.used++]={0,(uint16_t)i,(uint16_t)(i+7),(uint16_t)floor,true};
    b.sent=steps;
    b.samples[b.used++]={0,(uint16_t)(steps-7),(uint16_t)steps,(uint16_t)event,true};
    return c.record(b,event?REEF_SG_LOW:REEF_SG_ZERO);
}
int main(int argc,char**){
    if(argc>1){
        Calibration c;
        unsigned sent,n,dir,stop;
        while(scanf("%u%u%u%u",&sent,&n,&dir,&stop)==4){
            assert(n<=640);b.sent=sent;b.used=n;
            for(unsigned i=0;i<n;++i){
                unsigned a,z,v,k;
                assert(scanf("%u%u%u%u",&a,&z,&v,&k)==4);
                b.samples[i]={0,(uint16_t)a,(uint16_t)z,(uint16_t)v,bool(k)};
            }
            if(c.pos()!=bool(dir)) return 3;
            auto why=c.record(b,ReefStop(stop));
            printf("%u min=%u p05=%u end=%u %s\n",sent,c.minimum,c.p05,c.last,why?why:"OK");
            if(why)return 1;
        }
        return 0;
    }
    for(unsigned start=55;start<=3112;++start){
        Calibration c;
        assert(!sim(c,start));
        for(unsigned j=1;j<=12;j++){
            assert(c.pos()==bool(j%2));
            assert(!sim(c,j%2?2890:2960,j%2?32:30,j%2?18:0));
        }
        assert(c.done && c.best.s[0].t==7 && c.best.s[1].t==12);
    }
    for(unsigned mode=0;mode<4;mode++){
        Calibration c;c.full=true;
        while(!c.done){
            assert(c.run<39);
            unsigned block=(c.active().speed-1200)/200+!c.active().hold;
            unsigned steps=2910;
            if(!c.validate && c.inBlock==0 && c.run)steps+=90;
            assert(!sim(c,steps,block==mode?46:32,8));
        }
        assert(c.run==39 && c.best.speed==1200+400*(mode/2) && c.best.hold==!(mode%2));
    }
    Calibration a;assert(!sim(a,900));assert(sim(a,1100));
    Calibration d;assert(!sim(d,60));
    for(int i=1;i<=5;i++)assert(!sim(d,2900,24,18));
    assert(sim(d,2900,24,18));
    Calibration e;assert(!sim(e,1500));
    for(int i=1;i<=6;i++)assert(!sim(e,2900,32,8));
    assert(sim(e,2800));
    Calibration f; assert(f.record(b,REEF_PULSE_LIMIT));
    puts("PASS 3058 synthetic starts; all 4 winners; bounded repeat; early block, weak gap, validation drift, cutoff");
}
