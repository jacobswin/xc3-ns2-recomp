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
    CHECK(!xc3::sample_pad(7,raw,.3f,.1f).moving);
    raw.axes[4]=8200;
    pads[1]=xc3::sample_pad(53,raw,.3f,.1f);
    CHECK(pads[1].moving && selector.update(pads)==53);
    raw.raw_buttons=4;
    CHECK(xc3::sample_pad(7,raw,.3f,.1f).buttons==4);
}
