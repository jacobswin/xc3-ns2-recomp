// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "pad_map.h"

namespace xc3 {
// Physical PadSrc bits stay independent of the game button masks. This lets
// shortcuts observe the real diamond even when a source is disabled or rebound.
inline uint32_t physical_buttons(const nxrt::platform::GamepadRaw& pad) {
    using nxrt::play::PadSrc;
    const bool fallback = !pad.buttons && pad.raw_buttons;
    const uint32_t bits = fallback ? pad.raw_buttons : pad.buttons;
    uint32_t out = bits & 15u;  // South, East, West, North
    auto add = [&](PadSrc src, bool held) {
        if (held) out |= 1u << static_cast<int>(src);
    };
    auto down = [&](int sdl, int raw) { return (bits & (1u << (fallback ? raw : sdl))) != 0; };
    add(PadSrc::LeftShoulder, down(9, 4));
    add(PadSrc::RightShoulder, down(10, 5));
    add(PadSrc::LeftTrigger, pad.axes[4] > 8000);
    add(PadSrc::RightTrigger, pad.axes[5] > 8000);
    add(PadSrc::Start, down(6, 7));
    add(PadSrc::Back, down(4, 6));
    add(PadSrc::LeftStick, down(7, 8));
    add(PadSrc::RightStick, down(8, 9));
    add(PadSrc::DpadUp, down(11, 11));
    add(PadSrc::DpadDown, down(12, 12));
    add(PadSrc::DpadLeft, down(13, 13));
    add(PadSrc::DpadRight, down(14, 14));
    return out;
}

// Keep the output of a held button stable across settings and device changes.
struct PadButtons {
    uint32_t previous = 0;
    uint64_t latched[nxrt::play::kPadSrcCount]{};

    uint64_t map(uint32_t held, bool south_confirms, const uint64_t (&remap)[nxrt::play::kPadSrcCount]) {
        using namespace nxrt::play;
        uint64_t buttons = 0;
        for (int i = 0; i < kPadSrcCount; ++i) {
            const uint32_t bit = 1u << i;
            if (!(held & bit)) continue;
            if (!(previous & bit)) {
                latched[i] = remap[i] == kPadDefault
                    ? pad_default_buttons(static_cast<PadSrc>(i), south_confirms) : remap[i];
            }
            buttons |= latched[i];
        }
        previous = held;
        return buttons;
    }
};
// Menu commands are physical positions, never the game's explicit remaps.
inline bool menu_south_confirms(int choice, bool switch_pad) {
    return choice == 0 || (choice != 1 && !switch_pad);
}
inline bool game_south_confirms(int choice, bool switch_style, bool ps_style) {
    return !switch_style && (choice == 0 || (choice != 1 && !ps_style));
}
struct MenuCapture {
    bool held = false;
    // The close/open transition is asynchronous. Until every held pad input is
    // released, do not let a different game mapping replay it into the guest.
    bool block(bool capture, bool neutral) {
        if (capture) held = true;
        if (held && neutral && !capture) held = false;
        return held;
    }
};
}  // namespace xc3
