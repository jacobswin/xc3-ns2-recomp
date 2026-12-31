// SPDX-License-Identifier: GPL-3.0-or-later
// Only diagnostics are omitted. The test links the actual paced sink and its queue.
#include "nxrt/audio_sink.h"
#include "nxrt/log.h"

namespace nxrt {
void logf(LogLevel, const char*, const char*, ...) {}
namespace audio {
std::string format_stats(const char*, const SinkStats&) { return {}; }
void NullSink::close() {}
}
}  // namespace nxrt
