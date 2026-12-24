#include "reef_cycle.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>
static ReefBench b;
int main(int argc,char**argv){
    unsigned blocks=argc>1?atoi(argv[1]):2;
    int mode=argc>2?atoi(argv[2]):0;
    ReefCycle c(blocks,1);
    puts("SGbench 1.0.7 | D1 mini\nREADY\nUART OK. Outputs disabled.\nREADY");
    for(unsigned i=0;i<27+24*blocks;i++){
        auto m=c.next();
        bool fixed=c.fixed();
        unsigned cap=abs(m.delta);
        assert(cap>=128 && cap<=3200);
        b={};b.guard_from=c.guard();b.guard_active=b.guard_from && mode==4;
        unsigned sg=fixed?36:b.guard_active?28:m.delta>0?18:0;
        unsigned n=fixed?cap:i==0?1300:2920;
        if(c.phase==ReefCycle::TOUCH){
            n=cap-80;
            if(mode==1 && c.attempts<3)n+=50;
            if(mode==2)n-=60;
            if(mode==3)n-=90;
        }
        b.sent=n;
        for(unsigned j=96;j+20<n;j+=28)b.samples[b.used++]={0,uint16_t(j),uint16_t(j+8),36,true};
        b.samples[b.used++]={0,uint16_t(n-8),uint16_t(n),uint16_t(sg),true};
        auto stop=fixed?REEF_PULSE_LIMIT:sg?REEF_SG_LOW:REEF_SG_ZERO;
        printf("RUN %u phase=%s delta=%d pps=%u hold=%u t=%u stop=%s sent=%u n=%u timeout=0 bad=0 zero=0 guard=%u active=%u fixed=%u\n",i,c.name(),m.delta,m.pps,i>0,m.threshold,fixed?"PULSE_LIMIT":sg?"SG_LOW":"SG_ZERO",n,b.used,b.guard_from,b.guard_active,fixed);
        for(unsigned k=0;k<b.used;k++){auto v=b.samples[k];printf("%u;%u;%u;%u;%u;1\n",i,k*9000,v.first,v.last,v.sg);}
        printf("stage=OK GSTAT=0x00\nstart_IOIN=0 start_DIR=%d\n",m.delta>0);
        auto fault=c.record(b,stop);
        if(fault){
            printf("FAIL %s\n",fault);
            return ((mode==2 && c.attempts==6) || (mode==3 && !c.attempts))?0:1;
        }
        printf("DATA block=%u hits=%u\n",c.completed,c.streak);
        if(c.phase==ReefCycle::DONE){
            assert(c.position==0 && c.completed==blocks && c.streak==3 && c.attempts==(mode==1?6U:3U));
            printf("BENCH_DONE blocks=%u runs=%u\nREADY\n",blocks,i+1);
            return 0;
        }
        printf("NEXT %u\n",i);
    }
    return 2;
}
