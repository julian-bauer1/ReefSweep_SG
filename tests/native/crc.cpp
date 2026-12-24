#include "reef_uart.h"
#include <cassert>
#include <cstdio>
ReefStats reefStats={};
uint8_t crc(uint64_t f){
    uint8_t c=0;
    for(int k=56;k>=8;k-=8)
        for(int j=0;j<8;j++)
            c=(c<<1)^((((f>>(k+j))^(c>>7))&1)?7:0);
    return c;
}
int main(){
    assert(!reefFrame(0,2,0));
    for(unsigned n=0;n<256;n++){
        uint64_t f=0x05ff020000000000ULL|(n<<8);
        f|=crc(f);
        assert((crc(f)==0)==(n==174));
        assert(reefFrame(f,2,crc(f)));
        for(unsigned j=0;j<64;j++){
            auto b=f^(1ULL<<j);
            assert(!reefFrame(b,2,crc(b)));
        }
        if(n==174) printf("Valid IFCNT=174 frame %016llx\n",(unsigned long long)f);
    }
    puts("PASS: 256 frames, 16384 single-bit errors, timeout");
}
