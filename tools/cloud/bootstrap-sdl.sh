#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Optional headless SDL build for the real INI, input and migration tests.
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/activate.sh"
root="$XC3_CLOUD_ENV/cache/sdl3-3.4.18"
mkdir -p "$root"
cd "$root"
archive=SDL3-3.4.18.tar.gz
digest=9c75cf16330322c217dedd2e0609f1124f1b54b8633e763467b4684d0f4334a3
if [[ ! -f $archive ]]; then
  curl --fail --location --show-error --silent --retry 2 \
    "https://github.com/libsdl-org/SDL/releases/download/release-3.4.18/$archive" -o "$archive.part"
  echo "$digest  $archive.part" | sha256sum -c -
  mv "$archive.part" "$archive"
fi
echo "$digest  $archive" | sha256sum -c -
tar -xzf "$archive"
cmake -S SDL3-3.4.18 -B build -G Ninja -DSDL_UNIX_CONSOLE_BUILD=ON \
  -DSDL_SHARED=OFF -DSDL_STATIC=ON -DSDL_TEST_LIBRARY=OFF -DSDL_X11=OFF \
  -DSDL_WAYLAND=OFF -DSDL_KMSDRM=OFF -DSDL_AUDIO=OFF -DSDL_VIDEO=OFF \
  -DSDL_RENDER=OFF -DSDL_GPU=OFF
cmake --build build --parallel 4
printf 'export XC3_SDL3_DIR=%q\n' "$root/build"
