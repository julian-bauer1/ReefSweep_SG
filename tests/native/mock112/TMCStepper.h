struct TMC2209Stepper{
    bool CRCerror=false;
    unsigned bytesWritten=0;
    TMC2209Stepper(SoftwareSerial*,float,unsigned){}
    void begin(){bytesWritten+=16*8;}
    void IHOLD_IRUN(unsigned){bytesWritten+=8;}
    unsigned IFCNT(){return (bytesWritten/8)&255;}
    unsigned IOIN(){return 0x21000000|(positive()?512:0)|(enabled()?0:1);}
    int MSCNT(){return (pos*16+8)&1023;}
    unsigned DRV_STATUS(){return 0xc0070000;}
    unsigned GSTAT(){return 0;}
    int microsteps(){return 16;}
    uint8_t irun(){return 7;}
    unsigned SG_RESULT(){return (pos<=thresholdPos || pos>=farStop)?0:40;}
    void SGTHRS(unsigned){bytesWritten+=8;}
    void GSTAT(int){} void pdn_disable(bool){} void I_scale_analog(bool){}
    void mstep_reg_select(bool){} void toff(int){} void rms_current(int){}
    void microsteps(int){} void en_spreadCycle(bool){} void pwm_autoscale(bool){}
    void TPWMTHRS(int){} void TCOOLTHRS(unsigned){} void semin(int){} void VACTUAL(int){}
};
