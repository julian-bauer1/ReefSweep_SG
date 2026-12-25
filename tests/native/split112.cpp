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
        if(!strcmp(argv[1],"sweep")){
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
    for(int test=0;test<7;test++){
        pos=1460;thresholdPos=0;farStop=2920;steps=0;
        if(test==4)farStop=2500;
        if(test==5)farStop=4000;
        if(test==6)thresholdPos=800;
        ackMode=test==1?0:test==2?2:test==3?3:4;
        assert(command("check").find("CHECK OK")==0);
        enables=disables=ackCount=0;
        const auto report=command("sweep114");
        assert(enables==1 && disables==1);
        if(test==0){
            assert(report.find("FINISH OK 51")!=std::string::npos && ackCount==50);
            assert(pos>=1452 && pos<=1468);
        }else{
            assert(report.find("FINISH FAIL")!=std::string::npos);
            if(test<4)assert(steps<1500);
        }
    }
    puts("PASS 114 single continuous enable, center, timeout, abort, hold loss, early and missing stops");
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
