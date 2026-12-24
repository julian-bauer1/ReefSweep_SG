#pragma once
#include <stdint.h>
struct ReefStats { unsigned timeouts, bad, validZero; };
extern ReefStats reefStats;
inline bool reefFrame(uint64_t frame,uint8_t reg,uint8_t crc){
    if(!frame){ ++reefStats.timeouts;return false; }
    if((frame>>40)!=(0x05ff00UL|reg) || uint8_t(frame)!=crc){
        ++reefStats.bad;return false;
    }
    if(crc==0) ++reefStats.validZero;
    return true;
}
