# FlashArcade — prototype for XEX Fábrica

Native Xbox 360 title prototype, built by the repository's existing `.github/workflows/xex.yml` factory.

## Prototype controls
- D-pad: switch placeholder entries (IDs 0001–0003)
- A: log a launch request (game playback is not integrated yet)
- Back: exit to dashboard

Each entry changes the screen's clear color. The source is based on the xsdk upstream `samples/template` API, with button-edge handling.

## Build through the XEX Fábrica
Push/commit changes under `projetos/**` on a branch with the factory workflow. GitHub Actions builds all project folders. The workflow publishes the latest build and `log.txt` to the GitHub Release named `ultimo-xex`. Check the log to see whether FlashArcade compiled; the release is not proof of a hardware test.

## Status
- [x] Source corrected to the xsdk template API
- [x] CMake project configured for the factory's xsdk toolchain
- [ ] CI compile confirmed and XEX artifact retrieved
- [ ] Hardware launch tested on RGH
- [ ] On-screen library UI and JPG cover mapping
- [ ] Flash runtime/player integrated
