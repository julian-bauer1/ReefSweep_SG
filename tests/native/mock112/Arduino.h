#pragma once
#include <cassert>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <string>
#define IRAM_ATTR
#define F_CPU 80000000UL
enum {HIGH=1,LOW=0,OUTPUT=1,TIM_DIV16=16,TIM_DIV256=256,TIM_EDGE=1,TIM_SINGLE=1};
static uint32_t nowMs=0, pins=0;
static int pos=1460, steps=0, thresholdPos=0;
static unsigned enables=0,disables=0,ackCount=0;
static int farStop=10000;
static int ackMode=1, powerAtAck=-1;
static bool positive(){return pins&(1u<<12);}
static bool enabled(){return !(pins&(1u<<13));}
struct GPIO {
    bool set;
    void operator=(unsigned mask){
        if(mask&(1u<<13)){
            if(set && enabled())++disables;
            if(!set && !enabled())++enables;
        }
        if(set && (mask&(1u<<14))){
            assert(enabled());
            if(positive() && pos==-64 && thresholdPos==-64)pos=0;
            pos+=positive()?1:-1;
            ++steps;
        }
        if(set) pins|=mask; else pins&=~mask;
    }
};
static GPIO GPOS{true},GPOC{false};
static void digitalWrite(int p,int v){if(v)GPOS=1u<<p;else GPOC=1u<<p;}
static void pinMode(int,int){}
static uint32_t millis(){return nowMs;}
static uint32_t micros(){return nowMs*1000;}
static uint32_t esp_get_cycle_count(){return nowMs*80000;}
static uint32_t xt_rsil(int){return 0;}
static void (*onUnlock)()=nullptr;
static void xt_wsr_ps(uint32_t){if(onUnlock)onUnlock();}
static void (*tick)();
static void timer1_isr_init(){}
static void timer1_attachInterrupt(void (*f)()){tick=f;}
static void timer1_enable(int,int,int){}
static void timer1_disable(){}
static unsigned lastTimer=0;
static void timer1_write(unsigned t){lastTimer=t;}
static void yield();
static void delay(unsigned n){nowMs+=n;}
struct MockSerial {
    std::string input,output;
    void begin(int){}
    int available(){return int(input.size());}
    int read(){int c=input.at(0); input.erase(0,1); return c;}
    void println(const char* x=""){output+=x;output+='\n';}
    template<class... T> void printf(const char *fmt,T... a){
        char buf[256]; snprintf(buf,sizeof(buf),fmt,a...);output+=buf;
        if(!strncmp(buf,"NEXT ",5)){
            ++ackCount;
            powerAtAck=enabled();
            if(ackMode==4)input=std::string("ACK ")+(buf+5);
            if(ackMode==5){
                assert(enabled());
                fputs(output.c_str(),stdout); fflush(stdout); output.clear();
                char a[40];
                if(fgets(a,sizeof(a),stdin))input=a;
            }
            if(ackMode==1) input="ACK 0\n";
            if(ackMode==2) input="!\n";
            if(ackMode==3){nowMs+=3001;tick();input="ACK 0\n";}
        }
    }
} Serial;
