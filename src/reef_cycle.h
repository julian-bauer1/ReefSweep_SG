#pragma once
#include "calibration.h"

// Stand-specific policy, independent of Arduino and serial transport.
// record() consumes only verified movements. Any error terminates this session.
struct ReefCycle {
    enum Phase { INITIAL, TOUCH, RELEASE, CENTER, SWEEP, DONE } phase=INITIAL;
    Calibration cal;
    unsigned blocks,completed=0,remaining=0,seed,attempts=0,streak=0,index=0;
    int position=0,half=0,error=0;
    explicit ReefCycle(unsigned count,unsigned randomSeed):blocks(count),seed(randomSeed){}
    bool fixed()const{return phase==RELEASE || phase==CENTER || phase==SWEEP;}
    const char* name()const{
        if(phase==INITIAL)return !cal.run?"INIT":cal.validate?"VALID":"TRAIN";
        return phase==TOUCH?"TOUCH":phase==RELEASE?"RELEASE":phase==CENTER?"CENTER":phase==SWEEP?"SWEEP":"DONE";
    }
    unsigned guard()const{return phase==INITIAL && cal.run && !cal.pos()?2800:0;}
    int target()const{
        const int steps[]={-400,533,-800,400,-533,800};
        return phase==CENTER?0:phase==RELEASE?half-533:phase==SWEEP?steps[index%6]:half;
    }
    ReefMove next()const{
        if(phase==INITIAL){
            auto m=cal.next();
            if(cal.run && !cal.validate)m.delta=cal.pos()?3040:-3040;
            return m;
        }
        int delta=target()-position+(phase==TOUCH?80:0);
        unsigned t=cal.best.s[delta>0].t;
        if(t>14)t=14;
        return {int16_t(delta),1200,uint8_t(t),false,true};
    }
    const char* record(const ReefBench &b,ReefStop stop){
        auto m=next();
        error=0;
        if(phase==DONE)return "FINISHED";
        if(phase==INITIAL){
            if(cal.run && (b.sent<2800 || b.sent>=3040))return "SPAN";
            if(auto fault=cal.record(b,stop))return fault;
            if(cal.done){
                half=(cal.best.s[0].center+cal.best.s[1].center+2)/4;
                position=-half;
                phase=TOUCH;
            }
        }else if(phase==TOUCH){
            if((stop!=REEF_SG_LOW && stop!=REEF_SG_ZERO) || !b.used || b.sent>=m.delta)return "NO_TOUCH";
            auto &v=b.samples[b.used-1];
            if(!v.settled || v.last!=b.sent || v.sg>2U*m.threshold)return "INVALID_TOUCH";
            error=int(b.sent)-(half-position);
            if(error < -72 || error>72)return "POSITION_LOST";
            ++attempts;
            streak=(error>=-40 && error<=40)?streak+1:0;
            position=half;
            if(streak==3)phase=CENTER;
            else if(attempts>=6)return "SCATTER";
            else phase=RELEASE;
        }else{
            if(stop!=REEF_PULSE_LIMIT || b.sent!=(m.delta<0?-m.delta:m.delta))return "FIXED_MOVE";
            position=target();
            if(phase==RELEASE)phase=TOUCH;
            else if(phase==CENTER){
                if(completed==blocks)phase=DONE;
                else{
                    seed=1664525U*seed+1013904223U;
                    remaining=6+(seed>>16)%7;
                    phase=SWEEP;
                }
            }else{
                ++index;
                if(!--remaining){++completed; attempts=streak=0;phase=TOUCH;}
            }
        }
        return nullptr;
    }
};
