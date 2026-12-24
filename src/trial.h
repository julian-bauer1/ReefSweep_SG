#pragma once
#include "reef_app/controller.h"
// No arbitrary lengths in the series interface. All cases start near the center.
struct Trial {
    int sign;
    unsigned rate,ma;
    bool valid()const{
        if(ma!=200 && ma!=250 && ma!=300)return false;
        if(sign < -1 || sign>1)return false;
        return rate==1200 || (ma==300 && (rate==800 || rate==1600 ||
            (!sign && (rate==2400 || rate==3200))));
    }
    unsigned count()const{return sign?5:4;}
    bool fixed(unsigned i)const{return !sign || i%2;}
    ReefMove move(unsigned i)const{
        const int pattern[]={640,-640,-640,640};
        int delta=sign?sign*(i==0?1540:i%2?-533:613):pattern[i];
        unsigned v=sign && i%2?1200:rate;
        unsigned t=v==800?5:v==1200?12:v==1600?16:v==2400?25:35;
        if(sign && i%2)t=8;
        return {int16_t(delta),uint16_t(v),uint8_t(t),false,sign!=0};
    }
    const char* classify(unsigned i,ReefStop stop,bool ok,unsigned sent)const{
        if(fixed(i)){
            if(stop==REEF_SG_LOW || stop==REEF_SG_ZERO)return sign?"RELEASE_LOAD":"FREE_LOAD";
            return ok?nullptr:"DRIVE";
        }
        if(stop==REEF_PULSE_LIMIT)return "MISSED";
        if(!ok)return "DRIVE";
        if(sent<(i?461U:1375U))return "EARLY";
        if(sent>(i?605U:1532U))return "LATE";
        return nullptr;
    }
};
