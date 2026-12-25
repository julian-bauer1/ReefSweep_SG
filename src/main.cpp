#include <Arduino.h>
#include <reef_uart.h>
#include "trial.h"
#include "reef/version.h"
#include "board/board_profile.h"
#include "platform/stepper_tmc2209.h"
#include "reef_app/controller.h"
#include "reef_app/cli.h"

namespace {
ReefBench bench = {};
char line[64];
size_t length = 0;
bool invalid = false, cr = false;

void help(){
    Serial.println(REEF_PROJECT_NAME " " REEF_FIRMWARE_VERSION " | D1 mini | outputs disabled");
    Serial.println("Dry bench only. Use scripts/run115.sh. No motion without a command.");
}

void diagnostics() {
    const auto &r = reef_stepper_report();
    Serial.printf("stage=%s IOIN=0x%08lx DRV_STATUS=0x%08lx GSTAT=0x%02x\n",
                  r.stage, (unsigned long)r.ioin, (unsigned long)r.status, (unsigned)r.gstat);
    if (r.start_ioin_valid)
        Serial.printf("start_IOIN=0x%08lx start_DIR=%u\n",
                      (unsigned long)r.start_ioin, (r.start_ioin & 0x200U) ? 1U : 0U);
}

bool acknowledge(unsigned run,bool hold,unsigned timeoutMs=2500){
    Serial.printf("NEXT %u\n",run);
    char expected[16];
    snprintf(expected,sizeof expected,"ACK %u\n",run);
    uint32_t t=millis();
    for(const char *p=expected;*p;p++){
        while(!Serial.available()){
            if(millis()-t>timeoutMs || (hold && !reef_holding()))return false;
            delay(1);
        }
        if(Serial.read()!=*p) return false;
    }
    return (!hold || reef_holding()) && !Serial.available();
}

void trial(const Trial &test){
    const auto *hw=reef_stepper_hal();
    hw->halt();
    for(unsigned i=0;i<test.count();++i){
        auto m=test.move(i);
        ReefStop reason=REEF_CONFIG_FAULT;
        reefStats={};
        bool ok=reef_cal_move(bench,m,i!=0,reason,test.fixed(i),0,test.ma);
        if(!ok)hw->halt();
        const char *fault=test.classify(i,reason,ok,bench.sent);
        if(reefStats.timeouts || reefStats.bad)fault="UART";
        if(!ok && (!fault || strcmp(fault,"DRIVE"))){
            if(hw->timed_out() || hw->abort_pending() || !hw->healthy() ||
               reefStats.timeouts || reefStats.bad)fault="DRIVE";
        }
        bool more=!fault && i+1<test.count();
        if(!more)hw->halt();
        Serial.printf("RUN %u delta=%d pps=%u ma=%u t=%u stop=%s sent=%u n=%u timeout=%u bad=%u\n",
            i,int(m.delta),m.pps,test.ma,m.threshold,reef_reason(reason),bench.sent,
            bench.used,reefStats.timeouts,reefStats.bad);
        for(unsigned j=0;j<bench.used;j++){
            const auto &p=bench.samples[j];
            Serial.printf("%u;%lu;%u;%u;%u;%u\n",i,(unsigned long)p.us,p.first,p.last,p.sg,p.settled);
            yield();
        }
        if(bench.terminal_sample_present){
            const auto &p=bench.terminal_sample;
            Serial.printf("CUTOFF first=%u last=%u sg=%u\n",p.first,p.last,p.sg);
        }
        diagnostics();
        if(fault){Serial.printf("FAIL %s\n",fault);break;}
        if(!more){Serial.println("DONE");break;}
        if(!acknowledge(i,true)){hw->halt();Serial.println("FAIL ACK_OR_HOLD");break;}
    }
    hw->halt();
    reef_init(&bench);
    Serial.println("READY");
}
void drive(int delta,unsigned pps,unsigned ma,bool seek){
    reefStats={};
    bool hit=false;
    const bool ok=reef_drive(bench,delta,pps,ma,seek,hit) && !reefStats.timeouts && !reefStats.bad;
    reef_stepper_hal()->halt();
    for(unsigned j=0;j<bench.used;j++){
        const auto &p=bench.samples[j];
        Serial.printf("S;%u;%u;%u;%u\n",p.first,p.last,p.sg,p.settled);
        yield();
    }
    diagnostics();
    Serial.printf("MSCNT %d\n",reef_phase());
    Serial.printf("END %s sent=%u\n",!ok?"FAIL":hit?"STOP":"OK",bench.sent);
    reef_init(&bench);
    Serial.println("READY");
}
// No automatic restart after lost USB. The independent hold timer cuts power at 3 s.
void split(bool powered,unsigned distance=0){
    const auto *hw=reef_stepper_hal();
    reefStats={};
    bool hit=false;
    const unsigned dwell=distance?350:600;
    bool ok=distance?reef_release_leg(bench,powered,false,distance,hit)
                    :reef_split_leg(bench,powered,false,hit);
    const uint32_t pauseStart=millis();
    for(unsigned leg=0;leg<2;++leg){
        const int phase=reef_phase();
        ok=ok && phase>=0 && !reefStats.timeouts && !reefStats.bad;
        if(!ok) hw->halt();
        for(unsigned j=0;j<bench.used;j++){
            const auto &p=bench.samples[j];
            Serial.printf("S;%u;%u;%u;%u\n",p.first,p.last,p.sg,p.settled);
            yield();
        }
        diagnostics();
        Serial.printf("MSCNT %d\n",phase);
        Serial.printf("END %s sent=%u\n",!ok?"FAIL":hit?"STOP":"OK",bench.sent);
        if(!ok || leg) break;
        if(!acknowledge(0,powered,distance?500:2500)){ok=false;break;}
        while(millis()-pauseStart<dwell && !Serial.available() && powered==reef_holding()) delay(1);
        const int phase2=reef_phase();
        const unsigned elapsed=millis()-pauseStart;
        if(elapsed>dwell+150U || phase2!=phase || powered!=reef_holding() ||
           reefStats.bad || reefStats.timeouts || Serial.available()){ok=false;break;}
        Serial.printf("PAUSE mode=%c ms=%u phase=%d\n",powered?'C':'B',elapsed,phase2);
        ok=distance?reef_release_leg(bench,powered,true,distance,hit)
                   :reef_split_leg(bench,powered,true,hit);
    }
    hw->halt();
    if(!ok) Serial.println("FAIL SPLIT");
    reef_init(&bench);
    Serial.println("READY");
}
#include "sweep115.h"
void execute(){
    if(!invalid && bench.checked && !Serial.available() && !strcmp(line,"sweep115")){sweep115();return;}
    unsigned center=0; char tail=0;
    if(!invalid && bench.checked && !Serial.available() && sscanf(line,"init115 %u%c",&center,&tail)==1 &&
       center>=1300 && center<=1600){init115(center);return;}
    int delta=0; unsigned pps=0,ma=0; char extra=0;
    if(!invalid && bench.checked && !Serial.available() &&
       (!strcmp(line,"split B") || !strcmp(line,"split C"))){
        split(line[6]=='C'); return;
    }
    if(!invalid && bench.checked && !Serial.available() && !strncmp(line,"release ",8)){
        for(unsigned n=128;n<=256;n+=32){
            for(char mode : "BC"){
                if(!mode) break;
                char cmd[24];
                snprintf(cmd,sizeof(cmd),"release %c %u",mode,n);
                if(!strcmp(line,cmd)){split(mode=='C',n);return;}
            }
        }
    }
    const bool seek=!strncmp(line,"seek ",5);
    if(!invalid && bench.checked && !Serial.available() &&
       (seek || !strncmp(line,"drive ",6)) &&
       sscanf(line+(seek?5:6),"%d %u %u%c",&delta,&pps,&ma,&extra)==3 &&
       delta && delta>=-REEF_PROBE_MAX && delta<=REEF_PROBE_MAX){
        drive(delta,pps,ma,seek); return;
    }
    if(!invalid && bench.checked && !Serial.available() && !strncmp(line,"trial ",6)){
        const unsigned rates[]={800,1200,1600,2400,3200};
        for(int d=-1;d<=1;d++)for(auto v:rates)for(unsigned a=200;a<=300;a+=50){
            Trial t{d,v,a};
            char cmd[32];
            snprintf(cmd,sizeof cmd,"trial %d %u %u",d,v,a);
            if(t.valid() && !strcmp(cmd,line)){trial(t);return;}
        }
    }
    reef_stepper_hal()->halt();
    reef_init(&bench);
    if(!invalid && !strcmp(line,"help"))help();
    else if(!invalid && !strcmp(line,"check")){
        reefStats={};
        bench.checked=reef_check(&bench,reef_stepper_hal()) && !reefStats.timeouts && !reefStats.bad;
        Serial.println(bench.checked?"CHECK OK":"CHECK FAIL");
        diagnostics();
        Serial.printf("MSCNT %d\n",reef_phase());
    }else Serial.println("INVALID");
    Serial.println("READY");
}
}
void setup() {
    reef_init(&bench);
    reef_stepper_init();
    Serial.begin(115200);
    Serial.println();
    help();
    Serial.println("READY");
}

void loop() {
    if (!Serial.available()) { delay(1); return; }
    const int c = Serial.read();
    if (c < 0) return;
    if (c == '\n') {
        line[length] = 0;
        if (length || invalid) execute();
        length=0;
        invalid=cr=false;
    } else if (c == '\r' && !cr) cr=true;
    else if (cr || length >= sizeof(line)-1 || (c < 32 && c != '\t') || c > 126) invalid=true;
    else line[length++] = (char)c;
}
