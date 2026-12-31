// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <cstdlib>
#include <string>
#include <string_view>

namespace nxrt::menu {

// Order is shared by the controls.ini preference, the two F1 pickers and the translation columns.
enum class Language : unsigned char { Auto, English, Simplified, Traditional, Japanese, French, Portuguese, Swedish, German };
struct Choice { const char* code; const char* name; };
inline constexpr Choice choices[] = {
    {"auto", "Follow launcher"}, {"en", "English"}, {"zh-CN", "简体中文"}, {"zh-TW", "繁體中文"},
    {"ja", "日本語"}, {"fr", "Français"}, {"pt", "Português"}, {"sv", "Svenska"}, {"de", "Deutsch"},
};
inline constexpr int count = sizeof choices / sizeof choices[0];
inline const char* code(Language value) { return choices[static_cast<int>(value)].code; }

inline Language parse(std::string_view tag) {
    std::string s(tag);
    for (char& c : s) {
        if (c == '_') c = '-';
        if (c >= 'A' && c <= 'Z') c += 'a' - 'A';
    }
    if (s == "english") return Language::English;
    const auto base = s.substr(0, s.find('-'));
    if (base == "zh") {
        if (s.find("-hans") != s.npos) return Language::Simplified;
        if (s.find("-hant") != s.npos || s.find("-tw") != s.npos ||
            s.find("-hk") != s.npos || s.find("-mo") != s.npos) return Language::Traditional;
        return Language::Simplified;  // legacy menu_lang=zh
    }
    for (int i = 1; i < count; ++i)
        if (base == choices[i].code) return static_cast<Language>(i);
    return Language::Auto;
}

inline Language resolve(std::string_view preference, std::string_view launcher) {
    auto lang = parse(preference);
    if (lang == Language::Auto) lang = parse(launcher);
    return lang == Language::Auto ? Language::English : lang;
}

inline Language effective(std::string_view preference) {
    const char* launcher = std::getenv("XC3_LAUNCHER_LANG");
    return resolve(preference, launcher ? launcher : "");
}

}  // namespace nxrt::menu
