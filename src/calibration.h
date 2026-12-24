#pragma once
#include "reef_app/controller.h"
// Pulse-derived estimates only. Index 0 = negative, 1 = positive.
// Unique initial search, 3 training pairs, 3 independent validation pairs.
struct Calibration {
    struct Side {
        unsigned count=0, angle[3]={}, center=0, floor=510, event=0, threshold=5;
        void fit(){
            unsigned a=angle[0], b=angle[1], c=angle[2];
            center=a+b+c-(a<b?(a<c?a:c):(b<c?b:c))-(a>b?(a>c?a:c):(b>c?b:c));
            threshold=(floor+event)/4;
            if(threshold>8) threshold=8;
        }
    } side[2];
    unsigned run=0, minimum=0, last=0;
    bool positive() const { return (run%2)==1; }
    ReefMove next() const {
        const auto &s=side[positive()];
        unsigned limit=3200;
        if(s.center && s.center+115<limit) limit=s.center+115;
        return {int16_t(positive()?int(limit):-int(limit)),800,uint8_t(s.threshold),false,true};
    }
    static unsigned diff(unsigned a,unsigned b){return a>b?a-b:b-a;}
    const char* record(const ReefBench &b,ReefStop reason){
        auto &s=side[positive()];
        if(run>=13 || !b.used || b.sent>=unsigned(positive()?next().delta:-next().delta)
           || (reason!=REEF_SG_ZERO && reason!=REEF_SG_LOW)) return "NO_CONTACT";
        const auto &end=b.samples[b.used-1];
        last=end.sg;
        if(!end.settled || end.last!=b.sent || last>2*s.threshold ||
           (last==0)!=(reason==REEF_SG_ZERO)) return "INVALID_EVENT";
        minimum=510;
        unsigned n=0, nextFirst=0;
        for(unsigned i=0;i<b.used;i++){
            const auto &p=b.samples[i];
            if(p.sg>510 || (p.sg&1)) return "BAD_SAMPLE";
            if(!p.settled || p.last+96>b.sent) continue;
            if(p.sg<minimum) minimum=p.sg;
            if(p.first>=nextFirst){n++;nextFirst=p.last+16;}
        }
        // The unknown first path is never used as a span or a load baseline.
        if(!run){++run;return nullptr;}
        if(b.sent<2667) return "EARLY_BLOCK"; // coarse mechanical guard: 300 degrees
        if(n<50) return "SHORT_DATA";
        if(run<=6){
            s.angle[s.count++]=b.sent;
            if(minimum<s.floor) s.floor=minimum;
            if(last>s.event) s.event=last;
            if(run==6){
                for(auto &d:side){
                    d.fit();
                    if(d.floor<d.event+8 || d.floor<2*d.threshold+4) return "LOW_MARGIN";
                    for(auto v:d.angle) if(diff(v,d.center)>72) return "SCATTER";
                }
                if(diff(side[0].center,side[1].center)>108) return "ASYMMETRY";
            }
        }else{
            if(diff(s.center,b.sent)>72) return "VALIDATION_TRAVEL";
            if(minimum<2*s.threshold+4) return "VALIDATION_LOAD";
        }
        ++run;
        return nullptr;
    }
};
