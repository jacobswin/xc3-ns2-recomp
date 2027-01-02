#include "pad_buttons.h"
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

    using namespace nxrt::hid;
    nxrt::play::PadSettings config;
    xc3::PadButtons mapped;
    nxrt::platform::GamepadRaw pad{};
    const int sdl[] = {0,1,2,3,9,10,-1,-1,6,4,7,8,11,12,13,14};
    const int fallback[] = {0,1,2,3,4,5,-1,-1,7,6,8,9,11,12,13,14};
    for (int i=0; i<nxrt::play::kPadSrcCount; ++i) {
        pad = {};
        if (sdl[i] < 0) pad.axes[i-2] = 32767;
        else pad.buttons = 1u << sdl[i];
        CHECK(xc3::physical_buttons(pad) == (1u << i));
        pad.buttons = 0;
        if (fallback[i] >= 0) pad.raw_buttons = 1u << fallback[i];
        CHECK(xc3::physical_buttons(pad) == (1u << i));
    }
    CHECK(mapped.map(1,true,config.remap) == btn(kBtnA));
    CHECK(mapped.map(1,false,config.remap) == btn(kBtnA));
    CHECK(mapped.map(0,false,config.remap) == 0);
    CHECK(mapped.map(1,false,config.remap) == btn(kBtnB));
    config.remap[0] = btn(kBtnX) | btn(kBtnL);
    config.remap[1] = 0;
    CHECK(mapped.map(3,false,config.remap) == btn(kBtnB));
    CHECK(mapped.map(0,false,config.remap) == 0);
    CHECK(mapped.map(3,true,config.remap) == (btn(kBtnX) | btn(kBtnL)));
    // Physical confirm policy and independent menu/game masks.
    CHECK(xc3::menu_south_confirms(2,false));
    CHECK(!xc3::menu_south_confirms(2,true));
    CHECK(!xc3::game_south_confirms(2,false,true));
    CHECK(xc3::game_south_confirms(2,false,false));
    CHECK(!xc3::game_south_confirms(2,true,false));
    CHECK(xc3::game_south_confirms(0,false,true)); // legacy explicit south
    CHECK(!xc3::game_south_confirms(1,false,false));
    CHECK(!xc3::menu_south_confirms(1,false));
    CHECK(xc3::menu_south_confirms(0,true));
    xc3::MenuCapture capture;
    CHECK(!capture.block(false,false));
    CHECK(capture.block(true,false));
    CHECK(capture.block(false,false)); // hold closing press
    CHECK(!capture.block(false,true));
    CHECK(!capture.block(false,false)); // next press works
}
