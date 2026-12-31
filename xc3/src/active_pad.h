// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cstdint>
#include <cstddef>
#include <cstdlib>
namespace xc3 {
struct PadSample {
    uint32_t id = 0, buttons = 0;
    uint32_t motion = 0;  // one bit per axis, including triggers
};
template<class Raw>
PadSample sample_pad(uint32_t id, const Raw& raw, float left, float right) {
    uint32_t motion = (raw.axes[4] > 8000 ? 16u : 0u) | (raw.axes[5] > 8000 ? 32u : 0u);
    for (int i=0; i<4; ++i) {
        const int magnitude = std::abs(static_cast<int>(raw.axes[i]));
        if (magnitude > 6000 && magnitude > (i<2 ? left : right)*32767) motion |= 1u << i;
    }
    return {id, raw.buttons ? raw.buttons : raw.raw_buttons, motion};
}
// A held trigger on one device must not reclaim focus after a press on another.
struct ActivePad {
    PadSample previous[8]{};
    uint32_t active = 0;
    uint32_t update(const PadSample (&samples)[8]) {
        uint32_t first=0, edge=0, motion=0;
        bool present=false;
        for (const auto& s : samples) {
            if (!s.id) continue;
            if (!first) first=s.id;
            present |= s.id==active;
            PadSample old{};
            for (const auto& p : previous) if (p.id==s.id) old=p;
            if (s.buttons & ~old.buttons) edge=s.id;
            if (s.motion & ~old.motion) motion=s.id;
        }
        for (int i=0;i<8;++i) previous[i]=samples[i];
        return active=edge ? edge : motion ? motion : present ? active : first;
    }
};
}
