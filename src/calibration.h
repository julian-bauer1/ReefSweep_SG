#pragma once
#include "reef_app/controller.h"

// Pulse-domain estimates. A load event alone is never a measured position.
struct Calibration {
    struct Side {
        unsigned x[4]={}, center=0, floor=510, event=0, t=0, spread=0;
        bool fit(unsigned n){
            unsigned a[4];
            for(unsigned i=0;i<n;++i){
                unsigned j=i;
                while(j && a[j-1]>x[i]){a[j]=a[j-1];--j;}
                a[j]=x[i];
            }
            unsigned k=(n==4 && a[3]-a[1]<a[2]-a[0])?1:0;
            center=a[k+1]; spread=a[k+2]-a[k];
            t=(floor+event)/4;
            if(t>24)t=24;
            return spread<=72 && a[n-1]-a[0]<=120;
        }
    };
    struct Profile {
        Side s[2];
        unsigned speed=1200,score=0;
        bool hold=true;
    } trial,best;
    unsigned run=0,block=0,inBlock=0,minimum=0,p05=0,last=0;
    bool full=false,validate=false,done=false;
    const char *note="-";
    static unsigned dist(unsigned a,unsigned b){return a>b?a-b:b-a;}
    bool pos()const{return run%2;}
    const Profile &active()const{return validate?best:trial;}
    ReefMove next()const{
        auto &p=active();
        unsigned speed=run?p.speed:800;
        auto &s=p.s[pos()];
        unsigned t=validate?s.t:(speed==800?(pos()?7:5):speed==1200?10:15);
        unsigned cap=3200;
        if(validate && s.center+100<cap) cap=s.center+100;
        return {int16_t(pos()?int(cap):-int(cap)),uint16_t(speed),uint8_t(t),false,true};
    }
    const char *record(const ReefBench &b,ReefStop stop){
        note="-";
        auto m=next();
        unsigned lim=m.delta<0?-m.delta:m.delta;
        if(done || !b.used || b.sent>=lim || (stop!=REEF_SG_ZERO && stop!=REEF_SG_LOW))
            return "NO_CONTACT";
        auto &end=b.samples[b.used-1];
        last=end.sg;
        if(end.last!=b.sent || !end.settled || last>(b.guard_active ? 28U : 2U*m.threshold) ||
            (last==0)!=(stop==REEF_SG_ZERO)) return "BAD_EVENT";
        uint16_t hist[256]={};
        unsigned n=0,gate=0;
        minimum=510; p05=0;
        for(unsigned i=0;i<b.used;i++){
            const auto &v=b.samples[i];
            if(v.sg>510 || (v.sg&1) || v.first>v.last || v.last>b.sent) return "BAD_SAMPLE";
            if(!v.settled) continue;
            if(i+1<b.used && v.sg<=2U*m.threshold) return "EARLIER_CROSSING";
            if(v.last+96>b.sent)continue;
            if(v.sg<minimum) minimum=v.sg;
            if(v.first>=gate){++hist[v.sg/2];++n;gate=v.last+16;}
        }
        unsigned sum=0;
        for(unsigned j=0;j<256;j++){sum+=hist[j];if(sum>n/20){p05=2*j;break;}}
        if(!run){++run;return nullptr;}
        if(b.sent<2667)return "EARLY_BLOCK";
        if(n<50)return "SHORT_DATA";
        auto d=pos()?1:0;
        if(validate){
            auto &s=best.s[d];
            if(dist(s.center,b.sent)>72)return "VALIDATION_TRAVEL";
            if(p05<2*s.t+4 || minimum<=2*s.t)return "VALIDATION_LOAD";
            ++run;
            if(++inBlock==6)done=true;
            return nullptr;
        }
        auto &s=trial.s[d];
        s.x[inBlock/2]=b.sent;
        if(p05<s.floor)s.floor=p05;
        if(last>s.event)s.event=last;
        ++run;
        if(++inBlock<6 || inBlock==7)return nullptr;
        auto &a=trial.s[0];auto &c=trial.s[1];
        bool okA=a.fit(inBlock/2),okB=c.fit(inBlock/2);
        if(b.guard_from && a.t>10)a.t=10; // early protection separate from end window
        if(!okA || !okB){
            if(inBlock==6 && a.spread<=120 && c.spread<=120){
                note="REPEAT_PAIR";return nullptr;
            }
            return "SCATTER";
        }
        if(dist(a.center,c.center)>108)return "ASYMMETRY";
        unsigned weakest=1000;
        for(auto &v:trial.s){
            unsigned gap=v.floor>v.event?v.floor-v.event:0;
            unsigned quality=gap<8 || v.floor<2*v.t+4 ? 0 : 100*gap/v.floor;
            if(quality<weakest)weakest=quality;
        }
        // Prefer separation in both directions and small travel scatter.
        trial.score=weakest*100/(100+a.spread+c.spread);
        note=trial.score?"PROFILE_OK":"LOW_MARGIN";
        if(trial.score>best.score) best=trial;
        inBlock=0;
        if(++block==(full?4U:1U)){
            if(!best.score)return "NO_PROFILE";
            validate=true;
        }else{
            trial=Profile{};
            trial.speed=1200+400*(block/2);
            trial.hold=block%2==0;
        }
        return nullptr;
    }
};
