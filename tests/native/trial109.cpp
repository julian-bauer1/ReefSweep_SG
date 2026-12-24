#include "trial.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>
int main(int argc,char**argv){
    assert(argc==5);
    Trial t{atoi(argv[1]),unsigned(atoi(argv[2])),unsigned(atoi(argv[3]))};
    if(!t.valid())return 2;
    int mode=atoi(argv[4]);
    puts("CHECK OK\nstage=OK GSTAT=0x00\nREADY");
    for(unsigned i=0;i<t.count();i++){
        auto m=t.move(i);
        ReefPlan plan={};
        assert(reef_plan_make(&m,&plan,200));
        assert(plan.count>=plan.plateau+64);
        unsigned sent=t.fast()?2920:t.fixed(i)?abs(m.delta):i==5?2920:i?597:1460;
        ReefStop stop=t.fixed(i)?REEF_PULSE_LIMIT:REEF_SG_LOW;
        if(!i && mode==1){sent=400;stop=REEF_SG_LOW;}
        if(!i && mode==2){sent=t.fast()?3200:1800;stop=REEF_PULSE_LIMIT;}
        if(i==1 && mode==3){sent=200;stop=REEF_SG_ZERO;}
        if(!i && mode==4)stop=REEF_DRIVER_FAULT;
        bool ok=t.fixed(i)?stop==REEF_PULSE_LIMIT:stop==REEF_SG_LOW;
        auto fault=t.classify(i,stop,ok,sent);
        printf("RUN %u delta=%d pps=%u ma=%u t=%u stop=%s sent=%u n=1 timeout=0 bad=0\n",i,m.delta,m.pps,t.ma,m.threshold,reef_reason(stop),sent);
        printf("%u;100000;%u;%u;%u;1\nstage=OK GSTAT=0x00\nstart_IOIN=0 start_DIR=%d\n",i,sent-10,sent,stop==REEF_PULSE_LIMIT?100:0,m.delta>0);
        if(fault){printf("FAIL %s\nREADY\n",fault);return 0;}
        if(i+1<t.count())printf("NEXT %u\n",i);
        else puts("DONE\nREADY");
    }
}
