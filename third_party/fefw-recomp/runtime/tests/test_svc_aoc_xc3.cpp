// SPDX-License-Identifier: GPL-3.0-or-later
// Empty directories only. The install manifest is written by tools/setup/xc3_setup.py.
#include <filesystem>
#include <fstream>
#include <string>
#include <windows.h>

#include "svc_test_util.h"
#include "nxrt/config.h"

NXTEST_GROUP(svc_aoc_xc3)

namespace {
using namespace nxrt;

struct Fixture {
    std::filesystem::path dir;
    bool created = false;
    explicit Fixture(const char* suffix)
        : dir(std::filesystem::temp_directory_path() / ("nxrt_aoc_xc3_" + std::to_string(GetCurrentProcessId()) + suffix)) {}
    ~Fixture() {
        config_clear();
        services::profile_reload();
        std::error_code ec;
        if (created) std::filesystem::remove_all(dir, ec);
    }
};

void check_indices(bool manifest) {
    nxsvc::Env env;
    Fixture fixture(manifest ? "_manifest" : "_scan");
    const auto& dir = fixture.dir;
    fixture.created = std::filesystem::create_directory(dir);
    REQUIRE(fixture.created);
    std::filesystem::create_directories(dir / "010074f013263009" / "romfs");
    std::filesystem::create_directories(dir / "010074f013263001" / "romfs");
    std::filesystem::create_directories(dir / "010074f013263004");   // incomplete
    std::filesystem::create_directories(dir / "0100000000000001" / "romfs");   // another title
    if (manifest) {
        std::filesystem::create_directories(dir / "010074f013263002" / "romfs");   // unlisted
        std::ofstream out(dir / "indices.txt");
        out << "1\n4\n9\n";
        out.close();
        REQUIRE(out.good());
    }
    config_clear();
    config_set("process", "program_id", "0x010074F013262000");
    const auto utf8 = dir.u8string();
    config_set("aoc", "dir", reinterpret_cast<const char*>(utf8.c_str()));
    config_set("aoc", "list", "1");
    services::profile_reload();
    nxsvc::Session s = nxsvc::connect("aoc:u");
    REQUIRE(s.valid());
    nxsvc::Reply count = s.call(2, nxsvc::Args().with_pid());
    REQUIRE(count.ok());
    CHECK_EQ(count.get<int32_t>(0), 2);
    uint32_t listed[8]{};
    nxsvc::Reply list = s.call(3, nxsvc::Args().u32(0).buf_b(listed, sizeof listed));
    REQUIRE(list.ok());
    CHECK_EQ(list.get<int32_t>(0), 2);
    CHECK_EQ(listed[0], 1u);
    CHECK_EQ(listed[1], 9u);
}
}  // namespace

NXTEST(xc3_aoc_directory_scan_returns_only_complete_matching_entries) { check_indices(false); }
NXTEST(xc3_aoc_manifest_excludes_unlisted_and_incomplete_entries) { check_indices(true); }
