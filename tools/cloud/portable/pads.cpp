#include "active_pad.h"
#include <cstdio>
#define CHECK(x) do { if (!(x)) { std::printf("failed: %s\n", #x); return 1; } } while(0)
int main() {
    xc3::ActivePad selector;
    xc3::PadSample pads[8]{};
    CHECK(selector.update(pads)==0);
    pads[0]={12,0,false};
    pads[1]={34,1,false};
    CHECK(selector.update(pads)==34);
    pads[0].buttons=2;
    CHECK(selector.update(pads)==12);
    CHECK(selector.update(pads)==12);
    pads[1].buttons=5;
    CHECK(selector.update(pads)==34);
    pads[1]={};
    CHECK(selector.update(pads)==12);
    pads[0]={};
    CHECK(selector.update(pads)==0);
    struct {unsigned buttons=0,raw_buttons=0; short axes[6]{};} raw;
    raw.axes[0]=6900;
    CHECK(!xc3::sample_pad(7,raw,.3f,.1f).motion);
    raw.axes[4]=8200;
    pads[1]=xc3::sample_pad(53,raw,.3f,.1f);
    CHECK(pads[1].motion && selector.update(pads)==53);
    // Holding a trigger must not hide a new movement on the other stick.
    pads[0]={12,1,0};
    CHECK(selector.update(pads)==12);
    CHECK(selector.update(pads)==12);
    raw.axes[2]=-32768;
    pads[1]=xc3::sample_pad(53,raw,.3f,.1f);
    CHECK(selector.update(pads)==53);
    pads[0].buttons=3;
    raw.axes[5]=9000;
    pads[1]=xc3::sample_pad(53,raw,.3f,.1f);
    CHECK(selector.update(pads)==12);  // press wins over simultaneous motion
    raw.raw_buttons=4;
    CHECK(xc3::sample_pad(7,raw,.3f,.1f).buttons==4);
}
