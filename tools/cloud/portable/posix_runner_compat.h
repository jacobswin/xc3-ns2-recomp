#pragma once
#include <cstdlib>
#include <type_traits>
// Only the upstream test runner uses _putenv_s; this is not a runtime port.
inline int _putenv_s(const char* name, const char* value) {
    return value && *value ? ::setenv(name, value, 1) : ::unsetenv(name);
}
