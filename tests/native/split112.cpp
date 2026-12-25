// Simulated pins and idealized SG. No motor dynamics, UART timing or real interrupts.
#include "../../src/platform/stepper_tmc2209.cpp"
#include "../../src/main.cpp"
ReefStats reefStats{};
static void yield(){
    for(int j=0;j<16 && running;++j)tick();
}
static std::string command(std::string s){
    Serial.output.clear();
    Serial.input=s+"\n";
    while(Serial.available())loop();
    assert(!enabled() && !running && !holding);
    return Serial.output;
}
int main(int argc,char **argv){
    setup();
    if(argc>1){
        if(!strcmp(argv[1],"sweep") || !strcmp(argv[1],"stale")){
            if(argv[1][1]=='t')onUnlock=[](){static bool busy=false;if(holding && !running && !busy && lastTimer==937500){busy=true;tick();busy=false;lastTimer=0;}};
            farStop=2920;ackMode=5;
        }
        char cmd[80];
        while(fgets(cmd,sizeof(cmd),stdin)){
            cmd[strcspn(cmd,"\r\n")]=0;
            if(!strcmp(cmd,"ACK 0"))continue; // mock UART supplies ACK at NEXT
            // Optional synthetic contact offset. Rebase the mock at every hit.
            if(!strcmp(argv[1],"offset"))thresholdPos=-64;
            auto reply=command(cmd);
            fputs(reply.c_str(),stdout); fflush(stdout);
        }
        return 0;
    }
    // 1) hold watchdog: stale interrupts are re-armed, the real expiry still cuts
    halt(); reef_early_reset();
    digitalWrite(13,LOW); running=true; sent=10; cap=100; expired=false;
    assert(hold_end(false,true));
    tick();                                   // stale interrupt, no time passed
    assert(holding && enabled() && reef_early_irq()==1 && lastTimer==937500);
    nowMs+=1000; tick();                      // second one after 1 s
    assert(holding && enabled() && reef_early_irq()==2 && lastTimer==625000);
    nowMs+=1998; tick();                      // 2 ms before the end: still early
    assert(holding && enabled());
    nowMs+=2; tick();                         // 3 s: real watchdog
    assert(!holding && !enabled() && holdExpired);
    puts("PASS 115 watchdog keeps 3 s and cuts power");
    // 2) whole runs, with and without a stale interrupt at every hold transition
    for(int stale=0;stale<2;stale++){
        static bool armed; armed=true;
        onUnlock=stale?+[](){
            if(holding && !running && armed && lastTimer==937500){armed=false;tick();armed=true;lastTimer=0;}
        }:nullptr;
        pos=1460;thresholdPos=0;farStop=2920;ackMode=4;
        assert(command("check").find("CHECK OK")==0);
        enables=disables=0;
        auto report=command("sweep115");
        assert(report.find("FINISH sweep OK 302")!=std::string::npos);
        assert(enables==1 && disables==1 && pos>=1452 && pos<=1468);
        assert(stale ? reef_early_irq()>300 : reef_early_irq()==0);
        for(int i=0;i<30;i++){
            assert(command("check").find("CHECK OK")==0);
            report=command("init115 1460");
            assert(report.find("FINISH init OK 2")!=std::string::npos);
        }
    }
    onUnlock=nullptr;
    // 3) every failure names its cause
    struct Case{int start,far,zero,ack;const char *fault;} cases[]={
        {1460,2920,0,0,"ack-or-hold-lost"},{1460,2920,0,3,"ack-or-hold-lost"},
        {1460,2500,0,4,"contact-too-early"},{1460,4000,0,4,"no-contact"},
        {1460,2920,800,4,"contact-too-early"},{1460,2920,-500,4,"no-contact"},
        {1626,2920,0,4,"contact-too-late"}};
    for(auto &c:cases){
        pos=c.start;thresholdPos=c.zero;farStop=c.far;ackMode=4;
        assert(command("check").find("CHECK OK")==0);
        ackMode=c.ack;
        const auto report=command("sweep115");
        if(report.find(std::string("fault=")+c.fault)==std::string::npos){puts(c.fault);puts(report.substr(report.size()>600?report.size()-600:0).c_str());assert(false);}
        assert(report.find("FINISH sweep FAIL")!=std::string::npos && !enabled());
    }
    puts("PASS 115 sweep, 30 cold starts, stale interrupts, named faults");
    farStop=10000;thresholdPos=0;
    for(auto mode:{"release B 128","release C 128"}){
        bool on=mode[8]=='C';
        for(int test=0;test<=7;test++){
            pos=1400;steps=0;powerAtAck=-1;
            thresholdPos=test==4?200:test==5?-200:test==6?-64:0;
            ackMode=test<4?test:1;
            if(test==3 && !on)continue;
            assert(command("check").find("CHECK OK")==0);
            auto out=command(mode);
            if(test==4 || test==5){
                assert(powerAtAck==-1 && steps==(test==4?1200:1528));
            }else{
                assert(powerAtAck==on);
                if(test>=6){
                    assert(steps==(test==6?1464:1400)+128);
                    assert(out.find("END OK sent=128")!=std::string::npos);
                }else if(test==1)assert(steps==1528);
                else assert(steps==1400 && out.find("FAIL SPLIT")!=std::string::npos);
            }
        }
    }
    for(auto bad:{"release C 0","release B 129","release C 320","release X 128"}){
        assert(command("check").find("CHECK OK")==0);
        steps=0;
        assert(command(bad)=="INVALID\nREADY\n" && steps==0);
    }
    puts("PASS 113 contact hold, release, misses, early, +64, lost ACK, expiry, command validation");
    for(auto mode:{"split B","split C"}){
        for(int test=0;test<=7;++test){
            pos=1400;steps=0;powerAtAck=-1;
            thresholdPos=test==4?500:test==5?-500:test==6?-64:0;
            ackMode=test<4?test:1;
            if(test==3 && !strcmp(mode,"split B"))continue;
            if(test==7){
                assert(command(mode)=="INVALID\nREADY\n" && steps==0);
                continue;
            }
            assert(command("check").find("CHECK OK")==0);
            auto out=command(mode);
            if(test!=4)assert(powerAtAck==(mode[6]=='C'));
            if(test==1 || test>=5){
                assert(out.find("PAUSE mode=")!=std::string::npos);
                if(test==5)assert(steps==1550 && out.find("END OK sent=350")!=std::string::npos);
                else assert(steps==(test==6?1464:1400) && out.find("END STOP")!=std::string::npos);
            }else{
                assert(out.find("FAIL SPLIT")!=std::string::npos);
                assert(test==4 ? steps<1200 && powerAtAck<0 : steps==1200);
            }
        }
    }
    puts("PASS simulated B/C, power, ACK loss, abort, hold expiry, early, missed, late, check");
}
