# FlashArcade (prototype)

Xbox 360 RGH homebrew launcher concept. This is the first scaffold: UI/navigation and library structure only. **No Flash runtime is included yet.**

## Layout
- `src/main.c`: SDL2 menu prototype
- `games/<folder>/game.swf`: future game files
- `games/<folder>/cover.jpg`: future cover artwork
- `games/<folder>/metadata.ini`: optional title metadata
- `saves/`: future save data

## Status
- [x] Project skeleton
- [x] Menu prototype source
- [ ] NXDK build/test on hardware
- [ ] JPEG cover loader (requires SDL_image or another JPEG decoder)
- [ ] Game directory scanner
- [ ] Flash runtime integration

Build requirements are not yet finalized. The code is intentionally kept small until a working NXDK environment is confirmed.
