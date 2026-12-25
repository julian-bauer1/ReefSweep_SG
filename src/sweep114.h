#pragma once
// Included once in main.cpp after the serial handshake helpers.
// Every move ends held, except on fault or after the final center command.
struct Sweep114 {
    unsigned id=0, widths[22]={}, count=0, low=3200, high=0;
    bool move(const char* label,int delta,unsigned lower=0,unsigned upper=0,
              unsigned release=0,bool last=false){
        ++id;
        const bool seek=lower!=0;
        bool hit=false;
        reefStats={};
        const auto *hw=reef_stepper_hal();
        bool ok=reef_sweep_leg(bench,delta,id==1,seek,lower,upper,hit);
        const int phase=reef_phase();
        ok=ok && phase>=0 && phase<=1023 && !reefStats.timeouts && !reefStats.bad && reef_holding();
        unsigned width=0;
        if(ok && release){
            width=release+bench.sent;
            low=width<low?width:low;
            high=width>high?width:high;
            if(count>=22 || high-low>96) ok=false;
            else widths[count++]=width;
        }
        if(!ok || last)hw->halt();
        Serial.printf("LEG %u %s %d %u %u %u %d %u %u\n",id,label,delta,
                      unsigned(bench.sent),unsigned(hit),width,phase,unsigned(bench.used),unsigned(ok));
        for(unsigned j=0;j<bench.used;j++){
            const auto &p=bench.samples[j];
            Serial.printf("S;%u;%u;%u;%u\n",p.first,p.last,p.sg,p.settled);
            yield();
        }
        diagnostics();
        if(!ok)return false;
        if(last)return true;
        return reef_holding() && acknowledge(id,true,1000) && reef_holding();
    }
    bool cross(int sign,unsigned n){
        if(!move("release",sign*int(n)))return false;
        return move(sign>0?"right":"left",sign*int(3120-n),2760-n,3096-n,n);
    }
    bool run(){
        if(!move("home",-1640,1280,1620))return false;
        for(unsigned i=0;i<10;i++){
            const unsigned n=128+32*(i%5);
            if(!cross(1,n) || !cross(-1,n))return false;
        }
        // Repeatable pseudo-random points, far from the two hard stops.
        uint32_t seed=114;
        int pos=0;
        for(unsigned i=0;i<4;i++){
            seed=1664525U*seed+1013904223U;
            int next=int((seed>>8)%600U)+(i%2?480:1700);
            if(!move("random",next-pos))return false;
            pos=next;
        }
        if(!move("rehome",-(pos+160),unsigned(pos-96),unsigned(pos+128)))return false;
        if(!cross(1,128) || !cross(-1,128) || count!=22)return false;
        for(unsigned i=1;i<count;i++){
            unsigned j=i,v=widths[i];
            while(j && widths[j-1]>v){widths[j]=widths[j-1];--j;}
            widths[j]=v;
        }
        const unsigned center=(widths[10]+widths[11]+2)/4;
        return move("center",int(center),0,0,0,true);
    }
};
static void sweep114(){
    Sweep114 test;
    bool ok=test.run();
    reef_stepper_hal()->halt();
    Serial.printf("FINISH %s %u\n",ok?"OK":"FAIL",test.id);
    reef_init(&bench);
    Serial.println("READY");
}
