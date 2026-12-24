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
int main(int argc,char **){
    setup();
    if(argc>1){
        char cmd[80];
        while(fgets(cmd,sizeof(cmd),stdin)){
            cmd[strcspn(cmd,"\r\n")]=0;
            if(!strcmp(cmd,"ACK 0"))continue; // mock UART supplies ACK at NEXT
            auto reply=command(cmd);
            fputs(reply.c_str(),stdout); fflush(stdout);
        }
        return 0;
    }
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
