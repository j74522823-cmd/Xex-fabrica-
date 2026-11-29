# FlashArcade — Xbox 360 RGH

This branch now contains a native Xbox 360 title scaffold using **xsdk** (an open-source Xbox 360 SDK/toolchain). It is a first boot/display/controller test, not a Flash runtime and not yet a tested XEX.

## Current prototype
- Controller D-pad cycles three placeholder entries.
- A logs a launch request; no game playback is implemented.
- Back exits.
- Display clears to a different color for each selected entry.
- Game IDs are 0001, 0002, 0003 as the basis for future cover mapping.

## Build (Linux/WSL PC)
Install/build xsdk as described in https://github.com/xenosworks/xsdk and its Getting Started guide. Configure this project with xsdk's CMake toolchain and build:
```sh
cmake -S projetos/FlashArcade -B build-flasharcade -DCMAKE_TOOLCHAIN_FILE=/path/to/xsdk/cmake/xsdk.cmake
cmake --build build-flasharcade
```
Replace the toolchain path with your xsdk checkout's actual path. This requires the SDK and its CMake helpers.

## Status
- [x] Native Xbox 360 source scaffold and build definition
- [x] D-pad selection / Back exit / placeholder A action
- [ ] Compile and verify XEX output with xsdk
- [ ] Run on RGH console (must be tested on hardware)
- [ ] Add visible UI text and cover art
- [ ] Scan game folders and metadata
- [ ] Flash player/runtime investigation and integration
