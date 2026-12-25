#pragma once
// Included once in main.cpp after the serial handshake helpers.
// Every move ends held, except on a fault or after the final center command.
struct Sweep115 {
    unsigned id=0, low=3200, high=0;
    bool move(const char* label,int delta,unsigned lower=0,unsigned upper=0,
              unsigned release=0,unsigned *width=nullptr,bool last=false,bool first=false){
        ++id;
        const bool seek=lower!=0;
        bool hit=false;
        reefStats={};
        reef_fault_reset();
        const auto *hw=reef_stepper_hal();
        bool ok=reef_sweep_leg(bench,delta,first,seek,lower,upper,hit);
        const int phase=reef_phase();
        if(ok && (phase<0 || phase>1023)) ok=reef_fail("phase-read");
        if(ok && (reefStats.timeouts || reefStats.bad)) ok=reef_fail("uart");
        if(ok && !reef_holding()) ok=reef_fail("hold-lost");
        unsigned total=0;
        if(ok && release){
            total=release+bench.sent;
            low=total<low?total:low;
            high=total>high?total:high;
            if(high-low>96) ok=reef_fail("width-spread");
            else if(width) *width=total;
        }
        if(!ok || last)hw->halt();
        Serial.printf("LEG %u %s %d %u %u %u %d %u %u\n",id,label,delta,
                      unsigned(bench.sent),unsigned(hit),total,phase,unsigned(bench.used),unsigned(ok));
        for(unsigned j=0;j<bench.used;j++){
            const auto &p=bench.samples[j];
            Serial.printf("S;%u;%u;%u;%u\n",p.first,p.last,p.sg,p.settled);
            yield();
        }
        Serial.printf("DIAG early=%u early_us=%u fault=%s\n",reef_early_irq(),reef_early_us(),reef_fault());
        diagnostics();
        if(!ok)return false;
        if(last)return true;
        if(!reef_holding() || !acknowledge(id,true,1000) || !reef_holding()){
            reef_fail("ack-or-hold-lost");
            return false;
        }
        return true;
    }
    bool cross(int sign,unsigned n,unsigned *width){
        if(!move("release",sign*int(n)))return false;
        return move(sign>0?"right":"left",sign*int(3120-n),2760-n,3096-n,n,width);
    }
    bool home(){ return move("home",-1640,1280,1620,0,nullptr,false,true); }
    bool run(){
        if(!home())return false;
        unsigned center=0;
        for(unsigned i=0;i<50;i++){
            const unsigned n=128+32*(i%5);
            unsigned right=0, left=0;
            if(!cross(1,n,&right) || !cross(-1,n,&left))return false;
            center=(right+left+2)/4;
            if(!move("center",int(center)))return false;
            // new reference from the middle, motor still powered
            if(!move("rehome",-int(center+160),center-96,center+128))return false;
        }
        return move("center",int(center),0,0,0,nullptr,true);
    }
};
static void finish115(const char *what,bool ok,unsigned legs){
    reef_stepper_hal()->halt();
    Serial.printf("FINISH %s %s %u early=%u fault=%s\n",what,ok?"OK":"FAIL",legs,reef_early_irq(),reef_fault());
    reef_init(&bench);
    Serial.println("READY");
}
static void sweep115(){
    Sweep115 test;
    reef_early_reset();
    const bool ok=test.run();
    finish115("sweep",ok,test.id);
}
// One real initialisation from power-off: first reference, back to center, off.
static void init115(unsigned center){
    Sweep115 test;
    reef_early_reset();
    const bool ok=test.home() && test.move("center",int(center),0,0,0,nullptr,true);
    finish115("init",ok,test.id);
}
