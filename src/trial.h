#pragma once
#include "reef_app/controller.h"
// No arbitrary lengths in the series interface. All cases start near the center.
struct Trial {
    int sign;
    unsigned rate,ma;
    bool valid()const{
        if(fast())return rate==3200 && ma==300;
        if(sign<0 || (sign && (rate!=1200 || ma!=300)))return false;
        if(ma!=200 && ma!=250 && ma!=300)return false;
        if(sign < -1 || sign>1)return false;
        return rate==1200 || (ma==300 && (rate==800 || rate==1600 ||
            (!sign && (rate==2400 || rate==3200))));
    }
    bool fast()const{return sign==2 || sign==-2;}
    unsigned count()const{return fast()?1:sign?10:4;}
    bool fixed(unsigned i)const{return !sign || i==1 || i==3 || i==6 || i==8;}
    ReefMove move(unsigned i)const{
        if(fast())return {int16_t(sign>0?3200:-3200),3200,42,false,true};
        const int pattern[]={640,-640,-640,640};
        const int path[]={1800,-533,613,-533,613,-3040,533,-613,533,-613};
        int delta=sign?path[i]:pattern[i];
        unsigned v=sign && fixed(i)?1200:rate;
        unsigned t=v==800?5:v==1200?12:v==1600?16:v==2400?25:35;
        if(sign && fixed(i))t=8;
        return {int16_t(delta),uint16_t(v),uint8_t(t),false,sign!=0};
    }
    const char* classify(unsigned i,ReefStop stop,bool ok,unsigned sent)const{
        if(fixed(i)){
            if(stop==REEF_SG_LOW || stop==REEF_SG_ZERO)return sign?"RELEASE_LOAD":"FREE_LOAD";
            return ok?nullptr:"DRIVE";
        }
        if(stop==REEF_PULSE_LIMIT)return "MISSED";
        if(!ok)return "DRIVE";
        if(fast())return sent<2667?"EARLY":nullptr;
        if(sent<(i==0?1130U:i==5?2800U:461U))return "EARLY";
        if(sent>(i==0?1792U:i==5?3032U:605U))return "LATE";
        return nullptr;
    }
};
