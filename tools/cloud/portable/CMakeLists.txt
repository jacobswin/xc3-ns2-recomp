cmake_minimum_required(VERSION 3.28)
project(xc3_cloud_portable_tests LANGUAGES CXX)
if(NOT DEFINED XC3_SOURCE)
  message(FATAL_ERROR "Pass -DXC3_SOURCE=/path/to/source-only checkout")
endif()
# Normalize native PowerShell paths before expanding them in target source lists.
file(TO_CMAKE_PATH "${XC3_SOURCE}" XC3_SOURCE)
set(RT "${XC3_SOURCE}/third_party/fefw-recomp/runtime")
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
enable_testing()

# Reuse the upstream test cases and runner without building the Windows-only runtime.
add_executable(xc3_runtime_cases
  "${RT}/tests/test_main.cpp"
  "${RT}/tests/test_audio_paced.cpp" "${RT}/src/services/audio_paced.cpp" audio_log_stub.cpp
  "${RT}/src/gfx/extras/hdr_math.cpp" "${RT}/tests/gfx/test_hdr_math.cpp"
  "${RT}/src/gfx/play/pad_map.cpp" "${RT}/tests/gfx/test_play_pad.cpp"
  "${RT}/src/gfx/play/pad_orient.cpp" "${RT}/tests/gfx/test_play_orient.cpp"
  "${RT}/src/gfx/play/play_hints.cpp" "${RT}/tests/gfx/test_play_hints.cpp")
target_include_directories(xc3_runtime_cases PRIVATE "${RT}/include" "${RT}/tests" "${RT}/src/gfx")
if(UNIX)
  target_compile_options(xc3_runtime_cases PRIVATE -include "${CMAKE_CURRENT_SOURCE_DIR}/posix_runner_compat.h")
endif()
foreach(group IN ITEMS hdr_math svc_audio_paced play_pad play_orient play_hints)
  add_test(NAME ${group} COMMAND xc3_runtime_cases ${group})
  set_tests_properties(${group} PROPERTIES TIMEOUT 60)
endforeach()

add_executable(xc3_pad_selection pads.cpp "${RT}/src/gfx/play/pad_map.cpp")
target_include_directories(xc3_pad_selection PRIVATE "${XC3_SOURCE}/xc3/src"
  "${RT}/include" "${RT}/src/gfx" "${RT}/src/gfx/play")
add_test(NAME pad_selection COMMAND xc3_pad_selection)
