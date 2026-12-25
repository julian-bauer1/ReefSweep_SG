#pragma once
#include "reef_hal/interfaces.h"
struct ReefDriverReport {
    uint32_t ioin, status;
    uint8_t gstat;
    const char *stage;
    uint32_t start_ioin;
    bool start_ioin_valid;
};
void reef_stepper_init();
const ReefBenchHal *reef_stepper_hal();
const ReefDriverReport &reef_stepper_report();
#include "reef_app/controller.h"
bool reef_cal_move(ReefBench &b, const ReefMove &m, bool resume, ReefStop &stop,bool fixed=false,unsigned guard=0,unsigned ma=300);
bool reef_holding();
int reef_phase();
bool reef_drive(ReefBench &b, int delta, unsigned pps, unsigned ma, bool stopAtZero, bool &hit);
bool reef_split_leg(ReefBench &b,bool powered,bool second,bool &hit);
bool reef_release_leg(ReefBench &b,bool powered,bool second,unsigned distance,bool &hit);
bool reef_sweep_leg(ReefBench &b,int delta,bool first,bool seek,unsigned lower,unsigned upper,bool &hit);
