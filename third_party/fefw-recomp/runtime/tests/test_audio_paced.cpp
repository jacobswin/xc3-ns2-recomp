// SPDX-License-Identifier: GPL-3.0-or-later
// The paced sink (src/services/audio_paced.cpp): a simulated output device that drains its queue at the sample rate on the host clock.
// The audio renderer paces itself by the queue level of such a device (AudioProcessor::Wait), so these cases pin down what the sink reports.
#include <chrono>
#include <cstdint>
#include <memory>
#include <vector>

#include "nxrt/audio_sink.h"
#include "test_framework.h"

NXTEST_GROUP(svc_audio_paced)

using namespace nxrt;

namespace {
constexpr uint32_t kRate = 48000;
// Wall-clock sleeps overshoot on loaded Windows runners. Both skewed devices
// must see exactly the same interval, independent of the scheduler.
thread_local std::chrono::steady_clock::time_point now{std::chrono::seconds(1)};
std::chrono::steady_clock::time_point test_now() { return now; }
void elapse_ms(int ms) { now += std::chrono::milliseconds(ms); }
}  // namespace

NXTEST(paced_has_a_device_clock_and_the_null_sink_does_not) {
    auto p = audio::make_paced_sink();
    CHECK(p->has_device_clock());
    CHECK_EQ(std::string(p->name()), std::string("paced"));
    audio::NullSink n;
    CHECK(!n.has_device_clock());
}

NXTEST(paced_queue_drains_at_the_sample_rate) {
    auto p = audio::make_paced_sink_with_clock(test_now);
    REQUIRE(p->open(kRate, 2));
    std::vector<int16_t> pcm(static_cast<size_t>(kRate / 10) * 2, 0);   // 100 ms
    CHECK_EQ(p->write(pcm.data(), kRate / 10), kRate / 10);
    CHECK_EQ(p->queued_frames(), 4800u);
    elapse_ms(50);
    CHECK_EQ(p->queued_frames(), 2400u);
    audio::SinkStats s = p->stats();
    CHECK_EQ(s.underruns, 0ull);
    CHECK_EQ(s.frames_accepted, static_cast<uint64_t>(kRate / 10));
    p->close();
}

NXTEST(paced_counts_one_underrun_per_dry_stretch) {
    auto p = audio::make_paced_sink_with_clock(test_now);
    REQUIRE(p->open(kRate, 2));
    std::vector<int16_t> pcm(static_cast<size_t>(480) * 2, 0);          // 10 ms
    p->write(pcm.data(), 480);
    elapse_ms(60);                                                       // the queue is empty for 50 ms: one underrun
    CHECK_EQ(p->queued_frames(), 0u);
    CHECK_EQ(p->queued_frames(), 0u);                                   // asking again does not count again
    CHECK_EQ(p->stats().underruns, 1ull);
    p->write(pcm.data(), 480);                                          // playback resumes
    elapse_ms(60);
    CHECK_EQ(p->stats().underruns, 2ull);
    p->close();
}

NXTEST(paced_drops_what_does_not_fit) {
    auto p = audio::make_paced_sink_with_clock(test_now);
    REQUIRE(p->open(kRate, 2));
    std::vector<int16_t> pcm(static_cast<size_t>(kRate) * 2, 0);        // one second at once: the queue holds 120 ms
    const uint32_t took = p->write(pcm.data(), kRate);
    CHECK(took > kRate / 10 && took < kRate / 5);
    const audio::SinkStats s = p->stats();
    CHECK_EQ(s.frames_written, static_cast<uint64_t>(kRate));
    CHECK_EQ(s.frames_accepted + s.frames_dropped, static_cast<uint64_t>(kRate));
    p->close();
}

NXTEST(paced_skew_changes_the_drain_rate) {
    auto fast = audio::make_paced_sink_with_clock(test_now, 100000.0);   // the device runs 10 % fast
    auto slow = audio::make_paced_sink_with_clock(test_now, -100000.0);  // and 10 % slow
    REQUIRE(fast->open(kRate, 2) && slow->open(kRate, 2));
    std::vector<int16_t> pcm(static_cast<size_t>(kRate / 10) * 2, 0);
    fast->write(pcm.data(), kRate / 10);
    slow->write(pcm.data(), kRate / 10);
    elapse_ms(80);
    // 80 ms of the host clock: the fast device consumed about 88 ms, the slow one about 72 ms
    const auto fast_q = fast->queued_frames();
    const auto slow_q = slow->queued_frames();
    CHECK(fast_q >= 575 && fast_q <= 576);   // truncation can cost one frame
    CHECK(slow_q >= 1343 && slow_q <= 1344);
    fast->close();
    slow->close();
}

NXTEST(paced_failed_open_cannot_accept_frames) {
    auto p = audio::make_paced_sink_with_clock(test_now);
    std::vector<int16_t> pcm(960, 0);
    CHECK(!p->open(kRate, 1));
    CHECK_EQ(p->write(pcm.data(), 480), 0u);
    CHECK_EQ(p->queued_frames(), 0u);
    REQUIRE(p->open(kRate, 2));
    CHECK_EQ(p->write(pcm.data(), 480), 480u);
    elapse_ms(5);
    CHECK_EQ(p->queued_frames(), 240u);
}
