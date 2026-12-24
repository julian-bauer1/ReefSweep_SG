#include <Arduino.h>
#include <SoftwareSerial.h>
#include <TMCStepper.h>
#include <reef_uart.h>
#include "board/board_profile.h"

SoftwareSerial bus(REEF_TMC_UART_RX_GPIO, REEF_TMC_UART_TX_GPIO);
TMC2209Stepper drv(&bus,REEF_TMC_RSENSE_OHM,0);
bool disabled(){
    uint32_t io=drv.IOIN();
    if(drv.CRCerror || (io>>24)!=0x21 || (io&0x81)!=1){
        Serial.printf("FAIL IOIN=%08lx crc_error=%d\n",(unsigned long)io,int(drv.CRCerror));
        return false;
    }
    return true;
}
bool test(){
    if(!disabled()) return false;
    uint8_t prev=drv.IFCNT();
    if(drv.CRCerror){ Serial.println("FAIL initial IFCNT");return false; }
    Serial.printf("START IF=%u baud=19200 ENN=1\n",prev);
    unsigned hits=0;
    for(unsigned i=1;i<=512;i++){
        if(Serial.available()){Serial.println("ABORT");return false;}
        if((i-1)%32==0 && !disabled())return false;
        // Only volatile SGTHRS. No STEP, no driver.begin, no enable.
        drv.SGTHRS(5);
        unsigned zeros=reefStats.validZero;
        uint8_t now=drv.IFCNT();
        if(drv.CRCerror || now!=uint8_t(prev+1)){
            Serial.printf("FAIL i=%u prev=%u expected=%u got=%u crc_error=%d\n",
                          i,prev,uint8_t(prev+1),now,int(drv.CRCerror));
            return false;
        }
        if(now==174){
            if(reefStats.validZero!=zeros+1){Serial.println("FAIL zero CRC accounting");return false;}
            hits++;
            Serial.println("IFCNT=174 CRC=00 OK");
        }
        if(i%128==0) Serial.printf("progress=%u/512\n",i);
        prev=now;
        yield();
    }
    return disabled() && hits==2;
}
void setup(){
    digitalWrite(REEF_STEPPER_ENN_GPIO,HIGH);
    pinMode(REEF_STEPPER_ENN_GPIO,OUTPUT);
    digitalWrite(REEF_STEPPER_STEP_GPIO,LOW);
    pinMode(REEF_STEPPER_STEP_GPIO,OUTPUT);
    Serial.begin(115200);
    bus.begin(19200);
    bus.enableIntTx(true);
    Serial.println("\nReefSweep UART 1.0.5-D1 | send uart with LF | no motion");
}
void loop(){
    static String cmd;
    if(!Serial.available()){delay(1);return;}
    char c=Serial.read();
    if(c=='\r')return;
    if(c!='\n'){if(cmd.length()<12)cmd+=c;return;}
    if(cmd=="uart"){
        reefStats={};
        bool ok=test();
        Serial.printf("RESULT=%s timeout=%u bad_frame=%u zero_crc=%u\n",
            !ok?"FAIL":(reefStats.timeouts||reefStats.bad)?"RETRY":"PASS",
            reefStats.timeouts,reefStats.bad,reefStats.validZero);
    }else Serial.println("Type uart");
    cmd="";
    Serial.println("READY");
}
